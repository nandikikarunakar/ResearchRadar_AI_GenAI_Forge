import { preferredZone, dateLabel } from './services/dates'
import { readRoute, routeHash } from './services/route'
import { api } from './services/api'
import { useState, useEffect, useRef } from 'react'
import { Header, Sidebar, categories } from './components/Navigation'
import { Hero, Explore, About } from './components/Explore'
import { Results } from './components/Results'
import Reader, { useTutor } from './pages/Reader'
import useFeed from './hooks/useFeed'
import { Account, Collection } from './components/Account'
import { Failure } from './components/Results'
import useSaved from './hooks/useSaved'

export default function App() {
  const session = useFeed('auth/me')
  const check = session.retry
  useEffect(() => {
    const channel = 'BroadcastChannel' in window ? new BroadcastChannel('rr-login') : null
    if (channel) channel.onmessage = check
    const verify = async () => {
      if (document.hidden || !session.data || document.querySelector('.account code')) return
      try {
        const data = await api('auth/me')
        if (data.user?.id !== session.data.user?.id) check()
      } catch {
        /* Keep drafts intact through temporary outages. */
      }
    }
    window.addEventListener('rr-auth', check)
    window.addEventListener('pageshow', verify)
    document.addEventListener('visibilitychange', verify)
    const interval = setInterval(verify, 60000)
    return () => {
      channel?.close()
      clearInterval(interval)
      window.removeEventListener('rr-auth', check)
      window.removeEventListener('pageshow', verify)
      document.removeEventListener('visibilitychange', verify)
    }
  }, [session.data, check])
  if (session.error) return <Failure {...session} />
  if (!session.data)
    return (
      <div role="status" className="notice">
        Opening ResearchRadar…
      </div>
    )
  return <Dashboard profile={session.data} />
}

