"""Codex Monitor: deterministic analysis of already deduplicated event deltas."""
from __future__ import annotations

import hashlib
import logging
import re
import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

from api_prices import EUR_PER_USD, PRICES, REFERENCE

BERLIN = ZoneInfo("Europe/Berlin")
DAY = 86400
LOG = logging.getLogger(__name__)


def local_day(ts):
    return datetime.fromtimestamp(ts, BERLIN).date()


def _effective(history, day):
    return next((row for row in history if row["date"] <= day), None)


def price_events(events, settings):
    """Apply rates at the event's Berlin civil date without premature rounding."""
    prices = defaultdict(list)
    for row in settings.get("prices", []):
        prices[row["model"]].append(row)
    rates = list(settings.get("rates", []))
    for history in [*prices.values(), rates]:
        history.sort(key=lambda r: r["date"], reverse=True)
    for event in events:
        event["eur"] = event["usd"] = None
        day = local_day(event["ts"]).isoformat()
        model = event.get("model")
        custom = _effective(prices.get(model, []), day)
        price = custom or PRICES.get(model)
        event["price_basis"] = None
        if not price:
            continue
        incoming, cached, outgoing = (event.get(k) for k in ("input", "cached", "output"))
        if incoming is None or outgoing is None or cached is None:
            continue
        written = event.get("write") or 0
        if min(incoming - cached - written, written, cached, outgoing) < 0:
            continue
        counts = {"input": incoming - cached - written, "cached": cached,
                  "output": outgoing, "write": written}
        if any(n and price.get(k) is None for k, n in counts.items()):
            continue
        # Approximate one request by one recorded delta, including cached input.
        long = not custom and price["long"] and incoming > REFERENCE["threshold"]
        event["price_basis"] = "custom" if custom else "long" if long else "standard"
        def component(key, n):
            factor = (Decimal("1.5") if key == "output" else 2) if long else 1
            return Decimal(str(price[key])) * n * factor
        cost = sum(component(k, n) for k, n in counts.items() if n) / Decimal(1_000_000)
        currency = price["currency"].lower()
        event[currency] = float(cost)
        rate = _effective(rates, day)
        fx = Decimal(str(rate["eur_per_usd"])) if rate else (
            EUR_PER_USD if model in PRICES else None)
        if fx and fx > 0:
            if currency == "usd":
                event["eur"] = float(cost * fx)
            else:
                event["usd"] = float(cost / fx)


def _windows(limits, now):
    # Measurements are account-wide. Multiple machines can report the same reading.
    records = defaultdict(dict)
    for item in limits:
        if item["ts"] <= now and item.get("used") is not None:
            records[item["key"]][item["ts"]] = item
    for key, rows in records.items():
        yield key, [rows[t] for t in sorted(rows)]


def _reset(before, after):
    """Only call a reset observed if the readings support a drop and a new window."""
    old, new = before.get("reset"), after.get("reset")
    if not old or not new or new <= old + 60 or after["used"] >= before["used"]:
        return None
    if before.get("plan") != after.get("plan") or before.get("minutes") != after.get("minutes"):
        return None
    early = after["ts"] < old - 60
    if early and after["used"] > 5:
        return None
    return {"ts": after["ts"], "key": after["key"], "early": early}


def _forecast(rows, now):
    last = rows[-1]
    reset, minutes = last.get("reset"), last.get("minutes")
    if not minutes or not reset or reset <= now or last["used"] >= 100:
        return None
    duration = minutes * 60
    if reset - now > duration + 60 or now - last["ts"] > min(3600, duration / 10):
        return None
    series = []
    for row in reversed(rows):
        if (abs((row.get("reset") or 0) - reset) > 60 or row.get("plan") != last.get("plan")
                or row["ts"] < reset - duration - 60
                or series and row["used"] > series[-1]["used"]):
            break
        series.append(row)
    span = last["ts"] - series[-1]["ts"]
    if (len(series) < 6 or len({r["used"] for r in series}) < 4
            or span < max(3600, duration / 5)):
        return None
    # A time-weighted average avoids overweighting bursts of frequent measurements.
    hourly = (last["used"] - series[-1]["used"]) * 3600 / span
    remaining = 100 - last["used"]
    seconds = reset - last["ts"]
    ratio = hourly * seconds / 3600 / remaining
    return {"hour": hourly, "day": hourly * 24,
            "budget": remaining / max(1, seconds / DAY),
            "exhaust": int(last["ts"] + 3600 * remaining / hourly) if ratio >= 1 else None,
            "risk": "Hoch" if ratio >= 1 else "Erhöht" if ratio >= .8 else "Gering"}


def _identifier(*parts):
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:24]


