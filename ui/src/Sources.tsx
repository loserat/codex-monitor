import { Check, Laptop, Monitor, MonitorSmartphone, Plus } from 'lucide-react'
import { type Data, fmt, moment, now } from './data'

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
          <b>Alle Geräte</b>
          <small>
            {data.devices.length} {data.devices.length === 1 ? 'Quelle' : 'Quellen'} · heute{' '}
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
              {d.stats.projects} {d.stats.projects === 1 ? 'Projekt' : 'Projekte'} · heute{' '}
              {fmt(d.stats.today, true)} Tokens
            </small>
            <small>
              {d.revoked
                ? 'Gesperrt · Archiv'
                : d.last
                  ? (now() - d.last > 300 ? 'Letzter Kontakt ' : 'Sync ') + moment(d.last)
                  : 'Warte auf ersten Import'}
            </small>
          </span>
          {selected?.id === d.id && <Check size={17} />}
        </button>
      ))}
      <p>
        Der Filter gilt für Projekte, Chats, Tokens und API-Vergleichskosten. Limits und Tagesplanung gelten
        für das gesamte Konto.
      </p>
      <button className="link" onClick={manage}>
        <Plus size={16} /> Gerät verbinden oder verwalten
      </button>
    </div>
  )
}
