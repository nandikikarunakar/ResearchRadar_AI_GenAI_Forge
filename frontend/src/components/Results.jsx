import { readable } from '../services/abstract'
import {
  Bookmark,
  ArrowUpRight,
  Sparkles,
  UsersRound,
  RefreshCw,
  SearchX,
  SlidersHorizontal,
  ChevronDown,
  ArrowDownWideNarrow,
  ChevronLeft,
  ChevronRight,
  LibraryBig,
} from 'lucide-react'
import { paperLabel } from '../services/dates'
import { categories } from './Navigation'

export function Failure({ error, retry }) {
  return (
    <div className="notice" role="alert">
      <p>{error}</p>
      <button className="secondary" onClick={retry}>
        <RefreshCw size={15} />
        Retry
      </button>
    </div>
  )
}

export function Skeleton({ small = false }) {
  return (
    <div
      className={'animate-pulse ' + (small ? 'space-y-5 py-4' : 'card skeleton')}
      role="status"
      aria-label="Loading papers"
    >
      <div className="h-3 w-1/3 rounded bg-slate-100" />
      <div className="h-5 w-5/6 rounded bg-slate-200" />
      <div className="h-3 rounded bg-slate-100" />
      <div className="h-3 w-3/4 rounded bg-slate-100" />
      {!small && <div className="h-9 w-2/5 rounded-lg bg-violet-100" />}
    </div>
  )
}

export function Save({ saved, toggle, busy }) {
  const label = saved ? 'Remove from saved research' : 'Save research'
  return (
    <button
      className={'icon save ' + (saved ? 'selected' : '')}
      title={label}
      aria-label={label}
      aria-pressed={saved}
      aria-busy={!!busy}
      disabled={!!busy}
      onClick={toggle}
    >
      <Bookmark size={20} fill={saved ? 'currentColor' : 'none'} />
    </button>
  )
}

export function Badge({ paper }) {
  const color = categories.find((c) => c[0] === paper.group)?.[3] || 'blue'
  return (
    <span className={'badge ' + color} title={paper.code}>
      {paper.category}
    </span>
  )
}

function Paper({ paper: p, zone, open, saved, toggle, pending }) {
  return (
    <article className="card paper">
      <div className="meta">
        <Badge paper={p} />
        <span>{p.source}</span>
        <i />
        {paperLabel(p, zone)}
        <Save busy={pending.has(p.id)} saved={saved} toggle={() => toggle(p)} />
      </div>
      <h3>
        <button onClick={() => open(p, 'abstract')}>{p.title}</button>
      </h3>
      <button className="authors" title={p.authors.join(', ')} onClick={() => open(p, 'abstract')}>
        <UsersRound size={16} />
        <span className="truncate">
          {p.authors.slice(0, 3).join(', ')}
          {p.authors.length > 3 ? ' et al.' : ''}
        </span>
      </button>
      <p className="preview line-clamp-2">{readable(p.abstract)}</p>
      <div className="flex flex-wrap items-center gap-2.5">
        <button className="primary" onClick={() => open(p, 'understand')}>
          <Sparkles size={16} />
          Understand This Research
        </button>
        <a className="secondary" href={p.url} rel="noreferrer" target="_blank">
          Read Research
          <ArrowUpRight size={16} />
        </a>
      </div>
    </article>
  )
}

export function Results({
  feed,
  title,
  sort,
  pending,
  onSort,
  page,
  move,
  open,
  saved,
  toggle,
  reset,
  library,
  filter,
  zone,
  onFilter,
}) {
  const { data, error, loading, retry } = feed
  return (
    <section id="results">
      <div className="sectionTitle">
        <h2>{title}</h2>
        <label className={'select ' + (filter ? 'active' : '')} title="Filter by category">
          <SlidersHorizontal size={15} />
          <span>Filter</span>
          <select
            aria-label="Filter by category"
            value={filter}
            onChange={(e) => onFilter(e.target.value)}
          >
            <option value="">All categories</option>
            {categories.map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label className="select" title="Sort by submission date">
          <ArrowDownWideNarrow size={16} />
          {sort === 'newest' ? 'Newest' : 'Oldest'}
          <ChevronDown size={14} />
          <select
            aria-label="Sort by submission date"
            value={sort}
            onChange={(e) => onSort(e.target.value)}
          >
            <option value="newest">Newest</option>
            <option value="oldest">Oldest</option>
          </select>
        </label>
      </div>
      {filter && (
        <button className="filterTag" onClick={() => onFilter('')}>
          {categories.find((c) => c[0] === filter)[1]} ×
        </button>
      )}
      {loading ? (
        <>
          <Skeleton />
          <Skeleton />
        </>
      ) : error ? (
        <div className="card">
          <Failure {...{ error, retry }} />
        </div>
      ) : !data?.items?.length ? (
        <div className="card notice empty">
          {library && !filter ? <LibraryBig /> : <SearchX />}
          <h3>{library && !filter ? 'Your reading list is empty' : 'No matching papers'}</h3>
          <p>
            {library && !filter
              ? 'Use the bookmark on a paper to keep it in this browser.'
              : 'Try a broader term or a different category.'}
          </p>
          <button className="secondary" onClick={reset}>
            Discover Research
          </button>
        </div>
      ) : (
        <>
          {data.items.map((p) => (
            <Paper
              key={p.id}
              paper={p}
              zone={zone}
              {...{ open, toggle, pending }}
              saved={saved.some((s) => s.id === p.id)}
            />
          ))}
          {(page > 1 || data.more) && (
            <div className="pager">
              <button className="secondary" onClick={() => move(page - 1)} disabled={page === 1}>
                <ChevronLeft size={15} />
                Previous
              </button>
              Page {page}
              <button className="secondary" onClick={() => move(page + 1)} disabled={!data.more}>
                Next
                <ChevronRight size={15} />
              </button>
            </div>
          )}
        </>
      )}
    </section>
  )
}
