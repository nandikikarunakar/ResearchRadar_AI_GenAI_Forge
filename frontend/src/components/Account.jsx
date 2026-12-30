import { useEffect, useRef, useState } from 'react'
import {
  X,
  ArrowRight,
  Bookmark,
  UserRound,
  Download,
  LogOut,
  KeyRound,
  NotebookPen,
} from 'lucide-react'
import { quotaTime } from '../services/dates'
import { initials } from './Navigation'
import { api } from '../services/api'
import radar from '../assets/radar.svg'

function reload() {
  try {
    const channel = new BroadcastChannel('rr-login')
    channel.postMessage('refresh')
    channel.close()
  } catch {}
  window.dispatchEvent(new Event('rr-auth'))
}

export function Account({ profile, close, updateName, openSaved, savedCount }) {
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState('')
  const [success, setSuccess] = useState(false)
  const person = profile.user
  const display = person?.display_name || ''
  const dirty = editing && name.trim() !== display
  function leaveEditor() {
    if (busy || (dirty && !confirm('Discard your changes to the display name?'))) return false
    setFailure('')
    setEditing(false)
    return true
  }
  async function saveProfile(e) {
    e.preventDefault()
    if (busy || !name.trim() || !dirty) return
    setBusy(true)
    setFailure('')
    try {
      const saved = await api('auth/profile', {
        account_id: person.id,
        display_name: name.trim(),
        previous: display,
      })
      updateName(saved.display_name)
      setEditing(false)
      setSuccess(true)
      if ('BroadcastChannel' in window) {
        const channel = new BroadcastChannel('rr-profile')
        channel.postMessage(person.id)
        channel.close()
      }
    } catch (err) {
      setFailure(err.message)
    } finally {
      setBusy(false)
    }
  }
  const ref = useRef(null)
  const [mode, setMode] = useState('login')
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const [code, setCode] = useState('')
  const [usage, setUsage] = useState(null)
  const login = mode === 'login',
    reset = mode === 'recover'
  const label = login ? 'Sign in' : reset ? 'Reset password' : 'Create account'
  useEffect(() => {
    const el = ref.current
    el.showModal()
    if (profile.user)
      api('auth/me')
        .then((data) => {
          if (data.user?.id !== profile.user.id) {
            reload()
            return
          }
          setUsage(data)
          updateName(data.user.display_name || '')
        })
        .catch((e) => setFailure(e.message))
    return () => el.close()
  }, [])
  useEffect(() => {
    if (!person || !usage?.reset_at) return
    const delay = usage.reset_at * 1000 - Date.now()
    const timer = setTimeout(
      async () => {
        try {
          const data = await api('auth/me')
          if (data.user?.id !== person.id) {
            reload()
            return
          }
          setUsage(data)
        } catch (e) {
          setFailure(e.message)
        }
      },
      delay > 0 ? delay + 500 : 60000,
    )
    return () => clearTimeout(timer)
  }, [person, usage])
  async function submit(e) {
    e.preventDefault()
    if (busy) return
    const data = person ? {} : Object.fromEntries(new FormData(e.currentTarget))
    setFailure('')
    setBusy(true)
    try {
      const answer = await api('auth/' + (profile.user ? 'logout' : mode), data)
      if (answer.recovery) setCode(answer.recovery)
      else reload()
    } catch (e) {
      setFailure(e.message)
    } finally {
      setBusy(false)
    }
  }
  function change(m) {
    setFailure('')
    setMode(m)
  }
  function dismiss() {
    if (code) {
      if (confirm('Have you saved your recovery code? It cannot be shown again.')) reload()
    } else if (leaveEditor()) close()
  }
  return (
    <dialog
      className="account"
      data-unsaved={dirty}
      aria-labelledby="accountTitle"
      ref={ref}
      onCancel={(e) => {
        e.preventDefault()
        dismiss()
      }}
    >
      <div className="accountHead">
        <img src={radar} width="32" alt="" /> ResearchRadar AI
        <button
          className="icon ml-auto"
          onClick={dismiss}
          disabled={busy}
          aria-label="Close account"
        >
          <X size={19} />
        </button>
      </div>
      {code ? (
        <div className="accountBody">
          <KeyRound size={23} />
          <h2 id="accountTitle">Save your recovery code</h2>
          <p>
            Keep this private in your password manager. You’ll need the code and your username to
            reset your password. This code appears only once.
          </p>
          <code>{code}</code>
          <button className="primary" onClick={reload}>
            I saved the code <ArrowRight size={16} />
          </button>
        </div>
      ) : person ? (
        <div className="accountBody profileBody">
          <div className="profileIdentity">
            <span className="avatar" aria-hidden="true">
              {initials(person)}
            </span>
            <div>
              <h2 id="accountTitle">{display || person.username}</h2>
              {display && display.toLowerCase() !== person.username && (
                <span>@{person.username}</span>
              )}
            </div>
          </div>
          {editing ? (
            <form className="editProfile" onSubmit={saveProfile}>
              <label>
                Display name
                <input
                  autoFocus
                  required
                  autoComplete="name"
                  name="display_name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  maxLength={60}
                  disabled={busy}
                />
              </label>
              <p>
                Use your username when signing in. Your display name sets the initials on your
                profile.
              </p>
              <div className="profileActions">
                <button
                  type="button"
                  className="secondary"
                  disabled={busy}
                  onClick={() => {
                    setEditing(false)
                    setFailure('')
                  }}
                >
                  Cancel
                </button>
                <button className="primary" disabled={!dirty || busy || !name.trim()}>
                  {busy ? 'Saving…' : 'Save changes'}
                </button>
              </div>
            </form>
          ) : (
            <>
              {success && (
                <p className="profileSuccess" role="status">
                  Profile saved
                </p>
              )}
              <button
                className="secondary"
                disabled={busy || !usage}
                onClick={() => {
                  setSuccess(false)
                  setName(display || person.username)
                  setFailure('')
                  setEditing(true)
                }}
              >
                <UserRound size={16} /> Edit profile
              </button>
              <button className="profilePapers" disabled={busy} onClick={openSaved}>
                <Bookmark size={17} /> Saved Research{' '}
                {savedCount !== null && <span className="counter">{savedCount}</span>}
                <ArrowRight className="ml-auto" size={17} />
              </button>
              {usage && (
                <div className="allowance">
                  <b>
                    {usage.used} of {usage.limit} AI requests used
                  </b>
                  <progress aria-label="Daily AI usage" max={usage.limit} value={usage.used} />
                  <span>Resets daily at {quotaTime(usage.reset_at)}</span>
                </div>
              )}
              <button className="secondary" disabled={busy} onClick={submit}>
                <LogOut size={16} /> {busy ? 'Signing out…' : 'Sign out'}
              </button>
            </>
          )}
          {failure && (
            <p role="alert" className="formError">
              {failure}
            </p>
          )}
        </div>
      ) : (
        <form className="accountBody" onSubmit={submit} key={mode}>
          <h2 id="accountTitle">{label}</h2>
          <p>
            {reset
              ? 'Use your private recovery code. Resetting signs out all devices and gives you a new recovery code.'
              : 'Keep your papers and notes together across devices on this server.'}
          </p>
          <label>
            Username
            <input
              name="username"
              required
              autoComplete="username"
              pattern="[a-zA-Z0-9_]{3,32}"
              placeholder="Letters, numbers or underscores"
            />
          </label>
          {reset && (
            <label>
              Recovery code
              <input required name="recovery" type="password" autoComplete="off" />
            </label>
          )}
          <label>
            {reset ? 'New password' : 'Password'}
            <input
              name="password"
              type="password"
              autoComplete={login ? 'current-password' : 'new-password'}
              required
              minLength={12}
              maxLength={128}
              placeholder="At least 12 characters"
            />
          </label>
          {profile.invite && mode === 'register' && (
            <label>
              Invitation code
              <input name="invite" type="password" autoComplete="off" required />
            </label>
          )}
          <button className="primary" disabled={busy}>
            {busy ? 'Please wait…' : label}
            <ArrowRight size={16} />
          </button>
          <div className="authLinks">
            <button
              type="button"
              disabled={busy}
              onClick={() => change(login ? 'register' : 'login')}
            >
              {login ? 'Create account' : 'Back to sign in'}
            </button>
            {login && (
              <button type="button" disabled={busy} onClick={() => change('recover')}>
                Forgot password?
              </button>
            )}
          </div>
          {failure && (
            <p className="formError" role="alert">
              {failure}
            </p>
          )}
        </form>
      )}
    </dialog>
  )
}

