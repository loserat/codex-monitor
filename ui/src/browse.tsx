import { modelName, tr, locale } from './i18n'
import { Choices, Suggest } from './Choices'
import './forms.css'
import { useState, useMemo, type ReactNode } from 'react'
import {
  ChevronRight,
  Settings2,
  Search,
  ArrowDown,
  ArrowUp,
  FolderClosed,
  MessagesSquare,
  Pencil,
  Check,
} from 'lucide-react'
import {
  type Data,
  type Usage,
  type Settings,
  ranking,
  fmt,
  day,
  pct,
  sum,
  ratio,
  delta,
  moment,
  money,
  chatName,
  kind,
  count,
  fields,
  toggle,
} from './data'
import { Card, Empty, Trend, Bars } from './charts'

export type Save = (patch: Partial<Settings>) => Promise<boolean>
export type Open = (mode: string, id: string) => void
const unique = (rows: Usage[], by: (r: Usage) => string) => [...new Set(rows.map(by).filter(Boolean))]
const model = (e: Usage) => modelName(e.model || tr('Modell unbekannt'))
const groupOf = (data: Data) => new Map(data.projects.map((p) => [p.path_id, p.group]))
const project = (e: Usage) => e.project
const chat = (e: Usage) => e.chat
function summarize(rows: Usage[], data: Data, chatMode: boolean) {
  const agents = new Map<string, Set<string>>()
  for (const row of rows)
    if (row.parent && row.kind === 'agent') {
      if (!agents.has(row.parent)) agents.set(row.parent, new Set())
      agents.get(row.parent)!.add(row.chat)
    }
  const lookup = groupOf(data)
  return ranking(rows, chatMode ? chat : project).map(({ name: id, items, value }) => {
    const last = items[items.length - 1],
      cost = sum(items, 'eur')
    const title = chatMode ? chatName(last) : id
    const models = unique(items, model)
    const groups = unique(items, (r) => lookup.get(r.path_id) || '')
    return {
      id,
      title,
      models,
      groups,
      last,
      items,
      cost,
      ts: last.ts,
      total: value,
      cache: ratio(sum(items, 'cached'), sum(items, 'input')),
      children: chatMode
        ? agents.get(id)?.size || 0
        : count(
            items.filter((r) => r.kind === 'agent'),
            'chat',
          ),
      chats: count(
        items.filter((r) => r.kind === 'chat'),
        'chat',
      ),
      devices: unique(items, (r) => r.device),
      search: [
        title,
        id,
        last.project,
        ...groups,
        ...models,
        last.effort,
        last.parent,
        ...unique(items, (r) => r.device),
      ]
        .join(' ')
        .toLowerCase(),
    }
  })
}
type Summary = ReturnType<typeof summarize>[number]
const columns = {
  total: { title: 'Tokens', display: (r: Summary) => fmt(r.total, true) },
  cache: { title: 'Cache', display: (r: Summary) => pct(r.cache) },
  chats: { title: tr('Chats'), display: (r: Summary) => fmt(r.chats) },
  children: { title: tr('Subagenten'), display: (r: Summary) => fmt(r.children) },
  cost: { title: tr('API-Vergleich'), display: (r: Summary) => money(r.cost, 'EUR') },
  ts: { title: tr('Letzte Aktivität'), display: (r: Summary) => moment(r.ts) },
}
type Column = keyof typeof columns
export function Browse({
  rows,
  data,
  chatMode,
  open,
  edit,
}: {
  rows: Usage[]
  data: Data
  chatMode: boolean
  open: Open
  edit: () => void
}) {
  const [query, search] = useState(''),
    [type, filter] = useState(''),
    [which, sort] = useState<Column | 'title'>('total'),
    [asc, flip] = useState(false)
  const [more, setMore] = useState(40),
    [tune, tuning] = useState(false)
  const key = chatMode ? 'chat-cols' : 'project-cols'
  const [visible, show] = useState<string[]>(
    () =>
      JSON.parse(localStorage.getItem(key) || 'null') || [
        chatMode ? 'cache' : 'chats',
        'children',
        'cost',
        'total',
        'ts',
      ],
  )
  const entries = useMemo(() => summarize(rows, data, chatMode), [rows, data, chatMode])
  const groups = [...new Set(entries.flatMap((e) => e.groups))]
  const filtered = entries.filter(
    (e) =>
      (!type || (chatMode ? e.last.kind === type : e.groups.includes(type))) &&
      e.search.includes(query.trim().toLowerCase()),
  )
  const list = filtered.sort((a, b) => {
    const x = a[which],
      y = b[which]
    if (x == null || y == null) return Number(x == null) - Number(y == null)
    const cmp = typeof x === 'number' ? x - Number(y) : x.localeCompare(String(y), locale)
    return asc ? cmp : -cmp
  })
  const cols = (Object.keys(columns) as Column[]).filter((k) => !chatMode || k !== 'chats')
  const shown = cols.filter((k) => visible.includes(k))
  const Icon = chatMode ? MessagesSquare : FolderClosed
  const filterOptions: [string, string][] = chatMode
    ? Object.entries(kind)
    : groups.map((group) => [group, group])
  function sortHeading(column: Column | 'title', label: string) {
    const active = which === column
    return (
      <button
        key={column}
        type="button"
        className="link sort-heading"
        aria-pressed={active}
        aria-label={
          label + (active ? (asc ? tr(' · aufsteigend') : tr(' · absteigend')) : tr(' · sortieren'))
        }
        onClick={() => {
          flip(active ? !asc : column === 'title')
          sort(column)
        }}
      >
        {label}
        {active && (asc ? <ArrowUp /> : <ArrowDown />)}
      </button>
    )
  }
  return (
    <Card
      name={fmt(list.length) + (chatMode ? tr(' Sitzungen') : tr(' Projekte'))}
      action={
        !chatMode ? (
          <button className="link" onClick={edit}>
            <Pencil size={15} />
            {tr('Zuordnung')}
          </button>
        ) : null
      }
    >
      <div className="tools browse-search">
        <label className="search">
          <Search size={16} />
          <input
            aria-label={tr('Suche')}
            type="search"
            value={query}
            onChange={(e) => search(e.target.value)}
            placeholder={chatMode ? tr('Titel, Projekt, Modell, Gerät …') : tr('Projekt, Gruppe, Gerät …')}
          />
        </label>
        <button
          className="icon"
          aria-label={tr('Spalten anpassen')}
          aria-expanded={tune}
          onClick={() => tuning(!tune)}
        >
          <Settings2 />
        </button>
      </div>
      {(filterOptions.length > 0 || type) && (
        <Choices
          className="browse-types"
          label={chatMode ? tr('Sitzungstyp') : tr('Projektgruppe')}
          value={type}
          onChange={filter}
          searchable={filterOptions.length > 8}
          options={[['', chatMode ? tr('Alle Typen') : tr('Alle Gruppen')], ...filterOptions]}
        />
      )}
      {tune && (
        <div className="tools">
          {cols.map((k) => (
            <label className="check" key={k}>
              <input
                type="checkbox"
                checked={visible.includes(k)}
                onChange={() => {
                  const v = toggle(visible, k)
                  localStorage.setItem(key, JSON.stringify(v))
                  show(v)
                  if (k === which && !v.includes(k)) {
                    sort('title')
                    flip(true)
                  }
                }}
              />
              {columns[k].title}
            </label>
          ))}
        </div>
      )}
      <div
        className="table"
        style={{
          gridTemplateColumns:
            'minmax(130px,1fr) ' +
            shown
              .map((k) => (k === 'ts' ? '155px' : k === 'cost' || k === 'children' ? '105px' : '85px'))
              .join(' ') +
            ' 17px',
        }}
      >
        <div className="tablehead browse-sort" role="group" aria-label={tr('Sortieren')}>
          {sortHeading('title', tr('Name'))}
          {shown.map((column) => sortHeading(column, columns[column].title))}
          <span />
        </div>
        {list.slice(0, more).map((e) => (
          <button key={e.id} onClick={() => open(chatMode ? 'chat' : 'project', e.id)} className="tablerow">
            <span className="lead">
              <span className="mark">
                <Icon size={18} />
              </span>
              <span className="min-w-0">
                <b className="truncate block">{e.title}</b>
                <small className="truncate block">
                  {chatMode
                    ? [
                        kind[e.last.kind],
                        e.total == null ? tr('Verbrauch unbekannt') : '',
                        e.last.project,
                        ...e.models,
                        e.last.effort,
                        ...(data.local ? [] : e.devices),
                      ]
                        .filter(Boolean)
                        .join(' · ')
                    : [...(data.local ? [] : e.devices), ...e.groups, ...e.models].join(' · ')}
                </small>
              </span>
            </span>
            {shown.map((k) => (
              <span className={k === 'total' ? 'font-semibold' : ''} key={k}>
                <small>{columns[k].title} </small>
                {columns[k].display(e)}
              </span>
            ))}
            <ChevronRight className="arrow" size={16} />
          </button>
        ))}
      </div>
      {more < list.length && (
        <button className="wide" onClick={() => setMore(more + 40)}>
          {tr('Weitere anzeigen')}
        </button>
      )}
      {!list.length && <Empty />}
    </Card>
  )
}
export function Facts({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl>
      {items.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  )
}
export function Detail({
  local,
  rows,
  prev,
  id,
  chatMode,
  open,
  edit,
}: {
  rows: Usage[]
  prev: Usage[]
  id: string
  local: boolean
  chatMode: boolean
  open: Open
  edit: () => void
}) {
  const by = chatMode ? chat : project
  const items = rows.filter((r) => by(r) === id)
  if (!items.length) return <Empty />
  const last = items.at(-1)!,
    sub = rows.filter((r) => r.parent === id && r.kind === 'agent')
  const normal = items.filter((r) => r.kind === 'chat')
  const chats = count(normal, 'chat'),
    amount = sum(items),
    change = delta(amount, sum(prev.filter((r) => by(r) === id)))
  return (
    <div className="stack">
      <Card
        name={chatMode ? chatName(last) : id}
        action={
          !chatMode ? (
            <button className="link" onClick={edit}>
              {tr('Zuordnung')}
            </button>
          ) : null
        }
      >
        {(!local || chatMode) && (
          <p>
            {chatMode
              ? [kind[last.kind], last.project, last.chat].join(' · ')
              : unique(items, (r) => r.device).join(', ')}
          </p>
        )}
        <p>
          {amount == null && tr('Verbrauch unbekannt · Sitzungsbeginn ')}
          {moment(items[0].ts)} – {moment(last.ts)}
        </p>
        {chatMode && (
          <p>
            {unique(items, model).join(', ')} · Reasoning{' '}
            {unique(items, (r) => r.effort || '').join(', ') || tr('unbekannt')}
            {!local && ' · ' + unique(items, (r) => r.device).join(', ')}
          </p>
        )}
        {last.parent && (
          <p>
            {tr('Übergeordnet ·')}{' '}
            {rows.some((r) => r.chat === last.parent) ? (
              <button className="link" onClick={() => open('chat', last.parent!)}>
                {last.parent}
              </button>
            ) : (
              last.parent
            )}
          </p>
        )}
        <Facts
          items={[
            [fields.total, fmt(amount)],
            [tr('Anteil'), pct(ratio(amount, sum(rows)))],
            [tr('Vorperiodenvergleich'), pct(change)],
            [fields.input, fmt(sum(items, 'input'))],
            [fields.cached, fmt(sum(items, 'cached'))],
            [tr('Cache-Anteil'), pct(ratio(sum(items, 'cached'), sum(items, 'input')))],
            [fields.write, fmt(sum(items, 'write'))],
            [fields.output, fmt(sum(items, 'output'))],
            [fields.reasoning, fmt(sum(items, 'reasoning'))],
            [tr('Aufgaben'), fmt(count(items, 'task') || null)],
            [tr('Subagenten'), fmt(count(chatMode ? sub : items.filter((r) => r.kind === 'agent'), 'chat'))],
            [tr('Benutzerchats'), fmt(chats)],
            [tr('Ø pro Benutzerchat'), fmt(chats && sum(normal) != null ? sum(normal)! / chats : null)],
            [fields.eur, money(sum(items, 'eur'), 'EUR')],
            [fields.usd, money(sum(items, 'usd'), 'USD')],
          ]}
        />
        <small>
          {tr(
            'Nur bekannte Werte im gewählten Zeitraum. Cache und Reasoning sind Teilmengen. Der API-Vergleich beruht auf den hinterlegten Modellpreisen.',
          )}
        </small>
      </Card>
      <Trend rows={items} prev={prev.filter((r) => by(r) === id)} fine={chatMode} />
      {!chatMode && unique(items, (r) => r.device_id).length > 1 && (
        <Bars rows={items} by={(r) => r.device} name={tr('Geräte')} />
      )}
      {!chatMode && <Bars rows={items} by={model} name={tr('Modelle')} />}
      {(!chatMode || sub.length > 0) && (
        <Card name={chatMode ? tr('Direkte Subagenten') : tr('Zugehörige Sitzungen')}>
          {ranking(chatMode ? sub : items, chat).map((e) => (
            <button key={e.name} className="row listline w-full" onClick={() => open('chat', e.name)}>
              <span>{chatName(e.items[0])}</span>
              <b>
                {fmt(e.value, true)} <ChevronRight size={14} />
              </b>
            </button>
          ))}
        </Card>
      )}
    </div>
  )
}
export function Assign({ data, save }: { data: Data; save: Save }) {
  const [q, set] = useState('')
  const [patch, update] = useState(data.settings.projects)
  const [suggestFor, setSuggestFor] = useState('')
  const names = [
    ...new Set(data.projects.flatMap((p) => [p.name, patch[p.path_id]?.name || '']).filter(Boolean)),
  ]
  const paths = useMemo(() => new Map(data.events.map((r) => [r.path_id, r])), [data])
  const [ok, success] = useState(false)
  return (
    <form
      className="stack"
      onSubmit={async (e) => {
        e.preventDefault()
        success(await save({ projects: patch }))
      }}
    >
      {!data.local && (
        <p>
          {tr(
            'Gleichnamige Ordner auf verschiedenen Geräten bleiben getrennt. Vergib für beide Verzeichnisse denselben Projektnamen, um sie zusammenzuführen. Gruppen lassen sich in der Projektliste filtern. Leere Namen verwenden den Originalnamen.',
          )}
        </p>
      )}
      <input
        type="search"
        placeholder={tr('Verzeichnis suchen')}
        value={q}
        onChange={(e) => set(e.target.value)}
      />
      <button className="primary sticky top-0">
        {ok ? (
          <>
            <Check size={16} />
            {tr('Gespeichert')}
          </>
        ) : (
          tr('Zuordnungen speichern')
        )}
      </button>
      {data.projects
        .filter((p) =>
          (p.original + ' ' + p.name + ' ' + p.group + ' ' + p.device + ' ' + p.path_id)
            .toLowerCase()
            .includes(q.toLowerCase()),
        )
        .map((p) => {
          const event = paths.get(p.path_id)
          const v = patch[p.path_id] ?? { name: '', group: '', hidden: false, ...p.assignment }
          const change = (x: Partial<typeof v>) => {
            success(false)
            update({ ...patch, [p.path_id]: { ...v, ...x } })
          }
          return (
            <section key={p.path_id}>
              <div className="row hd">
                <b>
                  {p.original}
                  {!data.local && ' · ' + p.device}
                </b>
                <small>{p.path_id.slice(0, 12)}</small>
              </div>
              {event && (
                <p>
                  {chatName(event)} · {moment(event.ts)}
                </p>
              )}
              <div className="assignment-fields">
                <div onFocus={() => setSuggestFor(p.path_id)}>
                  <Suggest
                    label={tr('Projektname')}
                    placeholder={tr('Projektname')}
                    options={suggestFor === p.path_id ? names : []}
                    value={v.name}
                    onChange={(name) => change({ name })}
                  />
                </div>
                <input
                  placeholder={tr('Gruppe')}
                  aria-label={tr('Gruppe')}
                  onFocus={() => setSuggestFor('')}
                  value={v.group}
                  onChange={(e) => change({ group: e.target.value })}
                />
                <label className="check">
                  <input
                    type="checkbox"
                    checked={v.hidden}
                    onChange={(e) => change({ hidden: e.target.checked })}
                  />
                  {tr('Ausblenden')}
                </label>
              </div>
            </section>
          )
        })}
    </form>
  )
}
export function UsagePage({ rows, prev, period }: { rows: Usage[]; prev: Usage[]; period: string[] }) {
  const start = period[0] || day(rows[0]?.ts),
    end = period[1] || day()
  const days = 1 + (Date.parse(end) - Date.parse(start)) / 86400000
  const total = sum(rows),
    projects = count(rows, 'project')
  return (
    <>
      <Trend rows={rows} prev={prev} period={period} />
      <Card name={tr('Aufschlüsselung')}>
        <Facts
          items={[
            [tr('Ø pro Kalendertag'), fmt(total == null ? null : total / days)],
            [tr('Ø pro Stunde (24 h)'), fmt(total == null ? null : total / (days * 24))],
            [tr('Ø pro Projekt'), fmt(total == null || !projects ? null : total / projects)],
            [tr('Eingabe'), fmt(sum(rows, 'input'))],
            [tr('Davon Cache'), fmt(sum(rows, 'cached'))],
            [tr('Cache Write'), fmt(sum(rows, 'write'))],
            [tr('Ausgabe'), fmt(sum(rows, 'output'))],
            [tr('Davon Reasoning'), fmt(sum(rows, 'reasoning'))],
            [tr('Messungen'), fmt(rows.length)],
          ]}
        />
        <small>
          {tr(
            'Mittelwerte verteilen die erfassten Tokens auf den kompletten Auswahlzeitraum, einschließlich angebrochener Tage. Tokens sind kein Maß für das Restkontingent.',
          )}
        </small>
      </Card>
      <div className="grid2">
        <Bars rows={rows} by={(r) => kind[r.kind]} name={tr('Sitzungstypen')} />
        <Bars rows={rows} by={(r) => r.project} name={tr('Projekte')} />
      </div>
    </>
  )
}
