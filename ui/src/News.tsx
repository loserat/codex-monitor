import { tr, language, known } from './i18n'
import { useState } from 'react'
import {
  ArrowUpRight,
  Check,
  CheckCheck,
  ChevronDown,
  ChevronRight,
  Circle,
  Radio,
  Search,
  Undo2,
  X,
} from 'lucide-react'
import { type Data, day, date, moment, now, groups, shift } from './data'
import type { Save } from './browse'
import { Attribution, Service, useValidity } from './GlobalResets'
import { Choices } from './Choices'
import './news.css'
import './filter-choices.css'

type Story = Data['news'][number]
const DAY = 86400
const resetSource = 'codex-reset.com'
const topics: Record<string, string[]> = {
  Sonderresets: ['Sonderreset', 'Reset-Guthaben', 'Reset-Hinweis'],
  'Limits & Preise': ['Kontingent', 'Preise', 'Abonnement'],
  Modelle: ['Modell'],
  Updates: ['Version', 'Funktionen'],
  Dienststatus: ['Störung', 'Behoben', 'Wartung'],
  Vorabversionen: ['Vorabversion'],
  Hintergrund: ['Hintergrund'],
}
const normalize = (text: string) => text.toLowerCase().replace(/[‐‑–—]/g, '-')
const focus = (n: Story, seconds: number) => n.relevant && n.ts <= now() && n.ts > now() - seconds
export function freshCount(data: Data) {
  const read = new Set(data.settings.read)
  return data.news.filter((n) => focus(n, 7 * DAY) && !read.has(n.id)).length
}
// Only link exact, locally observed model names. Normalize punctuation used in public titles.
const modelWords = (s: string) =>
  ' ' +
  normalize(s)
    .replace(/[^a-z0-9]+/g, ' ')
    .trim() +
  ' '