export function Collection({ profile, saved, localOnly, copy, loading, error, retry }) {
  const [copying, setCopying] = useState(false)
  function download() {
    const link = document.createElement('a')
    link.href = URL.createObjectURL(
      new Blob([JSON.stringify(saved, null, 2)], { type: 'application/json' }),
    )
    link.download = 'ResearchRadar-library.json'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 10000)
  }
  return (
    <section className="collection card">
      <div className="roundIcon">
        <Bookmark size={22} />
      </div>
      <div className="grow">
        <h2>
          {profile.user ? '@' + profile.user.username + '’s reading list' : 'On this browser'}
        </h2>
        <p>
          {error ||
            (loading
              ? 'Loading your papers…'
              : profile.user
                ? 'Open a saved paper to write a private note.'
                : 'Sign in for synced bookmarks and private notes.')}
        </p>
      </div>
      {error ? (
        <button className="secondary" onClick={retry}>
          Retry
        </button>
      ) : (
        <>
          {profile.user && !!localOnly.length && !loading && (
            <button
              className="secondary"
              disabled={copying}
              onClick={async () => {
                setCopying(true)
                try {
                  await copy()
                } finally {
                  setCopying(false)
                }
              }}
            >
              {copying ? 'Copying…' : 'Copy ' + localOnly.length + ' browser bookmarks'}
            </button>
          )}
          {!!saved.length && (
            <button className="secondary" onClick={download}>
              <Download size={16} />
              Export JSON
            </button>
          )}
        </>
      )}
    </section>
  )
}

export function PaperNote({ entry, save, onDirty }) {
  const [draft, setDraft] = useState(entry.note || '')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState('')
  async function submit(e) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    try {
      await save(entry, draft)
      onDirty(false)
      setResult('Note saved')
    } catch (e) {
      setResult(e.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className="noteEditor" onSubmit={submit}>
      <label htmlFor="note">
        <NotebookPen size={17} /> Private note
      </label>
      <textarea
        id="note"
        placeholder="What would you like to remember about this paper?"
        value={draft}
        maxLength={6000}
        disabled={busy}
        onChange={(e) => {
          onDirty(e.target.value !== entry.note)
          setDraft(e.target.value)
          setResult('')
        }}
      />
      <div>
        <span role="status">{result || draft.length + ' / 6000'}</span>
        <button disabled={busy || draft === entry.note} className="primary">
          Save note
        </button>
      </div>
    </form>
  )
}
