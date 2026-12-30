import {
  BrainCircuit,
  Monitor,
  ShieldCheck,
  Bot,
  Atom,
  HeartPulse,
  Compass,
  Bookmark,
  Info,
  X,
  CalendarDays,
  Menu,
  ChevronDown,
  ArrowRight,
  UserRound,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { dayInZone, dateLabel } from '../services/dates'
import radar from '../assets/radar.svg'

export const categories = [
  ['ai', 'Artificial Intelligence', BrainCircuit, 'purple'],
  ['cs', 'Computer Science', Monitor, 'blue'],
  ['security', 'Cybersecurity', ShieldCheck, 'green'],
  ['robotics', 'Robotics', Bot, 'orange'],
  ['science', 'Science', Atom, 'cyan'],
  ['health', 'Healthcare', HeartPulse, 'pink'],
]

export function Sidebar({ view, go, count, open, toggle }) {
  const item = (id, label, Icon) => (
    <button key={id} aria-current={view === id ? 'page' : undefined} onClick={() => go(id)}>
      <Icon size={19} />
      {label}
      {id === 'saved' && <span className="counter">{count}</span>}
    </button>
  )
  return (
    <>
      {open && <button className="overlay lg:hidden" aria-label="Close menu" onClick={toggle} />}
      <aside className={open ? 'shown' : ''}>
        <div className="brand">
          <img src={radar} alt="" width="35" />
          ResearchRadar<span>AI</span>
          <button className="icon lg:hidden" aria-label="Close navigation" onClick={toggle}>
            <X />
          </button>
        </div>
        <nav>
          {item('home', 'Discover Research', Compass)}
          {item('saved', 'Saved Research', Bookmark)}
          <h3>Categories</h3>
          {categories.map((c) => item(...c))}
          <div className="mt-auto border-t border-slate-200 pt-3">
            {item('about', 'About', Info)}
          </div>
        </nav>
      </aside>
    </>
  )
}

export function initials(user) {
  const words = (user.display_name || user.username)
    .trim()
    .split(/[_\s]+/u)
    .filter(Boolean)
  if (!words.length) return user.username.slice(0, 2).toUpperCase()
  const first = Array.from(words[0])
  return (
    first[0] + (words.length > 1 ? Array.from(words.at(-1))[0] : first[1] || '')
  ).toUpperCase()
}
function Calendar({ day, chooseDay, close, zone, now }) {
  const ref = useRef(null)
  const [selected, setSelected] = useState(zone)
  const today = dayInZone(now, selected)
  const [date, setDate] = useState(day || today)
  useEffect(() => {
    const el = ref.current
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog ref={ref} className="account dateDialog" aria-labelledby="dateTitle" onCancel={close}>
      <div className="accountHead">
        <CalendarDays size={20} />
        <h2 id="dateTitle">Browse by date</h2>
        <button className="icon ml-auto" onClick={close} aria-label="Close calendar">
          <X size={19} />
        </button>
      </div>
      <form
        className="accountBody"
        onSubmit={(e) => {
          e.preventDefault()
          chooseDay(date, selected)
        }}
      >
        <label>
          Submission date
          <input
            type="date"
            required
            min="1991-08-01"
            max={today}
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
        </label>
        <label>
          Time zone
          <select
            value={selected}
            onChange={(e) => {
              const next = e.target.value
              const latest = dayInZone(now, next)
              if (date === today || date > latest) setDate(latest)
              setSelected(next)
            }}
          >
            <option value="IST">India Standard Time (UTC+05:30)</option>
            <option value="UTC">Coordinated Universal Time (UTC)</option>
          </select>
        </label>
        <p>Filters by original submission date. Recent papers may take time to appear.</p>
        <button className="primary">
          Show papers <ArrowRight size={16} />
        </button>
        {day && (
          <button type="button" className="secondary" onClick={() => chooseDay('')}>
            Clear date
          </button>
        )}
      </form>
    </dialog>
  )
}
export function Header({
  toggle,
  zone,
  showCalendar,
  user,
  openAccount,
  day,
  calendar,
  setCalendar,
  chooseDay,
}) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const refresh = () => setNow(Date.now())
    const interval = setInterval(refresh, 30000)
    document.addEventListener('visibilitychange', refresh)
    return () => {
      clearInterval(interval)
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [])
  const label = dateLabel(day || dayInZone(now, zone), true)
  return (
    <header>
      <button className="icon lg:hidden" onClick={toggle} aria-label="Open navigation">
        <Menu />
      </button>
      <span className="welcome">Explore what's shaping the future.</span>
      {showCalendar && (
        <button
          className={'date' + (day ? ' active' : '')}
          aria-label="Browse by submission date"
          title="Browse by submission date"
          aria-haspopup="dialog"
          aria-expanded={calendar}
          onClick={() => setCalendar(true)}
        >
          <CalendarDays size={16} />
          <span>
            {label} · {zone}
          </span>
          <ChevronDown size={13} />
        </button>
      )}
      {calendar && (
        <Calendar
          zone={zone}
          now={now}
          day={day}
          chooseDay={chooseDay}
          close={() => setCalendar(false)}
        />
      )}
      <button
        className={user ? 'profileTrigger' : 'secondary loginLink'}
        aria-haspopup="dialog"
        onClick={openAccount}
        aria-label={user ? 'My account' : 'Sign in'}
        title={
          user
            ? 'My profile · ' + (user.display_name || user.username)
            : 'Sign in or create an account'
        }
      >
        {user ? (
          <>
            <span className="avatar">{initials(user)}</span>
            <ChevronDown size={15} />
          </>
        ) : (
          <>
            <UserRound size={16} /> Sign in
          </>
        )}
      </button>
    </header>
  )
}
