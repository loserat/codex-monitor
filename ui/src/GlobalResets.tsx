import { tr } from './i18n'
import { useEffect, useState } from 'react'
import { ArrowUpRight, ChevronRight, Radio, History } from 'lucide-react'
import { shortDate, day, hour, moment, now, pct, type Data } from './data'
import './global-resets.css'

type Reading = { ts: number; until: number; stale: boolean }
type Announcement = { kind: 'reset' | 'grant'; ts: number; url: string }
export type ResetFeed = {
  source: string
  forecast?: Reading & {
    p24: number
    p48: number
    confidence: 'low' | 'medium' | 'high' | null
    watch: boolean
    last: number | null
  }
  status?: Reading & { state: string; surfaces: Record<string, string> }
  timeline?: Reading & { resets: Announcement[]; grants: Announcement[] }
}

const levels = { low: tr('gering'), medium: tr('mittel'), high: tr('hoch') }
const services: Record<string, string> = {
  desktop: 'Desktop',
  cli: 'CLI',
  api: 'API',
  vscode: 'VS Code',
  web: 'Web',
}
const states: Record<string, string> = {
  operational: tr('Betriebsbereit'),
  degraded_performance: tr('Eingeschränkt'),
  degraded: tr('Eingeschränkt'),
  partial_outage: tr('Teilausfall'),
  major_outage: tr('Ausfall'),
  outage: tr('Ausfall'),
  under_maintenance: tr('Wartung'),
  unknown: tr('Unbekannt'),
}
const stamp = (t: number) => shortDate(day(t)) + ' · ' + hour(t)

