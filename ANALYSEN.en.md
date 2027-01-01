[Deutsch](ANALYSEN.md) · English

# Calculations and data quality · 0.1.0

## What the numbers mean

Token statistics add up the usage increments the collector calculates for visible projects. Quota readings come separately from the account. Hiding a project leaves the reported limit in effect across the entire account and all devices.

Today, yesterday, the week starting on Monday, and the calendar month all follow Berlin time. A day can last 23 or 25 hours when the clocks change. Values remain unknown when there are no readings. If there are gaps, totals cover only the recorded activity. A newly connected collector can supply earlier events.

## Model usage over all time

The **Models** page adds up measured token increases across all visible, synchronized projects up to the present. The overview’s date range does not restrict this analysis. The source filter and project mappings still apply. The history starts with the first available positive measurement. Gray dots in the chart mark months with no measurements.

The **All activities** view includes automated reviews, subagents, and system sessions. The **Chats only** view includes only measurements classified as user chats. The ranking uses the reported model IDs. Measurements without a model ID appear under **Unknown** and count toward token shares. The model count includes only known IDs.

Each Berlin calendar day, session, and project counts once per model. A session that switches models can appear in multiple rows but counts once in the overall view. Input includes cached tokens, and output includes reasoning tokens. If any measurement lacks a component, its aggregate displays a dash. The percentages describe shares of token usage. They cannot tell you how much quota remains.

## API cost comparison

