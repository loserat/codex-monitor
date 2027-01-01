import { tr } from './i18n'
import { useId } from 'react'
import { revealChart } from './motion'
import { ArrowUpRight } from 'lucide-react'
import { fmt, hour, day, now, type Limit } from './data'
import { recentPace } from './quota'

export function RecentUsage({ samples, open }: { samples: Limit[]; open: () => void }) {
  const time = now()
  const { points, delta, hourly, hours } = recentPace(samples, time)
  const first = points[0],
    last = points.at(-1)
  const low = points.reduce((min, p) => Math.min(min, p.used!), 100)
  const high = points.reduce((max, p) => Math.max(max, p.used!), 0)
  const width = first && last ? last.ts - first.ts : 0
  const average = width >= 1800 && delta != null ? (delta * 3600) / width : null
  const pos = (r: Limit) => [
    width ? 4 + ((r.ts - first.ts) * 292) / width : 150,
    34 - (29 * (r.used! - low)) / Math.max(high - low, 1),
  ]
  const shade = useId()
  const areas: string[] = []
  const paths: string[] = []
  const gaps: string[] = []
  let startX = 0
  points.forEach((point, i) => {
    const [x, y] = pos(point)
    if (!i || point.ts - points[i - 1].ts > 1800) {
      if (i) gaps.push('M' + pos(points[i - 1]).join(' ') + ' L' + x + ' ' + y)
      startX = x
      paths.push('M' + x + ' ' + y)
    } else paths[paths.length - 1] += ' H' + x + ' V' + y
    // Close each measured run separately. Dashed gaps carry no area fill.
    if (x > startX && (!points[i + 1] || points[i + 1].ts - point.ts > 1800))
      areas.push(paths.at(-1) + ' V35 H' + startX + ' Z')
  })
  const interval =
    first && last && delta != null
      ? hour(first.ts) + ' – ' + hour(last.ts) + (day(first.ts) !== day(last.ts) ? tr(' · über Nacht') : '')
      : tr('Noch zu wenige Messungen')
  return (
    <button
      className="limit-reading five-hour recent-change"
      onClick={open}
      title={tr('Wochenverbrauch öffnen · Gestrichelte Abschnitte markieren Messlücken über 30 Minuten')}
    >
      <span className="limit-heading">
        {tr('Letzte 5 Stunden')} <ArrowUpRight size={14} />
      </span>
      <span className="recent-total">
        {delta == null ? '–' : (delta > 0 ? '+' : '') + fmt(delta)}
        <span> {tr('Pkt. vom Wochenlimit')}</span>
      </span>
      <svg
        ref={revealChart}
        viewBox="0 0 300 40"
        preserveAspectRatio="none"
        role="img"
        aria-label={tr('Gemessener Verbrauch im Wochenfenster, Lücken ohne Messung')}
      >
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <path key={i} d={'M' + (4 + i * 58.4) + ' 1v37'} stroke="var(--line)" strokeDasharray="2 3" />
        ))}
        <path d="M4 35 H296" stroke="var(--line)" />
        <defs>
          <linearGradient id={shade} gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="4" y2="36">
            <stop stopColor="var(--signal)" stopOpacity=".23" />
            <stop offset="1" stopColor="var(--signal)" stopOpacity=".015" />
          </linearGradient>
        </defs>
        <g className="plot-lines">
          {areas.map((d, i) => (
            <path key={'area' + i} d={d} fill={'url(#' + shade + ')'} />
          ))}
          {gaps.map((d, i) => (
            <path
              key={'gap' + i}
              d={d}
              stroke="var(--series2)"
              strokeDasharray="3 4"
              strokeWidth="1.5"
              vectorEffect="non-scaling-stroke"
              fill="none"
            />
          ))}
          {paths.map((path, i) => (
            <path
              key={i}
              d={path}
              fill="none"
              stroke="var(--signal)"
              strokeWidth="2"
              vectorEffect="non-scaling-stroke"
              strokeLinecap="round"
            />
          ))}
        </g>
        {last && (
          <circle
            className="plot-end"
            cx={pos(last)[0]}
            cy={pos(last)[1]}
            r="3.3"
            stroke="var(--surface)"
            strokeWidth="1.2"
            fill="var(--signal)"
          />
        )}
      </svg>
      <span className="recent-caption">
        <small>{interval}</small>
        {average != null && (
          <small>
            Ø {fmt(average)} {tr('Pkt./h')}
          </small>
        )}
      </span>
      <small
        className="recent-hint"
        title={hourly ? tr('Aktuelles Tempo · ') + fmt(hourly) + tr(' Pkt./h') : undefined}
      >
        {hours && last?.reset && hours * 3600 < last.reset - last.ts
          ? tr('Bei diesem Tempo noch ') +
            (hours < 0.1 ? '< 0,1' : tr('ca. ') + fmt(Math.round(hours * 10) / 10)) +
            ' h'
          : tr('Kein 5h-Limit gemeldet')}
      </small>
    </button>
  )
}
