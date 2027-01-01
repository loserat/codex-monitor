import { tr } from './i18n'
import { Bot, Settings, Check, Laptop, Monitor, MonitorSmartphone, Plus } from 'lucide-react'
import { type AgentSource, type Data, fmt, moment, now } from './data'

export type Device = Data['devices'][number]
export function scopedUsage(data: Data, device?: Device): Data {
  if (!device) return data
  const onDevice = (e: { device_id: string }) => e.device_id === device.id
  return {
    ...data,
    events: data.events.filter(onDevice),
    agents: data.agents?.filter(onDevice),
    unmeasured: data.unmeasured.filter(onDevice),
    projects: data.projects.filter(onDevice),
    stats: { ...data.stats, ...device.stats },
  }
}

export function DeviceIcon({ device }: { device: Device }) {
  const Icon = /book|laptop/i.test(device.name) ? Laptop : Monitor
  return <Icon size={20} />
}

export function SourceChooser({
  data,
  selected,
  select,
  manage,
}: {
  data: Data
  selected?: Device
  select: (id: string) => void
  manage: () => void
}) {
  return (
    <div className="source-options">
      <button aria-pressed={!selected} onClick={() => select('')}>
        <MonitorSmartphone size={20} />
        <span>
          <b>{tr('Alle Geräte')}</b>
          <small>
            {data.devices.length} {data.devices.length === 1 ? tr('Quelle') : tr('Quellen')} {tr('· heute')}{' '}
            {fmt(data.stats.today, true)} Tokens
          </small>
        </span>
        {!selected && <Check size={17} />}
      </button>
      {data.devices.map((d) => (
        <button key={d.id} aria-pressed={selected?.id === d.id} onClick={() => select(d.id)}>
          <DeviceIcon device={d} />
          <span>
            <b>{d.name}</b>
            <small>
              {d.stats.projects} {d.stats.projects === 1 ? tr('Projekt') : tr('Projekte')} {tr('· heute')}{' '}
              {fmt(d.stats.today, true)} Tokens
            </small>
            <small>
              {d.revoked
                ? tr('Gesperrt · Archiv')
                : d.last
                  ? (now() - d.last > 300 ? tr('Letzter Kontakt ') : tr('Sync ')) + moment(d.last)
                  : tr('Warte auf ersten Import')}
            </small>
          </span>
          {selected?.id === d.id && <Check size={17} />}
        </button>
      ))}
      <p>
        {tr(
          'Der Filter gilt für Projekte, Chats, Tokens und API-Vergleichskosten. Limits und Tagesplanung gelten für das gesamte Konto.',
        )}
      </p>
      <button className="link" onClick={manage}>
        <Plus size={16} /> {tr('Gerät verbinden oder verwalten')}
      </button>
    </div>
  )
}

export const agentNames: Record<AgentSource, string> = {
  codex: 'Codex',
  hermes: 'Hermes',
  claude: 'Claude Code',
}

export function AgentChooser({
  local,
  selected,
  select,
  manage,
}: {
  local: NonNullable<Data['local']>
  selected: AgentSource | ''
  select: (id: AgentSource | '') => void
  manage: () => void
}) {
  const enabled = (Object.keys(agentNames) as AgentSource[]).filter((id) => local.enabled[id])
  return (
    <div className="source-options">
      {[...([''] as const), ...enabled].map((id) => (
        <button key={id} data-agent={id} aria-pressed={selected === id} onClick={() => select(id)}>
          <Bot size={19} />
          <span>
            <b>{id ? agentNames[id] : tr('Alle Agenten')}</b>
            {id && (
              <small>
                {local.observed == null
                  ? tr('Noch nicht geprüft')
                  : local.available[id]
                    ? tr('Erkannt')
                    : tr('Nicht erkannt')}{' '}
                · {id === 'claude' ? tr('Live und Topologien') : tr('Live, Topologien und MCP')}
              </small>
            )}
          </span>
          {selected === id && <Check size={17} />}
        </button>
      ))}
      <p>
        {enabled.length
          ? tr('Der Filter gilt für Live, Topologien und MCP. Verbrauch und Limits beziehen sich auf Codex.')
          : tr('Keine Agenten aktiviert')}
      </p>
      <button className="link" onClick={manage}>
        <Settings size={16} /> {tr('Agenten verwalten')}
      </button>
    </div>
  )
}
