import { readable } from '../services/abstract'
import { PaperNote } from '../components/Account'
import { useEffect, useRef, useState } from 'react'
import {
  X,
  Sparkles,
  FileText,
  ListChecks,
  MessagesSquare,
  ArrowUpRight,
  Send,
  LoaderCircle,
  Info,
} from 'lucide-react'
import { paperLabel } from '../services/dates'
import { api } from '../services/api'
import { Badge, Failure, Save } from '../components/Results'

const tabs = [
  ['abstract', 'Abstract', FileText],
  ['understand', 'Understand', Sparkles],
  ['summarize', 'Quick Summary', ListChecks],
  ['chat', 'Ask AI', MessagesSquare],
]
const sections = {
  understand: [
    ['simple', 'Research in simple words'],
    ['problem', 'Problem being solved'],
    ['method', 'How it works'],
    ['findings', 'Key findings'],
    ['applications', 'Potential real-world applications'],
    ['limitations', 'Limitations'],
    ['relevance', 'Why students should care'],
    ['takeaways', 'Five important takeaways'],
    ['glossary', 'Beginner glossary'],
  ],
  summarize: [
    ['sentence', 'One-sentence summary'],
    ['points', 'Five key points'],
    ['problem', 'Main problem'],
    ['solution', 'Proposed solution'],
    ['terminology', 'Important terminology'],
    ['applications', 'Potential applications'],
  ],
}
const questions = [
  'Explain this research in simpler language.',
  'What is the main innovation?',
  'How does this compare to traditional approaches?',
  'What are the practical applications?',
  'Explain the method with an example.',
  'What should I learn first?',
]