function Dashboard({ profile }) {
  const [displayName, setDisplayName] = useState(profile.user?.display_name || '')
  useEffect(() => {
    if (!profile.user || !('BroadcastChannel' in window)) return
    const channel = new BroadcastChannel('rr-profile')
    channel.onmessage = async (e) => {
      if (e.data !== profile.user.id || document.querySelector('.editProfile')) return
      try {
        const fresh = await api('auth/me')
        if (fresh.user?.id === profile.user.id) setDisplayName(fresh.user.display_name || '')
      } catch {
        /* Recheck on next profile open. */
      }
    }
    return () => channel.close()
  }, [profile.user])
  const currentUser = profile.user ? { ...profile.user, display_name: displayName } : null
  const [calendar, setCalendar] = useState(false)
  const [account, setAccount] = useState(false)
  const openAccount = () => {
    setSelection(null)
    setAccount(true)
  }
  const [initial] = useState(() => readRoute())
  const [zone, setZone] = useState(() => initial.zone || preferredZone())
  const [day, setDay] = useState(initial.day)
  const [view, setView] = useState(initial.view)
  const [draft, setDraft] = useState(initial.query),
    [query, setQuery] = useState(initial.query)
  const [sort, setSort] = useState(initial.sort),
    [page, setPage] = useState(initial.page)
  const [filter, setFilter] = useState(initial.filter),
    [menu, setMenu] = useState(false)
  const [selection, setSelection] = useState(null),
    [toast, setToast] = useState('')
  const currentRoute = routeHash({ view, query, page, sort, filter, day, zone })
  const previous = useRef(currentRoute)
  useEffect(() => {
    if (previous.current !== currentRoute) {
      previous.current = currentRoute
      history.pushState(null, '', location.pathname + currentRoute)
    }
  }, [currentRoute])
  useEffect(() => {
    const restore = () => {
      const route = readRoute()
      previous.current = routeHash(route)
      setCalendar(false)
      setZone(route.zone || preferredZone())
      setDay(route.day)
      setView(route.view)
      setDraft(route.query)
      setQuery(route.query)
      setSort(route.sort)
      setPage(route.page)
      setFilter(route.filter)
      setMenu(false)
      if (!document.querySelector('.account code,.account[data-unsaved=true]')) setAccount(false)
      if (!document.querySelector('[data-unsaved=true]')) setSelection(null)
    }
    window.addEventListener('popstate', restore)
    return () => window.removeEventListener('popstate', restore)
  }, [])
  const input = useRef(null),
    timer = useRef(null)
  const tutor = useTutor()
  const library = view === 'saved',
    about = view === 'about'
  const collection = useSaved((message) => {
    setToast(message)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => setToast(''), 2400)
  }, profile.user)
  const { saved, toggle, pending } = collection
  const params = new URLSearchParams({ category: filter, sort, page })
  if (day) {
    params.set('day', day)
    params.set('zone', zone)
  }
  if (query) params.set('q', query)
  const home = !day && !filter && !query && page === 1 && sort === 'newest'
  const latest = useFeed(about || library ? null : 'research/latest')
  const remote = useFeed(
    library || about || home ? null : (query ? 'research/search?' : 'research/latest?') + params,
  )
  const local = saved
    .filter((p) => !filter || p.group === filter || p.groups?.includes(filter))
    .sort((a, b) => (sort === 'newest' ? -1 : 1) * a.published.localeCompare(b.published))
  const feed = library ? { data: { items: local } } : home ? latest : remote

  function go(id) {
    setMenu(false)
    setDay('')
    setView(id)
    setPage(1)
    setSort('newest')
    setDraft('')
    setQuery('')
    setFilter(categories.some((c) => c[0] === id) ? id : '')
    window.scrollTo(0, 0)
  }
  function search(text, global = false) {
    if (global || library || about) {
      setDay('')
      setSort('newest')
      setFilter('')
      setView('home')
    }
    if (text.trim() === query && !global && page === 1) {
      if (home) latest.retry()
      else if (!library && !about) remote.retry()
    }
    setPage(1)
    setQuery(text.trim())
    setDraft(text.trim())
    window.scrollTo(0, 0)
  }
  function chooseDay(value, nextZone = zone) {
    setZone(nextZone)
    try {
      localStorage.setItem('rr.zone', nextZone)
    } catch {
      /* Current session can still use the chosen zone. */
    }
    if (library || about) go('home')
    if (value === day && page === 1 && remote.error) remote.retry()
    setDay(value)
    setPage(1)
    setCalendar(false)
    window.scrollTo(0, 0)
  }
  useEffect(() => {
    const keys = (e) => {
      if (e.key === 'Escape') setMenu(false)
    }
    window.addEventListener('keydown', keys)
    return () => window.removeEventListener('keydown', keys)
  })
  const open = (paper, initial) => setSelection({ paper, initial })
  return (
    <>
      <Sidebar view={view} go={go} count={saved.length} open={menu} toggle={() => setMenu(!menu)} />
      <main>
        <div className="wrapper">
          <Header
            user={currentUser}
            day={day}
            calendar={calendar}
            setCalendar={setCalendar}
            chooseDay={chooseDay}
            openAccount={openAccount}
            zone={zone}
            showCalendar={!library && !about}
            toggle={() => setMenu(!menu)}
          />
          {about ? (
            <About go={go} />
          ) : (
            <>
              {!library && (
                <Hero
                  value={draft}
                  setValue={setDraft}
                  search={search}
                  input={input}
                  compact={!!(query || filter || day)}
                />
              )}
              {library && <Collection {...collection} profile={profile} />}
              {day && (
                <button
                  className="filterTag dayTag"
                  aria-label="Clear submission date"
                  onClick={() => chooseDay('')}
                >
                  Submitted on {dateLabel(day)} {zone} ×
                </button>
              )}
              <div className={library ? 'layout libraryLayout' : 'layout'}>
                {library && (collection.loading || collection.error) ? (
                  <div className="notice">
                    Your reading list is unavailable until loading finishes.
                  </div>
                ) : (
                  <Results
                    {...{ feed, sort, page, open, saved, toggle, pending, filter, library, zone }}
                    title={
                      library
                        ? 'Saved Research'
                        : query
                          ? 'Results for “' + query + '”'
                          : day
                            ? 'Research by date'
                            : 'Latest Research'
                    }
                    onSort={(v) => {
                      setSort(v)
                      setPage(1)
                    }}
                    onFilter={(v) => {
                      setFilter(v)
                      if (!library) setView(v || 'home')
                      setPage(1)
                    }}
                    move={(n) => {
                      setPage(n)
                      document.querySelector('#results').scrollIntoView()
                    }}
                    reset={() => go('home')}
                  />
                )}
                {!library && <Explore feed={latest} {...{ search, open, zone }} />}
              </div>
            </>
          )}
        </div>
      </main>
      {account && (
        <Account
          profile={{ ...profile, user: currentUser }}
          updateName={setDisplayName}
          savedCount={collection.error || collection.loading ? null : saved.length}
          openSaved={() => {
            setAccount(false)
            go('saved')
          }}
          close={() => setAccount(false)}
        />
      )}
      {selection && (
        <Reader
          {...{ selection, toggle, tutor, profile, openAccount, toast, pending, zone }}
          entry={saved.find((p) => p.id === selection.paper.id)}
          saveNote={collection.saveNote}
          saved={saved.some((p) => p.id === selection.paper.id)}
          close={() => setSelection(null)}
        />
      )}
      {toast && !selection && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </>
  )
}
