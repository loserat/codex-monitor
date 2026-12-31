"""Reprice recorded usage at one reproducible OpenAI Standard price snapshot.

See https://developers.openai.com/api/docs/models/{model} and
https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html
These fallback rates do not claim to be historical invoices.
"""
from decimal import Decimal

# USD per million tokens, short context. Write is the 30-minute price where available.
def standard(input_price, cached, output, write=None, *, long=True):
    return dict(currency="USD", input=input_price, cached=cached, output=output,
                write=write, long=long)


PRICES = {
    "gpt-6.3-astra": standard(8, .40, 40, 10),
    "gpt-6.2-astra": standard(8, .40, 40, 10),
    "gpt-6.2-sol": standard(2, .10, 10, 2.50),
    "gpt-6.1-sol": standard(2, .10, 10, 2.50),
    "gpt-6.1-terra": standard(1, .05, 5, 1.25),
    "gpt-6-astra": standard(10, 1, 50, 12.50),
    "gpt-6-luna": standard(.10, .01, .50, .125),
    "gpt-5.6-sol": standard(5, .50, 30, 6.25),
    "gpt-5.6-terra": standard(2, .20, 12),
    "gpt-5.6-luna": standard(.20, .02, 1.20),
    "gpt-5.5": standard(5, .50, 30),
    "gpt-5.1-codex": standard(1.25, .125, 10, long=False),
}
REFERENCE = dict(date="2026-12-31", prices=PRICES, threshold=272_000,
                 fx_date="2026-12-30", usd_per_eur=1.0597)
EUR_PER_USD = Decimal(1) / Decimal(str(REFERENCE["usd_per_eur"]))
