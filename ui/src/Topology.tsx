import { useLayoutEffect, useRef, useState, type ReactNode, type PointerEvent } from 'react'
import { Activity, Bot, Cable, Cloud, Maximize, Minus, Monitor, Plus, Terminal, X } from 'lucide-react'
import type { Entry } from './Activity'
import { tr } from './i18n'
import { preciseTime } from './data'
import './topology.css'

type Description = {
  name: string
  project: string | null
  status: string
  tool: string | null
  provider: string | null
}
type Props = {
  local: boolean
  lines: { row: Entry; depth: number }[]
  describe: (row: Entry) => Description
  devices: Map<string, string>
  selected?: string
  toggle: (id: string) => void
  openLive: () => void
  children: ReactNode
}
type Vertex = {
  key: string
  kind: 'device' | 'agent' | 'mcp' | 'tool' | 'api'
  label: string
  caption: string
  row?: Entry
  status?: string
  children: Vertex[]
}
type Box = { vertex: Vertex; x: number; y: number; width: number; height: number; parent?: Box }

const icons = { device: Monitor, agent: Bot, mcp: Cable, tool: Terminal, api: Cloud }

// Use the same cycle-safe, scoped traversal and visible tools as the timeline.
// Tools are observations per session, not a claim that two agents communicate.
function forest({ lines, describe, devices, local }: Props) {
  const roots = new Map<string, Vertex>()
  const ancestors: Vertex[] = []
  for (const { row, depth } of lines) {
    const { name, project, status, tool, provider } = describe(row)
    const group = local ? row.source : row.device
    let device = roots.get(group)
    if (!device) {
      device = {
        key: group,
        kind: 'device',
        label: local ? name : (devices.get(row.device) ?? tr('Gerät')),
        caption: '',
        children: [],
      }
      roots.set(group, device)
    }
    const agent: Vertex = {
      key: row.id,
      kind: 'agent',
      row,
      label: row.sub ? tr('Subagent') : project || (local ? row.model || tr('Sitzung') : name),
      caption:
        (local
          ? [
              ((row.sub || project) && row.model) ||
                (row.started != null ? tr('Beginn') : tr('Letztes Signal')) +
                  ' ' +
                  preciseTime(row.started ?? row.ts),
            ]
          : [row.sub || project ? name : null, row.model]
        )
          .filter(Boolean)
          .join(' · ') || row.session.slice(0, 8),
      status,
      children: [],
    }
    const parent = depth === 0 ? device : ancestors[depth - 1]
    parent.children.push(agent)
    ancestors[depth] = agent
    if (provider)
      agent.children.push({
        key: row.id + '/api',
        kind: 'api',
        label: provider,
        caption: row.source === 'codex' ? tr('Modellanbieter') : tr('Zuletzt genutzte API'),
        row,
        children: [],
      })
    if (tool) {
      const mcp = tool.startsWith('mcp__')
      const [, server, ...fn] = tool.split('__')
      agent.children.push({
        key: row.id + '/tool',
        kind: mcp ? 'mcp' : 'tool',
        label: mcp ? fn.join('__') : tool,
        caption: mcp ? 'MCP · ' + server : tr('Letztes Werkzeug'),
        row,
        children: [],
      })
    }
  }
  // Keep the map stable while the most recent event changes every few seconds.
  function order(node: Vertex): boolean {
    const running = new Set(node.children.filter(order))
    node.children.sort((a, b) => {
      const tools = Number(a.kind === 'agent') - Number(b.kind === 'agent')
      const live = Number(running.has(b)) - Number(running.has(a))
      return tools || live || (a.row?.started ?? 0) - (b.row?.started ?? 0) || a.key.localeCompare(b.key)
    })
    return node.row?.status === 'running' || running.size > 0
  }
  const devicesInView = [...roots.values()].sort((a, b) => a.key.localeCompare(b.key))
  const running = new Set(devicesInView.filter(order))
  if (local) devicesInView.sort((a, b) => Number(running.has(b)) - Number(running.has(a)))
  return devicesInView
}