function heading(n: Story) {
  if (n.version) return 'Codex CLI ' + n.version
  if (n.category === 'Vorabversion') return 'Codex CLI ' + n.title
  if (language === 'en') return known(n.title)
  return n.title
    .replace(/^Retiring (GPT.+?) in (.+)$/i, 'Einstellung von $1 in $2')
    .replace(/^(Einstellung von .*?) and /g, '$1 und ')
    .replace(/^(Einstellung von .+ in )ChatGPT and Codex$/, '$1ChatGPT und Codex')
    .replace(/^Upcoming retirement of (GPT.+)$/i, 'Angekündigte Einstellung von $1')
    .replace(/^Codex app$/i, 'Codex-App')
}
function excerpt(n: Story) {
  if (n.category === 'Vorabversion' && n.summary === 'Release ' + n.title) return ''
  return known(n.summary)
    .replace(/^New Features\s+/i, '')
    .replace(/^Status:\s*(Resolved|Completed)\s*/i, '')
    .replace(/\s*\(\s*#\d+[\d#,\s]*\)/g, '')
    .replace(/\s+([.,])/g, '$1')
}
function dayLabel(key: string) {
  return key === day() ? tr('Heute') : key === shift(day(), -1) ? tr('Gestern') : date(key)
}
function Context({ data, limits }: { data: Data; limits: () => void }) {
  const feed = data.codex_reset
  const valid = useValidity(feed)
  const release = data.news.find((n) => n.version && n.relevant)
  const last = valid(feed?.timeline) ? feed?.timeline?.resets[0] : undefined
  return (
    <section className="news-context">
      <h2>
        <Radio size={16} /> {tr('Codex-Status')}
      </h2>
      <Service state={valid(feed?.status) ? feed?.status?.state : undefined} />
      {release && (
        <a href={release.url} target="_blank" rel="noopener noreferrer">
          <small>{tr('Letzte gemeldete CLI-Version')}</small>
          <span>
            {release.version} <ArrowUpRight size={14} />
          </span>
        </a>
      )}
      {last && (
        <button className="link" onClick={limits}>
          <small>{tr('Letzte globale Reset-Meldung')}</small>
          <span>
            {moment(last.ts)} <ChevronRight size={14} />
          </span>
        </button>
      )}
      {feed && (
        <small>
          {tr('Status und Resets von')} <Attribution />
        </small>
      )}
    </section>
  )
}

export function News({
  data,
  save,
  busy,
  limits,
  model,
}: {
  data: Data
  save: Save
  busy: boolean
  limits: () => void
  model: (name: string) => void
}) {
  const models = data.stats.model_history.all.models.filter((m) => m.name.startsWith('gpt-'))
  const [all, setAll] = useState(false)
  const [query, search] = useState('')
  const [topic, filterTopic] = useState('')
  const [source, filterSource] = useState('')
  const [sourceQuery, searchSources] = useState('')
  const [unread, onlyUnread] = useState(false)
  const [limit, more] = useState(12)
  const [undo, setUndo] = useState<string[]>([])
  const read = new Set(data.settings.read)
  const failed = data.stats.news_failed ?? []
  const sources = [...new Set([...data.news.map((n) => n.source), ...failed])].sort()
  const visibleSources = sources.filter(
    (s) => sources.length <= 7 || s === source || normalize(s).includes(normalize(sourceQuery.trim())),
  )
  const text = normalize(query.trim())
  const narrowed = !!(source || topic || text)
  const focused = !all && !narrowed
  const highlighted = data.news.filter((n) => focus(n, 30 * DAY))
  const list = (focused ? highlighted : data.news).filter(
    (n) =>
      (!unread || !read.has(n.id)) &&
      (!source || source === n.source) &&
      (!topic || topics[topic].includes(n.category)) &&
      (!text ||
        normalize([n.title, heading(n), excerpt(n), known(n.category), n.source].join(' ')).includes(text)),
  )
  const unreadIds = list.filter((n) => !read.has(n.id)).map((n) => n.id)
  const count = freshCount(data)
  const sections = groups(list.slice(0, limit), (n) =>
    focused && n.source === resetSource && n.category === 'Sonderreset' ? 'resets' : day(n.ts),
  )
  function reset(archive = false) {
    setAll(archive)
    search('')
    filterTopic('')
    filterSource('')
    searchSources('')
    onlyUnread(false)
    more(12)
  }
  async function mark(ids: string[], asRead: boolean) {
    const next = new Set(read)
    ids.forEach((id) => (asRead ? next.add(id) : next.delete(id)))
    if (await save({ read: [...next] })) setUndo(asRead ? ids : [])
  }
  const chooseSource = (v: string) => {
    filterSource(v)
    more(12)
  }
  return (
    <div className="news-layout">
      <section className="news-stream">
        <div className="news-top">
          <div className="news-tabs">
            <button aria-pressed={focused} onClick={() => reset()}>
              {tr('Im Fokus')}{' '}
              {count > 0 && (
                <b title={tr('Ungelesen in den letzten sieben Tagen')}>
                  {count} {tr('neu')}
                </b>
              )}
            </button>
            <button aria-pressed={!focused} onClick={() => reset(true)}>
              {tr('Alle')} <span>{data.news.length}</span>
            </button>
          </div>
          <button
            className="link mark-batch"
            disabled={busy || !unreadIds.length}
            onClick={() => mark(unreadIds, true)}
          >
            <CheckCheck size={16} />{' '}
            {unreadIds.length ? unreadIds.length + tr(' als gelesen') : tr('Alles gelesen')}
          </button>
        </div>
        <div className="news-filters">
          <label className="news-search">
            <Search size={16} />
            <input
              aria-label={tr('Alle Meldungen durchsuchen')}
              type="search"
              placeholder={tr('Meldungen suchen')}
              value={query}
              onChange={(e) => {
                search(e.target.value)
                more(12)
              }}
            />
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={unread}
              onChange={(e) => {
                onlyUnread(e.target.checked)
                more(12)
              }}
            />
            {tr('Ungelesen')}
          </label>
          <Choices
            label={tr('Meldungen')}
            className="news-topics"
            value={topic}
            onChange={(v) => {
              filterTopic(v)
              more(12)
            }}
            options={[
              ['', tr('Alle Themen')],
              ...Object.keys(topics).map((k): [string, string] => [k, known(k)]),
            ]}
          />
          <Choices
            label={tr('Nach Quelle filtern')}
            className="news-sources"
            searchable
            value={source}
            onChange={chooseSource}
            options={[['', tr('Alle Quellen')], ...sources.map((s): [string, string] => [s, s])]}
          />
        </div>
        <div className="news-results" aria-live="polite">
          <small>
            {list.length} {list.length === 1 ? tr('Meldung') : tr('Meldungen')}
            {focused ? tr(' · letzte 30 Tage') : ''}
            {source ? ' · ' + source : ''}
          </small>
          {(narrowed || unread) && (
            <button className="link" onClick={() => reset(all)}>
              <X size={14} /> {tr('Filter löschen')}
            </button>
          )}
          {undo.length > 0 && (
            <button className="link" disabled={busy} onClick={() => mark(undo, false)}>
              <Undo2 size={14} /> {tr('Rückgängig')}
            </button>
          )}
        </div>
        {failed.length > 0 && (
          <p className="news-warning">
            {tr('Abruf fehlgeschlagen ·')} {failed.join(', ')}
            {tr('. Gespeicherte Meldungen bleiben sichtbar.')}
          </p>
        )}
        {!!list.length ? (
          sections.map(([key, rows]) => (
            <div key={key} className={key === 'resets' ? 'news-day reset-bulletin' : 'news-day'}>
              {key === 'resets' ? (
                <>
                  <div className="bulletin-heading">
                    <h3>{tr('Globale Sonderresets')}</h3>
                    <Attribution />
                  </div>
                  <p>
                    {tr('Öffentliche Meldungen.')}{' '}
                    <button className="link" onClick={limits}>
                      {tr('Eigenes Kontingent prüfen')} <ChevronRight size={13} />
                    </button>
                  </p>
                </>
              ) : (
                <h2>
                  <time dateTime={key}>{dayLabel(key)}</time>
                </h2>
              )}
              {rows.map((n) => {
                const isRead = read.has(n.id)
                const words = modelWords(n.title + ' ' + n.summary)
                const mentioned = models.filter((m) => words.includes(modelWords(m.name)))
                const title = key === 'resets' ? moment(n.ts) + tr(' Uhr') : heading(n)
                const action = isRead ? tr('Als ungelesen markieren') : tr('Als gelesen markieren')
                return (
                  <article key={n.id} data-read={isRead} data-topic={n.category}>
                    <button
                      className="news-mark"
                      title={action}
                      aria-label={action + ' · ' + title}
                      disabled={busy}
                      onClick={() => mark([n.id], !isRead)}
                    >
                      {isRead ? <Check size={16} /> : <Circle size={9} fill="currentColor" />}
                    </button>
                    <div className="story">
                      {key !== 'resets' && (
                        <div className="story-info">
                          <span>{known(n.category)}</span>
                          {n.source === resetSource ? <Attribution /> : <small>{n.source}</small>}
                          {n.source !== 'OpenAI Help Center' && (
                            <time dateTime={new Date(n.ts * 1000).toISOString()}>
                              {moment(n.ts).slice(-5)}
                            </time>
                          )}
                          {n.relevant && !focused && <small className="news-relevant">Relevant</small>}
                        </div>
                      )}
                      <h3>
                        <a
                          href={n.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={known(n.title)}
                          onClick={() => {
                            if (!isRead && !busy) mark([n.id], true)
                          }}
                        >
                          {title}
                          <ArrowUpRight size={15} />
                        </a>
                      </h3>
                      {key !== 'resets' && excerpt(n) && <p>{excerpt(n)}</p>}
                      {mentioned.map((m) => (
                        <button key={m.name} className="link story-model" onClick={() => model(m.name)}>
                          {tr('Deine Nutzung ·')} {m.name} <ChevronRight size={14} />
                        </button>
                      ))}
                    </div>
                  </article>
                )
              })}
            </div>
          ))
        ) : (
          <div className="news-empty">
            <h3>{unread ? tr('Keine ungelesenen Treffer') : tr('Keine passenden Meldungen')}</h3>
            <button className="link" onClick={() => reset(true)}>
              {tr('Alle Meldungen anzeigen')}
            </button>
          </div>
        )}
        {list.length > limit && (
          <button className="news-more" onClick={() => more(limit + 12)}>
            <ChevronDown size={16} /> {tr('Weitere Meldungen (')}
            {list.length - limit})
          </button>
        )}
        <small className="news-stamp">
          {tr('Offizielle Quellen · Letzter Abruf')} {moment(data.stats.news_ts)}
        </small>
      </section>
      <div className="news-side">
        <Context data={data} limits={limits} />
        <section className="source-panel" aria-label={tr('Nach Quelle filtern')}>
          <h2>{tr('Quellen')}</h2>
          {sources.length > 7 && (
            <input
              aria-label={tr('Quellen durchsuchen')}
              type="search"
              placeholder={tr('Quelle suchen')}
              value={sourceQuery}
              onChange={(e) => searchSources(e.target.value)}
            />
          )}
          {['', ...visibleSources].map((s) => (
            <button key={s} aria-pressed={s === source} onClick={() => chooseSource(s === source ? '' : s)}>
              <span>{s || tr('Alle Quellen')}</span>
              <b>{s ? data.news.filter((n) => n.source === s).length : data.news.length}</b>
            </button>
          ))}
          <small>
            {tr('Letzter Abruf ·')} {moment(data.stats.news_ts)}
          </small>
        </section>
      </div>
    </div>
  )
}