def model_history(events, now):
    """Use only measured, visible event deltas, before applying the date picker."""
    measured = [(e, local_day(e['ts']).isoformat()) for e in events
                if (e.get('total') or 0) > 0 and e['ts'] <= now]

    def summarize(records):
        if not records:
            return None
        monthly = defaultdict(int)
        days, sessions, projects = set(), set(), set()
        parts = dict.fromkeys(('input', 'output', 'cached', 'reasoning'), 0)
        first = last = records[0][0]['ts']
        for event, day in records:
            monthly[day[:7]] += event['total']
            days.add(day)
            if event.get('chat'):
                sessions.add(event['chat'])
            if event.get('project'):
                projects.add(event['project'])
            first, last = min(first, event['ts']), max(last, event['ts'])
            for field in parts:
                # A partially reported breakdown must not look complete.
                if parts[field] is not None:
                    parts[field] = parts[field] + event[field] if event.get(field) is not None else None
        return dict(total=sum(monthly.values()), first=first, last=last, months=dict(monthly),
                    days=len(days), sessions=len(sessions), projects=len(projects), **parts)

    def report(records):
        groups = defaultdict(list)
        for event, day in records:
            name = (event.get('model') or '').strip()
            groups[name or 'Unbekannt'].append((event, day))
        models = [dict(name=name, **summarize(group)) for name, group in groups.items()]
        models.sort(key=lambda m: (-m['total'], m['name']))
        return dict(summary=summarize(records), models=models, count=len(groups) - int('Unbekannt' in groups))

    return dict(all=report(measured), chats=report([r for r in measured if r[0].get('kind') == 'chat']))


def usage_totals(events, now):
    daily = defaultdict(int)
    costs = defaultdict(float)
    partial = set()
    today = local_day(now)
    for event in events:
        if event.get("total") is not None and event["ts"] <= now:
            day = local_day(event["ts"])
            daily[day] += event["total"]
            if event.get("eur") is not None:
                costs[day] += event["eur"]
            else:
                partial.add(day)

    def subtotal(start):
        values = [value for date, value in daily.items() if date >= start]
        return sum(values) if values else None

    stats = {"today": daily.get(today), "yesterday": daily.get(today - timedelta(days=1)),
             "week": subtotal(today - timedelta(days=today.weekday())),
             "month": subtotal(today.replace(day=1)),
             "first": min((e["ts"] for e in events), default=None)}
    def estimate(start, end=today):
        values = [cost for date, cost in costs.items() if start <= date <= end]
        return dict(eur=sum(values) if values else None,
                    partial=any(start <= date <= end for date in partial))

    yesterday = today - timedelta(days=1)
    stats["api_cost"] = dict(today=estimate(today), yesterday=estimate(yesterday, yesterday),
                             week=estimate(today - timedelta(days=today.weekday())),
                             month=estimate(today.replace(day=1)))
    return stats, daily


def analyze(events, limits, settings, devices, news, now):
    price_events(events, settings)
    stats, daily = usage_totals(events, now)
    today = local_day(now)
    stats.update(forecasts={}, resets=[])
    disabled = set(settings.get("disabled", []))
    alerts = []

    def notify(kind, key, ts, text):
        if kind not in disabled:
            alerts.append({"id": _identifier(kind, key), "type": kind, "ts": ts, "text": text})

    for key, rows in _windows(limits, now):
        name = {"codex/300": "5-Stunden-Limit", "codex/10080": "Wochenlimit"}.get(key, key)
        for before, after in zip(rows, rows[1:]):
            reset = _reset(before, after)
            if reset:
                stats["resets"].append(reset)
                if reset["ts"] > now - 7 * DAY:
                    early = reset["early"]
                    message = "Möglicher vorzeitiger Reset" if early else "Neues Limitfenster beobachtet"
                    notify("early" if early else "reset", (key, reset["ts"]),
                           reset["ts"], f"{message} · {name}")
        last = rows[-1]
        forecast = _forecast(rows, now)
        if forecast:
            stats["forecasts"][key] = forecast
        due = last.get("reset")
        if due is None or due <= now:
            continue
        current = [r for r in rows if abs((r.get("reset") or 0) - due) <= 60]
        window_id = (key, current[0]["reset"])
        if due - now <= 1800:
            notify("soon", window_id, max(current[0]["ts"], due - 1800), f"Reset in höchstens 30 Minuten · {name}")
        for level in [50, 75, 90, 95, 100]:
            if last["used"] >= level:
                ts = next(r["ts"] for r in current if r["used"] >= level)
                notify(str(level), window_id, ts, f"{level} % verbraucht · {name}")

    recent = [n for d, n in daily.items() if today - timedelta(days=28) <= d < today]
    if len(recent) >= 7 and daily.get(today, 0) > 2 * statistics.median(recent):
        notify("high", today.isoformat(), now, "Heute mehr als doppelt so viele Tokens wie am typischen aktiven Tag.")
    read = set(settings.get("read", []))
    for item in news:
        if item["relevant"] and item["id"] not in read and now - 7 * DAY < item["ts"] <= now:
            if "news" not in disabled:
                alerts.append(dict(id=item["id"], type="news", ts=item["ts"], text=item["title"]))
    for device in devices:
        if device.get("revoked"):
            continue
        last = device.get("last")
        if last and now - last > 3600:
            notify("sync", (device["id"], last), last + 3600,
                   f'{device["name"]} hat seit über einer Stunde nicht synchronisiert.')
        quality = device.get("quality") or {}
        problems = {"Quelle fehlt": "Sitzungsordner fehlt", "Lesefehler": "Lesefehler",
                    "Live-Fehler": "Live-Abruf fehlgeschlagen", "zstd fehlt": "zstd fehlt",
                    "Fehler": "ungültige Datensätze"}
        issues = [label for k, label in problems.items() if quality.get(k)]
        if issues:
            notify("source", (device["id"], issues), last or now,
                   f'{device["name"]} · ' + ", ".join(issues))
    stats["resets"].sort(key=lambda row: -row["ts"])
    return {"stats": stats, "alerts": sorted(alerts, key=lambda a: -a["ts"])}


