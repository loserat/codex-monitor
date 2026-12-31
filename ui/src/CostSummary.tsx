import { Choices } from './Choices'
import { ArrowUpRight } from 'lucide-react'
import { type Data, type Usage, date, fmt, money, pct, ratio, sum } from './data'
import './costs.css'

type Currency = 'eur' | 'usd'
// Personal reference amount only. Never creates a booking.
const subscription = 100

function RateTable({ data }: { data: Data }) {
  const ref = data.api_reference
  const used = new Set(data.stats.model_history.all.models.map((m) => m.name))
  const models = Object.keys(ref.prices).sort((a, b) => Number(used.has(b)) - Number(used.has(a)))
  return (
    <details className="rate-table">
      <summary>Preise und Berechnung</summary>
      <p>
        OpenAI Standard · USD je 1 Mio. Tokens · Stand {date(ref.date)}. Die Beispielrechnung wendet diese
        Preise auch auf ältere Messungen an. Der Modellname öffnet die Preisquelle.
      </p>
      <div className="rate-grid">
        <div>
          <b>Modell</b>
          <b>Eingabe</b>
          <b>Cache</b>
          <b>Ausgabe</b>
          <b>Schreiben</b>
        </div>
        {models.map((name) => {
          const p = ref.prices[name]
          return (
            <div key={name}>
              <a
                href={'https://developers.openai.com/api/docs/models/' + encodeURIComponent(name)}
                target="_blank"
                rel="noreferrer"
              >
                {name}
                <ArrowUpRight size={13} />
              </a>
              {[p.input, p.cached, p.output, p.write].map((v, i) => (
                <span key={i}>
                  {v == null
                    ? '–'
                    : v.toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 3 })}
                </span>
              ))}
            </div>
          )
        })}
      </div>
      <p>
        Cache-Treffer kosten den Cachepreis. Separat gemeldete Schreibvorgänge zählen zum kurzen Schreibtarif.
        Reasoning ist in der Ausgabe enthalten. Für Anfragen über {fmt(ref.threshold)} Eingabetokens gilt bei
        den aufgeführten Modellen außer GPT-5.1-Codex der doppelte Eingabe- und Cachepreis sowie der 1,5-fache
        Ausgabepreis. Eine Messung gilt näherungsweise als eine Anfrage.
      </p>
      <p>
        Als Beispielkurs gilt 1 EUR = {ref.usd_per_eur.toLocaleString('de-DE')} USD nach der{' '}
        <a
          href="https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html"
          target="_blank"
          rel="noreferrer"
        >
          EZB vom {date(ref.fx_date)}
        </a>
        . Eigene Preise und Kurse haben ab ihrem jeweiligen Datum Vorrang. Steuern, Zusatzdienste und
        Sondertarife sind nicht eingerechnet.
      </p>
    </details>
  )
}

export function CostSummary({
  data,
  rows,
  selected,
  choose,
  currency,
  setCurrency,
}: {
  data: Data
  rows: Usage[]
  selected: number
  choose: (i: number) => void
  currency: Currency
  setCurrency: (c: Currency) => void
}) {
  const measured = rows.filter((r) => r[currency] != null)
  const missing = [...new Set(rows.filter((r) => r[currency] == null).map((r) => r.model || 'Unbekannt'))]
  const value = sum(rows, currency)
  const coverage = ratio(sum(measured), sum(rows))
  const partial = measured.length < rows.length
  const month = selected === 5 || selected === 6
  const scale = Math.max(value ?? 0, subscription)
  const prefix = partial ? 'Teilbetrag' : selected === 5 ? 'Bisher' : 'Schätzung'
  const long = measured.filter((r) => r.price_basis === 'long').length
  const own = measured.filter((r) => r.price_basis === 'custom').length
  return (
    <section className="cost-summary">
      <div className="cost-head">
        <h2>API-Schätzung</h2>
        <div>
          <Choices
            className="comparison-currency"
            label="Vergleichswährung"
            value={currency}
            onChange={(value) => setCurrency(value as Currency)}
            options={[
              ['eur', 'EUR'],
              ['usd', 'USD'],
            ]}
          />
        </div>
      </div>
      <div className="cost-metrics">
        <div>
          <small>
            {value == null
              ? 'Keine berechenbaren Daten'
              : prefix + ' · ' + fmt(sum(measured), true) + ' Tokens'}
          </small>
          <strong className="price-estimate">
            {value == null ? '–' : '≈ ' + money(value, currency.toUpperCase())}
          </strong>
          <small>
            {fmt(measured.length)} von {fmt(rows.length)} Messungen
            {coverage != null
              ? ' · ' + (partial && coverage > 99.99 ? '> 99,99 %' : pct(coverage)) + ' der Tokens'
              : ''}
          </small>
        </div>
        {month && currency === 'eur' && value != null ? (
          <div className="cost-bars">
            <div>
              <span>API {partial ? '· Teilbetrag' : selected === 5 ? '· bisher' : ''}</span>
              <i>
                <em style={{ width: (100 * value) / scale + '%' }} />
              </i>
              <b>{money(value, 'EUR')}</b>
            </div>
            <div>
              <span>Monatsabo</span>
              <i>
                <em style={{ width: (100 * subscription) / scale + '%' }} />
              </i>
              <b>{money(subscription, 'EUR')}</b>
            </div>
            <small>
              {value > subscription || !partial
                ? money(Math.abs(value - subscription), 'EUR') +
                  (value === subscription
                    ? ' Differenz'
                    : value > subscription
                      ? ' über dem Monatsabo'
                      : ' unter dem Monatsabo')
                : 'Teilbetrag ohne vollständigen Monatsvergleich'}
            </small>
          </div>
        ) : (
          <div className="cost-reference">
            <small>Vergleichswert pro Monat</small>
            <b>Codex-Abo · {money(subscription, 'EUR')}</b>
            {(!month || currency !== 'eur') && (
              <button
                className="link"
                onClick={() => {
                  setCurrency('eur')
                  if (!month) choose(5)
                }}
              >
                Monat in Euro vergleichen <ArrowUpRight size={14} />
              </button>
            )}
          </div>
        )}
      </div>
      <div className="cost-meta">
        <span>
          Nur Modellkosten · keine Rechnung{long > 0 ? ' · ' + fmt(long) + ' lange Anfragen' : ''}
          {own > 0 ? ' · ' + fmt(own) + ' mit eigenem Preis' : ''}
        </span>
        {missing.length > 0 && <span className="unpriced">Ohne Berechnung · {missing.join(', ')}</span>}
      </div>
      <RateTable data={data} />
    </section>
  )
}
