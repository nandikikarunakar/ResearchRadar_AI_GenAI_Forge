import { TrendingUp, ArrowUpRight, Star, ArrowRight, Sparkles, Search, X } from 'lucide-react'
import Wave from './Wave'
import { Failure, Skeleton } from './Results'
import { paperDay } from '../services/dates'
import useFeed from '../hooks/useFeed'

export function Hero({ value, setValue, search, input, compact }) {
  return (
    <section className={'hero ' + (compact ? 'compact' : '')}>
      <Wave />
      <div className="relative">
        {!compact && (
          <>
            <h1>
              Knowledge begins with <em>curiosity.</em>
            </h1>
            <p>Discover the latest research and understand the ideas changing our world.</p>
          </>
        )}
        <form
          role="search"
          onSubmit={(e) => {
            e.preventDefault()
            if (!value.trim()) {
              input.current.focus()
              input.current.setCustomValidity('Enter a paper title, topic or author.')
              input.current.reportValidity()
              return
            }
            search(value)
          }}
        >
          <Search size={21} />
          <input
            ref={input}
            type="text"
            maxLength={150}
            value={value}
            onChange={(e) => {
              e.target.setCustomValidity('')
              setValue(e.target.value)
            }}
            onBlur={(e) => e.target.setCustomValidity('')}
            aria-label="Search research papers"
            title="For author matches, type author: followed by the name"
            placeholder="Search papers, topics, or authors…"
          />
          {value && (
            <button
              type="button"
              className="icon"
              aria-label="Clear search"
              onClick={() => {
                input.current.setCustomValidity('')
                setValue('')
                search('')
              }}
            >
              <X size={17} />
            </button>
          )}
          <button className="primary">
            Search
            <ArrowRight size={16} />
          </button>
        </form>
      </div>
    </section>
  )
}

function Picks({ open, zone }) {
  const feed = useFeed('research/picks')
  return (
    <section className="card sidecard">
      <h2>
        <Star size={20} />
        Editor's Picks
      </h2>
      {feed.loading ? (
        <Skeleton small />
      ) : feed.error ? (
        <Failure {...feed} />
      ) : (
        feed.data.items.map((p, i) => (
          <button key={p.id} className="pick" onClick={() => open(p, 'abstract')}>
            <span className={'art art' + i} aria-hidden="true">
              <svg viewBox="0 0 60 60">
                {Array.from({ length: 18 }, (_, j) => (
                  <ellipse
                    key={j}
                    cx="30"
                    cy="30"
                    rx={8 + j * 0.31}
                    ry={23 - j * 0.15}
                    transform={'rotate(' + (j * 10 + i * 55) + ' 30 30)'}
                  />
                ))}
              </svg>
            </span>
            <span>
              <strong className="line-clamp-3">{p.title}</strong>
              <small>
                {p.authors[0]}
                {p.authors.length > 1 ? ' et al.' : ''} · {paperDay(p, zone).slice(0, 4)}
              </small>
            </span>
          </button>
        ))
      )}
    </section>
  )
}

export function Explore({ search, open, zone, feed }) {
  return (
    <div className="sidecol">
      <section className="card sidecard">
        <h2 title="Most frequently matched topics in the latest arXiv sample">
          <TrendingUp size={21} />
          Trending Topics
        </h2>
        {feed.loading ? (
          <Skeleton small />
        ) : feed.error ? (
          <Failure {...feed} />
        ) : (
          <>
            {feed.data.topics.map(({ name, count }, i) => (
              <button
                className="topic"
                key={name}
                title={count + ' matches in the latest ' + feed.data.sample_size + ' papers'}
                onClick={() => search(name, true)}
              >
                <span>0{i + 1}</span>
                {name}
                <ArrowUpRight size={16} />
              </button>
            ))}
            {!feed.data.topics.length && (
              <p className="text-sm text-slate-500">No repeated topics in this sample.</p>
            )}
          </>
        )}
      </section>
      {!feed.loading && <Picks open={open} zone={zone} />}
    </div>
  )
}

export function About({ go }) {
  return (
    <div className="about card">
      <h1>
        ResearchRadar AI <small>v2.2</small>
      </h1>
      <p>Discover Research. Understand Innovation.</p>
      <h2>Explore a field</h2>
      <p>
        Use <b>author: Ashish Vaswani</b> to search by author, or browse a selection of computer
        science, physics and quantitative biology categories. Paper dates follow the calendar time
        zone, which defaults to India Standard Time. Older bookmarks with only a date retain their
        UTC label. Preprints may still be awaiting peer review.
      </p>
      <h2>How the dashboard works</h2>
      <p>
        Trending Topics ranks selected phrases by how often they occur in a recent sample of up to
        50 papers. It measures frequency in this sample, not citation counts or global popularity.
        Editor's Picks are hand-selected papers retrieved from arXiv.
      </p>
      <h2>Study a paper</h2>
      <p>
        Open a paper title to read the full abstract. Choose Understand, Quick Summary or Ask AI to
        send the title and abstract to Gemini. Chat also sends your question and recent messages for
        this paper. Check important claims in the original paper.
      </p>
      <h2>Keep your reading list</h2>
      <p>
        Guest bookmarks stay in this browser. When you sign in, your bookmarks and private notes are
        stored under your account on this server. You can copy guest bookmarks from Saved Research.
        Conversations and generated explanations clear on refresh. Hosted AI requires a signed-in
        account.
      </p>
      <p className="my-6">
        Thank you to arXiv for use of its open access interoperability. ResearchRadar AI is
        independent of arXiv.
      </p>
      <button className="primary" onClick={() => go('home')}>
        <Sparkles size={16} />
        Discover Research
      </button>
    </div>
  )
}