The monitor estimates equivalent API costs using [OpenAI’s standard rates](https://developers.openai.com/api/docs/pricing/). The local price list in `api_prices.py` is dated December 31, 2026. Its reference prices also apply to older measurements. Each row under **Prices and calculation** links to the corresponding model page. For conversion, the monitor divides the USD amount by the [ECB reference rate for December 30, 2026](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html) of 1.0597 USD per EUR. It does not retrieve prices or exchange rates automatically.

For each measurement, the latest custom price for the exact model name takes precedence if it took effect on or before the measurement date in Berlin. A custom price is a flat per-token rate for all context lengths. Custom exchange rates in EUR per USD apply independently from their specified dates. The ECB reference rate applies only to models on the built-in price list. The monitor leaves measurements unpriced if the model is unknown and has no custom price, token counts are missing, or the combination of values is invalid. Coverage is the share of total tokens in the selected period for which the monitor can calculate a cost.

For built-in standard rates other than GPT-5.1-Codex, the monitor treats a measurement with more than 272,000 input tokens, including cached tokens, as a long request. It doubles the input and cache rates and multiplies the output rate by 1.5. Treating each measurement as one request is an approximation. The monitor does not know the exact billing boundaries, service tier, or cache retention period. It uses the short-context write rate for separately reported cache writes when available. The comparison excludes special rates, Hermes usage, tool calls, and taxes.

The monthly comparison uses a reference amount of €100 per calendar month. For the current month, the estimate includes only usage recorded so far. The full amount could be higher if coverage is incomplete. The monitor neither records the reference as a payment nor adds it to the estimate. You can record actual invoices separately.

    Estimated cost = ((input − cache reads − cache writes) × input rate
                     + cache reads × cache read rate
                     + cache writes × cache write rate
                     + output × output rate) / 1,000,000

Output already includes reasoning tokens. A positive, separately reported cache write count requires an explicit write rate. This calculation assumes that cache writes form a separate part of input, distinct from cache reads. The sample checked contained no positive write counts. If the optional field is absent, the monitor applies no separate write charge. Conflicting counts leave the comparison unavailable. The monitor uses decimal arithmetic before returning the result as a JSON number.

## Limits and forecasts

The latest observation for each account and window key determines the reported usage. Simultaneous readings from multiple devices count once. Each installation assumes a single shared Codex account.

To infer a reset, the monitor looks for a drop in usage and a reset time that moves forward by more than 60 seconds, with the same plan and window length. This tolerance accommodates small timestamp differences in the logs. If the new reading arrives more than one minute before the previous reset time and usage is at most 5%, the monitor flags a possible early reset. The history records the observation time. An offline period can span several windows, so the exact reset time may be impossible to reconstruct. A news report cannot confirm a reset for your account.

For a linear forecast, each window needs observations at six or more distinct times, at least four distinct percentage readings, and coverage of at least one fifth of the window and at least one hour. The current series must have a consistent plan and reset time, and usage must never decrease. The latest reading can be no older than one tenth of the window or one hour, whichever is shorter. The monitor stops extrapolating once the window expires or the quota runs out.

- **Hourly average.** The change in reported percentage points divided by the elapsed hours. The daily rate is 24 times this value.
- **Daily budget.** The remaining percentage points divided by the number of 24-hour intervals left. With less than one day left, the budget cannot exceed the remaining quota.
- **Risk.** The monitor compares projected usage up to the reset with the reported balance. The risk is high at 100% or more of that balance, elevated from 80% to under 100%, and low below 80%. This rule assumes an unchanged pace. Only a high risk produces an estimated time of exhaustion.

## Alerts and public news

The monitor recalculates internal alerts on each data request. Thresholds of 50%, 75%, 90%, 95%, and 100% apply to each active window. Upcoming reset alerts begin 30 minutes before the reported reset time. Observed resets and unread relevant news remain in the alert area for seven days. A high-usage alert requires at least seven recorded days in the previous 28 days and today’s usage to exceed twice their median. A previously synchronized device triggers an alert after one hour without successful contact. A powered-off laptop can also cause this alert. Read, format, and live query errors come from the latest collector report.

The server retrieves a fixed set of public pages over HTTPS. The providers see the outgoing IP address and the monitor version. The requests contain no local analytics, account details, or chat data. Summaries are shortened excerpts from the original sources and may be in English.

| Source | Format |
| --- | --- |
| [ChatGPT & Codex Changelog](https://learn.chatgpt.com/docs/changelog/rss.xml) | RSS |
| [GitHub Releases](https://github.com/openai/codex/releases.atom) | Atom |
| [OpenAI Status](https://status.openai.com/history.rss) | RSS |
| [OpenAI Help Center](https://help.openai.com/en/articles/9624314-model-release-notes) | Model Release Notes, HTML |
| [OpenAI News](https://openai.com/news/rss.xml) | RSS, filtered by topic |

The server attempts an hourly refresh, selects up to 20 recent entries per source, and retains the latest 400 entries across all sources. Earlier entries remain available if a request fails. Local classification considers the source, title, and stored excerpt. It also applies to the archive. The monitor prioritizes stable Codex releases, product announcements, and changes to models, quotas, or prices. When GitHub and the changelog both report a stable CLI release, the Focus view gives priority to the changelog. Prereleases, resolved incidents, and background articles remain in the archive. Search and model name detection run locally. Links to statistics respect the selected device source. Classification can miss or misidentify news, particularly if the Help Center changes its HTML structure. Consult the original source for confirmation.

### Global reset announcements

The server checks the [public timeline at codex-reset.com](https://codex-reset.com/timeline/) separately. A global reset announcement must meet all four conditions, `group=reset`, `announcement_state=announced`, `confirmed=true`, and `banked_grant=false`. This excludes previews and credit announcements. An active notice alone is insufficient. The monitor uses `banked_grant` to show the latest credit grant separately.

**News → Special resets** shows up to three confirmed global announcements and the latest credit announcement from the last seven days. An internal alert appears for up to 24 hours when the last reset time in a fresh forecast matches the latest confirmed entry in a fresh timeline. The news item and the alert share their read status. You can turn off the **Global special reset reported** alert independently in **Settings**.

The source supplies the percentages. They do not change your measured account balance, estimated time remaining, daily allocation, or personal reset time. If the monitor observes a weekly reset after the announcement, it displays that event separately according to the local measurement rules. Timing alone cannot establish a causal link.

## Tests

Run the following command from the project directory with Python 3.11 or later and a local time zone database.

    python3 -m unittest discover -s tests -p test_analytics.py -v

These tests use isolated fixtures and require neither a network connection nor a database. The production application never loads the fixtures.

## Calendar-based daily planning

The overview uses the latest reported reading for `codex/10080` and its reset time. Without a valid weekly reading, the calendar remains usable but shows no estimate. The plan uses percentage points of the total weekly quota. The API field `forecasts.budget` provides a time-based comparison only. The calendar calculations do not use it.

All days of the week are initially active. Exceptions in `YYYY-MM-DD` format override the weekly rule. The plan is part of the server settings and is included in database backups. A full active day has weight 1 and an excluded day has weight 0. For the first and last days of a window, the weight reflects the fraction of the day inside the seven-day period. Berlin day boundaries account for daylight saving time changes. While some usable time remains today, the daily target includes the hours already elapsed. Once the last usable period ends, the monitor redistributes the balance across future days.

Under **Breaks**, you can reduce available time for a date, a weekday, or every day. A date-specific rule has the highest priority. Breaks do not stack. An entirely disabled day always has weight 0.

- **Duration** multiplies the fraction of the day inside the quota window by the usable fraction of the day. A twelve-hour break gives a weight of 0.5 for a full day and 0.25 for an ordinary day with a noon reset. Reducing every day by the same proportion leaves the relative distribution unchanged.
- **From / to** subtracts only the scheduled break time inside the quota window. On an ordinary reset day with a noon reset and a break from 9 a.m. to 1 p.m., nine of the 24 hours remain available. An overnight break covers the early and late parts of the same calendar date. When the clocks change, a repeated hour counts twice and a skipped hour does not count.
- **Preview** shows only the usable time left today from now onward. For a duration without fixed times, this is a proportional estimate. Fixed hours use `Europe/Berlin`. These settings affect only budget planning.

Today’s usage is the difference from the last reading before midnight in the same quota window and plan. If the window began today, the starting value is zero. Only readings from the final hour before Berlin midnight qualify as an approximate baseline. If the baseline is missing or inconsistent, the monitor distributes only the measured remaining quota and marks the recommendation as provisional.

The monitor subtracts the reserve before allocating the budget. With 73 percentage points remaining and a 10% reserve, 63 points are available to plan. The reserve cannot exceed the actual balance. The measured account balance stays unchanged. In the following steps, “balance” means the amount available for planning.

1. Add today’s recorded usage to the balance. Multiply that amount by today’s weight divided by the total weight of all active days through the reset.
2. Subtract the amount already used today from today’s target. Allocate at least zero and no more than the remaining weekly balance.
3. Distribute the rest according to the weights of future active days. If you have already exceeded today’s target, the future budget shrinks accordingly. Without any active days, the balance remains unallocated.
4. Starting from measured weekly usage, add each day’s remaining allocation in sequence to obtain the recommended cumulative usage at the end of each day. Only the displayed values are rounded to two decimal places.

By default, the monitor distributes the budget evenly in proportion to available time. For the two alternative distributions, `p` is the relative position of the midpoint of each day’s segment within the quota window, from 0 to 1. **More at the start** multiplies the time weight by `1.5 − p`. **More at the end** uses `0.5 + p`. The monitor normalizes these weights by the sum of the remaining active weights. The plan uses your configured breaks and requires no token conversion or external AI service. Shorter or model-specific limits may apply earlier.

## Simulation and planned usage

The simulation replaces today’s remaining allocation with an additional amount of usage you choose. This amount cannot exceed the measured remaining quota. After subtracting the reserve, the monitor distributes the remaining quota across future active days using the same weights. The preview explicitly indicates when simulated usage draws on the reserve. Breaks receive no allocation. If no active days remain, the balance stays unallocated. Closing the preview discards it. It creates no readings, saves no settings, and changes no Codex data.

The chart includes only measurements from the current seven-day window with a matching plan and reset time. The dashed line connects planned end-of-day values. It cannot predict how actual usage will vary during a day. Days without measurements remain blank in the token history. Interact with the chart to check whether data is available.

## Two quotas on the overview

The display distinguishes `codex/300` and `codex/10080` by their keys. Model-specific quotas remain separate. Each gauge shows 100 minus the reported usage percentage for its window. If the reset time is missing or the window has expired, the monitor stops presenting the reading as current. The next valid reading reactivates that gauge. Readings older than 30 minutes for the short window or one hour for the weekly window carry the label **Older reading**. An accurate countdown does not tell you how recent the usage reading is.

For the weekly limit, **Last 5 hours** in the detail view includes only measurements from the last 18,000 seconds within the same weekly window and plan. A change in the reset time limits this range. The difference in percentage points uses the first and last readings in the interval, each with its timestamp. The monitor omits the difference when there are fewer than two distinct measurement times. It never converts weekly percentage points or tokens into a five-hour quota.

## Usage trend and estimated time remaining

For Pro accounts without a current 300-minute window, the home page shows the same segment of weekly readings. A positive difference represents additional weekly usage. If a reading is corrected within the window, earlier points remain visible. If the last reading falls below the first, the difference remains unknown. After at least 30 minutes of measurements, the monitor displays the average over the period shown.

The time estimate uses only the most recent uninterrupted series. A decrease or a gap longer than 30 minutes starts a new series. The calculation requires at least six readings spanning at least 30 minutes. The latest reading must be no more than 15 minutes old. If usage has increased by at least two percentage points and the balance is positive, the monitor divides the remaining weekly quota by the hourly rate in percentage points. The estimate appears only if you would run out before the reset at that pace.

## Two Macs and one account

In [multi-device mode](INSTALLATION.en.md#multiple-computers), the import deduplicates events using their shared event ID. When copies are identical, the first Mac to report the event gets the attribution. To map a folder, the server combines the device ID with the existing path ID. Earlier mappings without a device ID remain available as a fallback. The device filter also applies to the comparison period. Quota calculations remain independent of the device filter. This installation is designed for a single Codex account.

## Hermes usage

The API total includes calls by main agents and subagents, as well as supporting tasks such as background checks, suggestions, and approvals. The figures come from each session’s per-model counters. The monitor avoids double counting by excluding the separate session total. There is no fixed relationship between tool calls and model calls.

Following Hermes’ local accounting rules, the monitor adds uncached input, cache reads, cache writes, and output. Reasoning is part of output. Hermes measurements are separate from Codex token statistics and quota calculations. The available measurements contain no reliable invoice amounts. The counters cover the entire period available locally. The first and last timestamps alone cannot establish a reliable daily breakdown for a session lasting several days.

The MCP table counts distinct named tools per service. Calls with unknown tool names still count toward total calls. Hiding tools also removes their calls from the displayed totals. Missing status information cannot establish that a call succeeded.