// Re-evaluate the provider's absolute expiry even if the dashboard loses connectivity.
export function useValidity(feed?: ResetFeed) {
  const [, tick] = useState(0)
  useEffect(() => {
    const refresh = () => tick((n) => n + 1)
    const expires = [feed?.forecast, feed?.timeline, feed?.status].map((r) => r?.until ?? 0)
    const timers = expires
      .filter((t) => t > now())
      .map((t) => window.setTimeout(refresh, t * 1000 - Date.now() + 30))
    document.addEventListener('visibilitychange', refresh)
    return () => {
      timers.forEach((id) => clearTimeout(id))
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [feed])
  return (item?: Reading) => Boolean(item && !item.stale && item.until > now())
}
export function Attribution() {
  return (
    <a
      className="reset-credit"
      href="https://codex-reset.com/"
      target="_blank"
      rel="noopener noreferrer"
      aria-label={tr('Daten von codex-reset.com')}
    >
      codex-reset.com <ArrowUpRight size={12} />
    </a>
  )
}
export function Service({ state }: { state?: string }) {
  const current = state && states[state] ? state : 'unknown'
  return (
    <span className="codex-service" data-state={current}>
      <i />
      Codex · {states[current]}
    </span>
  )
}
export function ResetStrip({ feed, open }: { feed?: ResetFeed; open: () => void }) {
  const valid = useValidity(feed)
  if (!feed) return null
  const f = valid(feed.forecast) ? feed.forecast : undefined
  const status = valid(feed.status) ? feed.status : undefined
  return (
    <div className="reset-strip">
      <button
        className="plain"
        onClick={open}
        aria-label={tr('Globale Sonderresets und Codex-Status öffnen')}
      >
        <span className="global-heading">
          <Radio size={16} /> {tr('Globale Reset-Chance')} <ChevronRight size={14} />
        </span>
        {f ? (
          <span className="global-odds">
            <span>
              24 h <b>{pct(f.p24)}</b>
            </span>
            <span>
              48 h <b>{pct(f.p48)}</b>
            </span>
          </span>
        ) : (
          <span className="global-odds">
            {feed.forecast ? tr('Prognose veraltet') : tr('Prognose nicht verfügbar')}
          </span>
        )}
        {f?.watch ? (
          <span className="global-watch">{tr('Hinweis aktiv')}</span>
        ) : f?.last ? (
          <span className="global-last">
            {tr('Zuletzt gemeldet am')} {stamp(f.last)}
          </span>
        ) : null}
        {status && <Service state={status.state} />}
      </button>
      <Attribution />
    </div>
  )
}
function EventLink({ event }: { event: Announcement }) {
  return (
    <a className="reset-credit" target="_blank" rel="noopener noreferrer" href={event.url}>
      {moment(event.ts)} <ArrowUpRight size={13} />
    </a>
  )
}

export function ResetPanel({ data }: { data: Data }) {
  const feed = data.codex_reset
  const valid = useValidity(feed)
  if (!feed) return null
  const { forecast: f, status, timeline } = feed
  const fresh = f && valid(f)
  const events = timeline?.resets ?? []
  const last = Math.max(f?.last ?? 0, events[0]?.ts ?? 0)
  const link = events.find((e) => e.ts === last)
  const local = data.stats.resets?.find((r) => r.key === 'codex/10080')
  const rows = Object.entries(services).filter(([id]) => status && id in status.surfaces)
  return (
    <section className="global-panel">
      <div className="global-heading">
        <Radio size={18} />
        <h2>{tr('Globale Sonderresets')}</h2>
        <Attribution />
      </div>
      <div className="global-facts">
        <div>
          <h3>{tr('Wahrscheinlichkeit')}</h3>
          {f && fresh ? (
            <>
              {([24, 48] as const).map((h) => {
                const value = h === 24 ? f.p24 : f.p48
                return (
                  <div className="probability" key={h}>
                    <span>
                      {tr('Binnen')} {h} h
                    </span>
                    <span className="prob-track">
                      <i style={{ width: value + '%' }} />
                    </span>
                    <b>{pct(value)}</b>
                  </div>
                )
              })}
              <small>
                {f.confidence ? tr('Aussagekraft ') + levels[f.confidence] + ' · ' : ''}
                {tr('Stand')} {stamp(f.ts)}
              </small>
            </>
          ) : (
            <p>{f ? tr('Prognose veraltet · ') + moment(f.ts) : tr('Keine aktuelle Prognose')}</p>
          )}
        </div>
        <div>
          <h3>{tr('Letzte globale Meldung')}</h3>
          <b>{link ? <EventLink event={link} /> : last ? moment(last) : tr('Keine Daten')}</b>
          <small>
            {last && local && local.ts >= last
              ? tr('Wochenreset im Konto erkannt am ') + stamp(local.ts)
              : last
                ? tr('Seit der Meldung ist in deinen Messungen kein Wochenreset bestätigt.')
                : tr('Unabhängig von deinem persönlichen Reset.')}
          </small>
          {f?.watch && fresh && (
            <span className="global-watch">{tr('Neuer Hinweis · noch unbestätigt')}</span>
          )}
        </div>
        <div>
          <h3>{tr('Dienststatus')}</h3>
          {status && valid(status) ? (
            <>
              <Service state={status.state} />
              <small>
                {tr('Geprüft am')} {stamp(status.ts)}
              </small>
            </>
          ) : (
            <p>{status ? tr('Status veraltet · ') + moment(status.ts) : tr('Status nicht verfügbar')}</p>
          )}
        </div>
      </div>
      <div className="global-foot">
        <small>{tr('Die Prognose verändert dein Tagesbudget und deinen Reset-Termin nicht.')}</small>
        <details>
          <summary>
            <History size={15} /> {tr('Verlauf & Dienste')} <ChevronRight size={14} />
          </summary>
          <div className="global-history">
            <div>
              <h3>{tr('Bestätigte globale Meldungen')}</h3>
              {timeline && !valid(timeline) && (
                <small>
                  {tr('Älterer Stand ·')} {moment(timeline.ts)}
                </small>
              )}
              {events.length ? (
                events.map((e) => (
                  <div key={e.ts}>
                    <EventLink event={e} />
                  </div>
                ))
              ) : (
                <p>{tr('Kein Verlauf verfügbar')}</p>
              )}
              {timeline?.grants[0] && (
                <div className="global-grant">
                  {tr('Separate Meldung zu Reset-Guthaben')} <EventLink event={timeline.grants[0]} />
                </div>
              )}
            </div>
            <div>
              <h3>{tr('Codex-Dienste')}</h3>
              {valid(status) && rows.length ? (
                rows.map(([id, label]) => (
                  <div key={id} className="service-row">
                    {label}
                    <span>{states[status!.surfaces[id]] ?? tr('Unbekannt')}</span>
                  </div>
                ))
              ) : (
                <p>{tr('Keine aktuellen Statusdaten')}</p>
              )}
              <a
                className="reset-credit"
                href="https://status.openai.com/"
                target="_blank"
                rel="noopener noreferrer"
              >
                OpenAI Status <ArrowUpRight size={12} />
              </a>
            </div>
          </div>
        </details>
      </div>
    </section>
  )
}