# Feed URLs are constants. No dashboard fields, credentials or user queries leave the host.
CHANGELOG = "OpenAI Changelog"
GITHUB = "GitHub · openai/codex"
STATUS = "OpenAI Status"
HELP = "OpenAI Help Center"
BLOG = "OpenAI News"
FEEDS = {
    CHANGELOG: "https://learn.chatgpt.com/docs/changelog/rss.xml",
    GITHUB: "https://github.com/openai/codex/releases.atom",
    STATUS: "https://status.openai.com/history.rss",
    HELP: "https://help.openai.com/en/articles/9624314-model-release-notes",
    BLOG: "https://openai.com/news/rss.xml",
}
HOSTS = {urlsplit(url).netloc for url in FEEDS.values()} | {"developers.openai.com"}
TOPICS = [
    ("Reset-Hinweis", r"\b(?:reset[s]?|refresh(?:ing)?)\b.{0,50}(?:quota|usage|limit|credit)|(?:quota|usage|limit|credit).{0,50}\bresets?\b"),
    ("Kontingent", r"\b(?:rate limits?|usage limits?|quotas?|credits?|double usage|more usage|additional usage)\b"),
    ("Preise", r"\b(?:pricing|prices?|cheaper|discounts?)\b"),
    ("Abonnement", r"\b(?:subscriptions?|chatgpt (?:plans?|plus|pro|go|business|enterprise))\b"),
    ("Wartung", r"\b(?:maintenance|scheduled downtime)\b"),
    ("Modell", r"\b(?:gpt-\d|models?|reasoning effort)"),
]


