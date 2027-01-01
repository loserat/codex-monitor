import { useState } from 'react'
import { Card } from './charts'
import { moment, type AgentSource, type Data } from './data'
import { tr } from './i18n'
import type { Run } from './admin'
import './integrations.css'

type Local = NonNullable<Data['local']>
type Target = { source: AgentSource } | { provider: string } | { codex_provider: string }

const sources: { id: AgentSource; name: string; scope: string }[] = [
  { id: 'codex', name: 'Codex', scope: tr('Live, Topologien und MCP') },
  { id: 'hermes', name: 'Hermes', scope: tr('Live, Topologien, Profile und MCP') },
  { id: 'claude', name: 'Claude Code', scope: tr('Live und Topologien') },
]

const providerNames = new Map([
  ['openai', 'OpenAI'],
  ['custom', tr('Eigene Anbieter')],
  ['azure', 'Azure'],
  ['ollama', 'Ollama'],
  ['anthropic', 'Anthropic'],
  ['openrouter', 'OpenRouter'],
  ['nvidia', 'NVIDIA'],
  ['xai', 'xAI'],
  ['x-ai', 'xAI · x-ai'],
  ['grok', 'xAI · Grok'],
  ['unknown', tr('Unbekannt')],
])

export function providerLabel(provider: string) {
  return providerNames.get(provider) ?? provider
}

export function Integrations({ local, run }: { local: Local; run: Run }) {
  const [pending, setPending] = useState<Target | null>(null)
  const [failed, setFailed] = useState(false)

  async function save(target: Target, enabled: boolean) {
    if (pending) return
    setPending(target)
    setFailed(false)
    try {
      const result = await run('integrations', { ...target, enabled })
      setFailed(!result?.ok)
    } catch {
      setFailed(true)
    } finally {
      setPending(null)
    }
  }

  function control(target: Target, label: string, enabled: boolean) {
    const source = 'source' in target ? target.source : undefined
    const provider = 'provider' in target ? target.provider : undefined
    const codexProvider = 'codex_provider' in target ? target.codex_provider : undefined
    const saving =
      pending &&
      ('source' in pending
        ? pending.source === source
        : 'provider' in pending
          ? pending.provider === provider
          : pending.codex_provider === codexProvider)
    return (
      <button
        type="button"
        role="switch"
        className="link integration-switch"
        data-source={source}
        data-provider={provider}
        data-codex-provider={codexProvider}
        aria-label={label}
        aria-checked={enabled}
        aria-busy={saving || undefined}
        disabled={pending !== null}
        onClick={() => save(target, !enabled)}
      >
        <span aria-hidden="true" />
      </button>
    )
  }

  return (
    <div className="integrations">
      <Card
        name={tr('Agenten')}
        action={
          <small>
            {local.observed == null
              ? tr('Noch nicht geprüft')
              : tr('Letzte Prüfung') + ' · ' + moment(local.observed)}
          </small>
        }
      >
        {sources.map(({ id, name, scope }) => {
          const status = local.observed == null ? 'unknown' : local.available[id] ? 'detected' : 'missing'
          return (
            <div className="integration-source" key={id}>
              <div>
                <b>{name}</b>
                <small>{scope}</small>
              </div>
              <small data-detection={id} data-state={status}>
                {status === 'unknown'
                  ? tr('Noch nicht geprüft')
                  : status === 'detected'
                    ? tr('Erkannt')
                    : tr('Nicht erkannt')}
              </small>
              {control({ source: id }, name, local.enabled[id])}
            </div>
          )
        })}
        <p>{tr('Du kannst Quellen vorab einschalten. Codex-Verbrauch und Limits bleiben immer sichtbar.')}</p>
      </Card>
      {!!local.codex_providers?.length && (
        <Card name={tr('Modellanbieter in Codex')}>
          <p>
            {tr(
              'Die Auswahl filtert Live, Topologien und MCP. Der Sitzungsanbieter sagt nichts über die Abrechnung aus.',
            )}
          </p>
          <div className="integration-providers">
            {local.codex_providers.map((id) => (
              <div className="integration-provider" key={id}>
                <b>{providerLabel(id)}</b>
                {control(
                  { codex_provider: id },
                  'Codex · ' + providerLabel(id),
                  !local.codex_excluded.includes(id),
                )}
              </div>
            ))}
          </div>
        </Card>
      )}
      <Card name={tr('API-Anbieter in Hermes')}>
        {local.providers.length ? (
          <>
            <p>
              {tr(
                'Wähle die sichtbaren Messungen und Sitzungen. Für Werkzeugaufrufe zählt die zuletzt gemeldete API der Sitzung.',
              )}
            </p>
            <div className="integration-providers">
              {local.providers.map((provider) => {
                const label = providerLabel(provider)
                return (
                  <div className="integration-provider" key={provider}>
                    <b>{label}</b>
                    {control({ provider }, label, !local.excluded.includes(provider))}
                  </div>
                )
              })}
            </div>
            <small>
              {tr('Diese Auswahl filtert nur die Anzeige. API-Schlüssel sind nicht erforderlich.')}
            </small>
          </>
        ) : (
          <p>{tr('Noch keine API-Anbieter in den Hermes-Messungen gefunden.')}</p>
        )}
      </Card>
      <span className="sr-only" role="status">
        {pending && tr('Änderung wird gespeichert …')}
      </span>
      {failed && <p role="alert">{tr('Speichern fehlgeschlagen. Bitte erneut versuchen.')}</p>}
    </div>
  )
}