function Notes({ tab, data }) {
  return sections[tab].map(([key, label]) => {
    const value = data[key]
    return (
      <section key={key}>
        <h3>{label}</h3>
        {Array.isArray(value) ? (
          <ul>
            {value.map((v, i) => (
              <li key={i}>
                {typeof v === 'string' ? (
                  v
                ) : (
                  <>
                    <b>{v.term}</b> — {v.meaning}
                  </>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p>{value}</p>
        )}
      </section>
    )
  })
}

const busy = (
  <div className="busy" role="status">
    <LoaderCircle className="animate-spin" size={19} />
    Reading the abstract with Gemini…
  </div>
)

function Chat({ chat = {}, ask }) {
  const [value, setValue] = useState('')
  const end = useRef(null)
  const { messages = [], loading, error, question } = chat
  useEffect(() => {
    if (messages.length || loading || error) end.current?.scrollIntoView({ block: 'nearest' })
  }, [messages.length, loading, error])
  const send = (q) => {
    if (q.trim() && !loading) {
      ask(q.trim())
      setValue('')
    }
  }
  return (
    <>
      <h3>Ask about this paper</h3>
      <div className="suggest">
        {questions.map((q) => (
          <button key={q} disabled={loading} onClick={() => send(q)}>
            {q}
          </button>
        ))}
      </div>
      <div className="messages" role="log">
        {messages.map((m, i) => (
          <div className={m.role} key={i}>
            {m.text}
          </div>
        ))}
        {question && <div className="user">{question}</div>}
        {loading && busy}
        {error && <Failure error={error} retry={() => ask(question)} />}
        <div ref={end} />
      </div>
      <form
        className="chatForm"
        onSubmit={(e) => {
          e.preventDefault()
          send(value)
        }}
      >
        <input
          aria-label="Question about this paper"
          placeholder="Ask a follow-up question…"
          maxLength={1200}
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
        <button className="primary" disabled={loading || !value.trim()} aria-label="Send question">
          <Send size={17} />
        </button>
      </form>
    </>
  )
}

export function useTutor() {
  const [sessions, setSessions] = useState({})
  const pending = useRef(new Set())
  async function request(paper, tab, question) {
    const key = paper.url + '#' + tab
    if (pending.current.has(key)) return
    pending.current.add(key)
    const messages = sessions[key]?.messages || []
    const update = (state) => setSessions((all) => ({ ...all, [key]: state }))
    update({ loading: true, messages, question })
    try {
      const data = await api('ai/' + tab, {
        title: paper.title,
        abstract: paper.abstract,
        ...(question ? { question, history: messages.slice(-12) } : {}),
      })
      update(
        question
          ? {
              messages: [
                ...messages,
                { role: 'user', text: question },
                { role: 'assistant', text: data.answer },
              ],
            }
          : { data },
      )
    } catch (e) {
      update({ error: e.message, messages, question })
    } finally {
      pending.current.delete(key)
    }
  }
  return { request, sessions }
}

export default function Reader({
  selection,
  zone,
  close,
  saved,
  toggle,
  tutor,
  entry,
  saveNote,
  profile,
  openAccount,
  toast,
  pending,
}) {
  const { paper: p, initial } = selection
  const [dirty, setDirty] = useState(false)
  const leave = () => !dirty || confirm('Discard your unsaved note?')
  const dismiss = () => {
    if (leave()) close()
  }
  useEffect(() => {
    if (!dirty) return
    const warn = (e) => {
      e.preventDefault()
      e.returnValue = ''
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])
  const [tab, setTab] = useState(initial)
  const dialog = useRef(null),
    content = useRef(null)
  const state = tutor.sessions[p.url + '#' + tab]
  const ask = (q) => tutor.request(p, tab, q)
  useEffect(() => {
    const el = dialog.current
    el.showModal()
    document.body.style.overflow = 'hidden'
    return () => {
      el.close()
      document.body.style.overflow = ''
    }
  }, [])
  useEffect(() => {
    if (tab !== 'chat') content.current.scrollTop = 0
    if (sections[tab] && !state && (!profile.hosted || profile.user)) ask()
  }, [tab])
  return (
    <dialog
      ref={dialog}
      aria-labelledby="paperTitle"
      data-unsaved={dirty}
      onCancel={(e) => {
        e.preventDefault()
        dismiss()
      }}
      onClick={(e) => {
        if (e.target === dialog.current) dismiss()
      }}
    >
      <div className="reader">
        <div className="readerHeader">
          <div className="meta">
            <Badge paper={p} />
            arXiv
            <i />
            {paperLabel(p, zone)}
            <Save
              busy={pending.has(p.id)}
              saved={saved}
              toggle={async () => {
                if (leave() && (await toggle(p))) setDirty(false)
              }}
            />
            <button className="icon" aria-label="Close reader" onClick={dismiss}>
              <X size={20} />
            </button>
          </div>
          <h2 id="paperTitle">{p.title}</h2>
          <div className="tabs">
            {tabs.map(([id, name, Icon]) => (
              <button key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>
                <Icon size={16} />
                {name}
              </button>
            ))}
          </div>
        </div>
        <div className="readerContent" ref={content}>
          {profile.user && entry && (
            <div hidden={tab !== 'abstract'}>
              <PaperNote entry={entry} save={saveNote} onDirty={setDirty} />
            </div>
          )}
          {tab === 'abstract' ? (
            <>
              <h3>Authors</h3>
              <p className="text-sm">{p.authors.join(', ')}</p>
              <h3>Abstract</h3>
              <p>{readable(p.abstract)}</p>
            </>
          ) : (
            <>
              <div className="context">
                <Info size={17} />
                Based on the title and abstract only. Verify AI explanations against the full paper.
              </div>
              {profile.hosted && !profile.user ? (
                <div className="notice">
                  <p>Sign in to ask questions or generate an explanation.</p>
                  <button className="primary" onClick={openAccount}>
                    Sign in
                  </button>
                </div>
              ) : tab === 'chat' ? (
                <Chat chat={state} ask={ask} />
              ) : (
                <>
                  <h2>
                    {tab === 'summarize' ? 'Quick Research Summary' : 'Understand This Research'}
                  </h2>
                  {state?.error ? (
                    <Failure error={state.error} retry={() => ask()} />
                  ) : state?.data ? (
                    <Notes data={state.data} tab={tab} />
                  ) : (
                    busy
                  )}
                </>
              )}
            </>
          )}
        </div>
        <footer>
          <span role="status">{toast || (dirty ? 'Unsaved note' : 'arXiv · ' + p.code)}</span>
          <a className="secondary" target="_blank" rel="noreferrer" href={p.url}>
            Open original paper
            <ArrowUpRight size={16} />
          </a>
        </footer>
      </div>
    </dialog>
  )
}