class _Description(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def _clean(value):
    parser = _Description()
    parser.feed(value)
    parser.close()
    return " ".join(" ".join(parser.parts).split())


def _normalized(text):
    return re.sub(r"[‐‑–—]", "-", text.casefold())


_RELEASE = re.compile(r"^(?:codex cli(?: release)?[: ]+|v?)(\d+\.\d+\.\d+)(?:\b|$)")
_PREVIEW = re.compile(r"\b(?:alpha|beta|rc)[.\d-]")
_PRODUCT = re.compile(r"\b(?:codex\b|gpt-\d|chatgpt\b|openai api\b)")
_CHANGE = re.compile(r"\b(?:introducing|announc\w*|launch\w*|rollout|rolling out|available|"
                     r"retir\w*|deprecat\w*|releas\w*|new|updat\w*|changes?|improv\w*)\b")


def classify_news(item):
    """Classify cached and new stories with the same rules without changing their IDs."""
    source = item["source"]
    title = _normalized(item["title"])
    text = title + " " + _normalized(item["summary"])
    codex = bool(re.search(r"\bcodex\b", text))
    topic = next((name for name, pattern in TOPICS if re.search(pattern, text)), None)
    category = topic or "Funktionen"
    relevant = False
    version = _RELEASE.match(title) if source in (GITHUB, CHANGELOG) else None
    if source == STATUS:
        resolved = bool(re.search(r"\bstatus:\s*(resolved|completed)\b", text))
        category = "Behoben" if resolved else "Wartung" if topic == "Wartung" else "Störung"
        relevant = codex and not resolved
    elif source == GITHUB or version:
        preview = bool(_PREVIEW.search(title))
        category = "Vorabversion" if preview else "Version"
        relevant = not preview
    else:
        pricing = topic in {"Reset-Hinweis", "Kontingent", "Preise", "Abonnement"}
        product = bool(_PRODUCT.search(text))
        change = bool(_CHANGE.search(title))
        if source == BLOG:
            # Marketing stories often name Codex or a model in passing.
            launch = re.match(r"(?:introducing|announcing|new) (?:gpt-\d|codex\b)", title)
            relevant = bool(launch or (codex and change) or (pricing and _PRODUCT.search(title)))
            if not relevant:
                category = "Hintergrund"
        elif source == HELP:
            relevant = codex or (product and (pricing or change or bool(re.match(r"gpt-\d", title))))
        elif source == CHANGELOG:
            relevant = codex or (pricing and product) or (change and "gpt-" in title)
    return dict(item, category=category, relevant=relevant,
                version=version.group(1) if version and relevant else None)


def news_read_ids(items, read):
    """Fold legacy notification IDs into article IDs, retaining other read states."""
    aliases = {_identifier("news", n["id"]): n["id"] for n in items}
    return list(dict.fromkeys(aliases.get(key, key) for key in read))


def news_view(items, now):
    """Retain the archive, preferring changelog text over matching GitHub releases in focus."""
    rows = [classify_news(n) for n in items if n["ts"] <= now]
    documented = {n["version"] for n in rows if n["source"] == CHANGELOG and n["version"]}
    for row in rows:
        if row["source"] == GITHUB and row["version"] in documented:
            row["relevant"] = False
    return rows


def _item(source, title, dt, url, body):
    target = urlsplit(url)
    if target.scheme != "https" or target.netloc not in HOSTS or not title:
        return None
    content = _normalized(f"{title} {body}")
    if source == BLOG and "codex" not in content and not any(re.search(p, content) for _, p in TOPICS):
        return None
    ts = int(dt.timestamp())
    identity = (url, ts, title) if source == HELP else (url,)
    return classify_news(dict(id=_identifier(*identity), title=title[:180], ts=ts, url=url,
                              source=source, summary=body[:240].rstrip() + ("…" if len(body) > 240 else "")))


def _help_entries(raw):
    # The Help Center groups model announcements by English civil date.
    day = None
    title = None
    for tag, text in re.findall(r"<(h1|h2|p)\b[^>]*>(.*?)</\1>", raw.decode(), re.S | re.I):
        if tag == "h1":
            title = day = None
            try:
                day = datetime.strptime(_clean(text), "%B %d, %Y").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        elif tag == "h2":
            title = _clean(text)
        elif day and title:
            yield _item(HELP, title, day, FEEDS[HELP], _clean(text))
            title = None


def _xml_entries(source, raw):
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("Unerwartete XML-Deklaration")
    root = ET.fromstring(raw)
    atom = source == GITHUB
    for entry in root.iterfind("{*}entry" if atom else "channel/item"):
        try:
            if atom:
                title = entry.findtext("{*}title")
                url = entry.find("{*}link").attrib["href"]
                dt = datetime.fromisoformat(entry.findtext("{*}updated"))
                body = entry.findtext("{*}content") or ""
            else:
                title = entry.findtext("title")
                url = entry.findtext("link")
                dt = parsedate_to_datetime(entry.findtext("pubDate"))
                body = entry.findtext("{*}encoded") or entry.findtext("description") or ""
            if dt.tzinfo is not None and title and url:
                yield _item(source, title.strip(), dt, url.strip(), _clean(body[:12000]))
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            continue


def parse_news(source, raw):
    entries = _help_entries(raw) if source == HELP else _xml_entries(source, raw)
    items = []
    for item in entries:
        if item:
            items.append(item)
        if len(items) >= 20:
            break
    if not items:
        raise ValueError("Keine verwertbaren Meldungen")
    return items


class _FixedHosts(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc not in HOSTS:
            raise ValueError("Unzulässige Weiterleitung")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch(source):
    request = Request(FEEDS[source], headers={"User-Agent": "Codex-Monitor/0.1.0"})
    with build_opener(_FixedHosts).open(request, timeout=10) as response:
        max_size = 8 * 1024 * 1024
        raw = response.read(max_size + 1)
        if len(raw) > max_size:
            raise ValueError("News-Quelle zu groß")
    return parse_news(source, raw)


class NewsBatch(list):
    def __init__(self):
        super().__init__()
        self.failed = []


def fetch_news():
    """Fetch public sources in isolation. Keep partial results visible on outages."""
    result = NewsBatch()
    by_id = {}
    with ThreadPoolExecutor(max_workers=len(FEEDS)) as pool:
        futures = {source: pool.submit(_fetch, source) for source in FEEDS}
        for source, future in futures.items():
            try:
                by_id.update({item["id"]: item for item in future.result()})
            except Exception as exc:
                LOG.warning("News %s: %s", source, type(exc).__name__)
                result.failed.append(source)
    if not by_id:
        raise RuntimeError("Alle News-Quellen unerreichbar")
    result.extend(sorted(by_id.values(), key=lambda item: -item["ts"]))
    return result