// Centre parents on their children. On small screens the same tree grows
// downward, with a left-hand rail so labels stay readable without zooming out.
function layout(roots: Vertex[], width: number) {
  const narrow = width < 640
  const boxes: Box[] = []
  const margin = narrow ? 14 : 24
  let cursor = margin
  function place(vertex: Vertex, depth: number, parent?: Box): Box {
    const x = narrow ? margin + depth * 17 : margin + (depth === 0 ? 0 : 188 + (depth - 1) * 238)
    const w = narrow
      ? Math.max(168, width - x - margin)
      : vertex.kind === 'device'
        ? 142
        : vertex.kind === 'agent'
          ? 192
          : 164
    const h = vertex.kind === 'agent' ? 80 : 54
    const box: Box = { vertex, x, y: cursor, width: w, height: h, parent }
    boxes.push(box)
    if (narrow) cursor += h + 12
    // Reserve a full agent slot even if its only child is a smaller label.
    if (!narrow && vertex.children.length === 1 && vertex.children[0].kind !== 'agent') cursor += 13
    const children = vertex.children.map((child) => place(child, depth + 1, box))
    if (!narrow) {
      if (children.length) {
        const center = (b: Box) => b.y + b.height / 2
        box.y = (center(children[0]) + center(children.at(-1)!) - h) / 2
        cursor = Math.max(cursor, box.y + h + 18)
      } else cursor += h + 18
    }
    return box
  }
  for (const root of roots) {
    place(root, 0)
    cursor += 10
  }
  const left = Math.min(0, ...boxes.map((b) => b.y - margin))
  for (const box of boxes) box.y -= left
  return {
    boxes,
    narrow,
    width: Math.max(...boxes.map((b) => b.x + b.width)) + margin,
    height: Math.max(...boxes.map((b) => b.y + b.height)) + margin,
  }
}
function connector(a: Box, b: Box, narrow: boolean) {
  if (narrow) {
    const x = a.x + 7,
      y = a.y + a.height,
      bottom = b.y + b.height / 2
    return b.x === a.x
      ? 'M' + x + ' ' + y + ' V' + b.y
      : 'M' + x + ' ' + y + ' V' + (bottom - 7) + ' q0 7 7 7 H' + b.x
  }
  const x = a.x + a.width,
    y = a.y + a.height / 2,
    bottom = b.y + b.height / 2
  return (
    'M' + x + ' ' + y + ' C' + (x + 26) + ' ' + y + ' ' + (b.x - 26) + ' ' + bottom + ' ' + b.x + ' ' + bottom
  )
}
export function Topology(props: Props) {
  const { selected, toggle, children } = props
  const viewport = useRef<HTMLDivElement>(null)
  const [width, resize] = useState(900)
  const [zoom, changeZoom] = useState(1)
  useLayoutEffect(() => {
    const el = viewport.current!
    const observer = new ResizeObserver(() => resize(el.clientWidth))
    observer.observe(el)
    resize(el.clientWidth)
    return () => observer.disconnect()
  }, [])
  const { boxes, narrow, width: w, height: h } = layout(forest(props), width)
  const fit = narrow ? 1 : Math.max(0.78, Math.min(1, width / w))
  const scale = fit * zoom
  const current = boxes.find((b) => b.vertex.kind === 'agent' && b.vertex.key === selected)
  const highlight = new Set<Box>()
  if (current) {
    for (let b: Box | undefined = current; b; b = b.parent) highlight.add(b)
    for (const box of boxes) if (box.parent === current) highlight.add(box)
  }
  const focus = (b: Box) => !current || highlight.has(b)
  const drag = useRef<{ x: number; y: number } | null>(null)
  function startDrag(e: PointerEvent<HTMLDivElement>) {
    if (e.pointerType !== 'mouse' || e.button !== 0 || (e.target as Element).closest('button')) return
    const el = e.currentTarget
    drag.current = { x: el.scrollLeft + e.clientX, y: el.scrollTop + e.clientY }
    el.setPointerCapture(e.pointerId)
  }
  function pan(e: PointerEvent<HTMLDivElement>) {
    if (!drag.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return
    e.currentTarget.scrollTo(drag.current.x - e.clientX, drag.current.y - e.clientY)
  }
  // Keep the selection on screen as its details panel opens or the graph grows.
  const x = current?.x,
    y = current?.y
  useLayoutEffect(() => {
    const el = viewport.current
    if (!el || x == null || y == null) return
    if (x * scale < el.scrollLeft || (x + 192) * scale > el.scrollLeft + el.clientWidth)
      el.scrollLeft = narrow && zoom <= 1 && w <= width ? 0 : (x + 96) * scale - el.clientWidth / 2
    if (y * scale < el.scrollTop || (y + 80) * scale > el.scrollTop + el.clientHeight)
      el.scrollTop = (y + 40) * scale - el.clientHeight / 2
  }, [selected, x, y, scale, narrow, zoom, w, width])
  function reset() {
    changeZoom(1)
    viewport.current?.scrollTo(0, 0)
  }
  return (
    <div className="topology">
      <div className="topology-controls">
        <small>{tr('Letzte 30 Minuten')}</small>
        <div>
          <button
            aria-label={tr('Verkleinern')}
            disabled={zoom <= 0.6}
            onClick={() => changeZoom((z) => Math.round((z - 0.2) * 10) / 10)}
          >
            <Minus size={15} />
          </button>
          <button title={tr('Ansicht zurücksetzen')} aria-label={tr('Ansicht zurücksetzen')} onClick={reset}>
            <Maximize size={13} />
            {Math.round(scale * 100)}%
          </button>
          <button
            aria-label={tr('Vergrößern')}
            disabled={zoom >= 1.6}
            onClick={() => changeZoom((z) => Math.round((z + 0.2) * 10) / 10)}
          >
            <Plus size={15} />
          </button>
        </div>
      </div>
      <div
        className="topology-window"
        ref={viewport}
        onPointerDown={startDrag}
        onPointerMove={pan}
        onLostPointerCapture={() => {
          drag.current = null
        }}
        role="region"
        tabIndex={0}
        aria-label={tr('Agenten und Verbindungen')}
      >
        <div
          style={{ width: Math.ceil(w * scale), height: Math.ceil(h * scale) }}
          className="topology-scroll"
        >
          <div style={{ width: w, height: h, transform: 'scale(' + scale + ')' }} className="topology-canvas">
            <svg width={w} height={h} fill="none" aria-hidden="true">
              {boxes.map(
                (b) =>
                  b.parent && (
                    <path
                      key={b.vertex.key}
                      data-focus={focus(b)}
                      data-kind={b.vertex.kind}
                      data-running={b.vertex.row?.status === 'running'}
                      d={connector(b.parent, b, narrow)}
                    />
                  ),
              )}
            </svg>
            {boxes.map((box) => {
              const { vertex: v, x, y, width, height } = box
              const Icon = props.local && v.kind === 'device' ? Bot : icons[v.kind]
              const style = { left: x, top: y, width, height }
              if (!v.row)
                return (
                  <div className="topology-node topo-host" data-focus={focus(box)} key={v.key} style={style}>
                    <Icon size={17} />
                    <span>
                      <b title={v.label}>{v.label}</b>
                      <small>{props.local ? tr('Nur lokal') : tr('Gerät')}</small>
                    </span>
                  </div>
                )
              const row = v.row
              const orphan = v.kind === 'agent' && row.parent && box.parent?.vertex.kind === 'device'
              return (
                <button
                  key={v.key}
                  className="topology-node"
                  data-kind={v.kind}
                  data-state={row.status}
                  data-focus={focus(box)}
                  aria-pressed={selected === row.id}
                  title={[v.label, v.caption, orphan && tr('Übergeordnete Sitzung nicht im Ausschnitt')]
                    .filter(Boolean)
                    .join(' · ')}
                  aria-label={[
                    v.label,
                    v.caption,
                    v.status,
                    orphan && tr('Übergeordnete Sitzung nicht im Ausschnitt'),
                    row.session.slice(0, 6),
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                  style={style}
                  onClick={() => toggle(row.id)}
                >
                  <Icon size={16} />
                  <span>
                    <b>{v.label}</b>
                    <small>{v.caption}</small>
                    {v.status && (
                      <span className="topo-meta">
                        <i />
                        {v.status}
                        <code>{row.session.slice(0, 6)}</code>
                      </span>
                    )}
                  </span>
                </button>
              )
            })}
          </div>
        </div>
      </div>
      {current ? (
        <div className="topo-inspector">
          <div>
            <b>{current.vertex.label}</b>
            {!props.local && <small>{props.devices.get(current.vertex.row!.device)}</small>}
            <button className="open-live" onClick={props.openLive}>
              <Activity size={15} />
              {tr('In Live öffnen')}
            </button>
            <button aria-label={tr('Auswahl aufheben')} onClick={() => toggle(current.vertex.key)}>
              <X size={15} />
            </button>
          </div>
          {children}
        </div>
      ) : (
        <small className="agent-caption">
          {tr('Agent auswählen, um Verbindungen und Messwerte zu sehen.')}
        </small>
      )}
    </div>
  )
}
