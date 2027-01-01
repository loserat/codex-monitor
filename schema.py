from datetime import date
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Count = Annotated[int, Field(ge=0, lt=2**53, strict=True)]
Stamp = Annotated[int, Field(ge=0, lt=4102444800)]
Text = Annotated[str, Field(max_length=512)]
Amount = Annotated[float, Field(ge=0, le=1e10)]
Currency = Literal["USD", "EUR"]


class Record(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class Event(Record):
    id: Text
    chat: Text
    parent: Text | None
    project: Text
    path_id: Text
    title: Text | None
    kind: Literal['chat', 'agent', 'system', 'guardian']
    model: Text
    effort: Text | None
    task: Text | None
    ts: Stamp
    input: Count | None
    cached: Count | None
    write: Count | None
    output: Count | None
    reasoning: Count | None
    total: Count | None

    @model_validator(mode="after")
    def consistent(self):
        if self.input is not None and (self.cached or 0) > self.input:
            raise ValueError("Cache")
        if self.output is not None and (self.reasoning or 0) > self.output:
            raise ValueError("Reasoning")
        if None not in (self.total, self.input, self.output) and self.total != self.input + self.output:
            raise ValueError("Summe")
        return self


class Window(Record):
    key: Text
    ts: Stamp
    used: Annotated[float, Field(ge=0, le=100)]
    minutes: Annotated[int, Field(gt=0, le=5256000)]
    reset: Stamp | None
    credits: Amount | None
    plan: Text | None
    extra: Count | None


class Batch(Record):
    events: list[Event] = Field(max_length=1000)
    limits: list[Window] = Field(max_length=1000)
    quality: dict[Text, float]


class Project(Record):
    name: Text
    group: Text
    hidden: bool


class Price(Record):
    date: date
    model: Text
    input: Amount
    cached: Amount
    write: Amount | None = None
    output: Amount
    currency: Currency


class Exchange(Record):
    date: date
    eur_per_usd: Annotated[float, Field(ge=0.000001, le=10000)]


class Booking(Record):
    date: date
    label: Text
    amount: Amount
    currency: Currency
    kind: Literal['monthly', 'yearly', 'api', 'credits', 'other']


class Break(Record):
    minutes: Annotated[int, Field(ge=0, le=1440, strict=True)]
    start: Annotated[int, Field(ge=0, lt=1440, strict=True)] | None = None

    @model_validator(mode="after")
    def valid_interval(self):
        if self.start is not None and self.minutes in (0, 1440):
            raise ValueError("Für eine feste Pause müssen Beginn und Ende verschieden sein.")
        return self


BreakKey = Annotated[str, Field(pattern=r"^(daily|w[0-6]|[0-9]{4}-[0-9]{2}-[0-9]{2})$")]


class Schedule(Record):
    reserve: Annotated[int, Field(ge=0, le=30, strict=True)] | None = None
    strategy: Literal['even', 'early', 'late'] | None = None
    weekdays: list[Annotated[int, Field(ge=0, le=6, strict=True)]] = Field(max_length=7)
    exceptions: dict[date, bool] = Field(max_length=3660)
    breaks: dict[BreakKey, Break] | None = Field(default=None, max_length=3668)

    @model_validator(mode="after")
    def valid_dates(self):
        for key in self.breaks or {}:
            if len(key) == 10:
                date.fromisoformat(key)
        return self


class Settings(Record):
    schedule: Schedule | None = None
    prices: list[Price] | None = None
    rates: list[Exchange] | None = None
    bookings: list[Booking] | None = None
    projects: dict[Text, Project] | None = None
    disabled: list[Text] | None = None
    read: list[Text] | None = None


class Pair(Record):
    code: Text
    name: Annotated[str, Field(min_length=1, max_length=100)]


class Login(Record):
    password: Text


class Device(Record):
    id: Text


class PasskeyStart(Record):
    password: Text = ''


class PasskeyFinish(Record):
    credential: dict


class PasskeyRemove(Record):
    id: Count
    password: Text


AgentID = Annotated[str, Field(pattern=r'^[a-f0-9]{24}$')]
AgentName = Annotated[str, Field(pattern=r'^[A-Za-z0-9_.+-]{1,100}$')]


class LocalSources(Record):
    model_config = ConfigDict(strict=True)
    codex: bool
    hermes: bool
    claude: bool


class Discovery(Record):
    available: LocalSources


class Integration(Record):
    source: Literal['codex', 'hermes', 'claude'] | None = None
    provider: AgentName | None = None
    codex_provider: AgentName | None = None
    enabled: Annotated[bool, Field(strict=True)]

    @model_validator(mode='after')
    def one_target(self):
        if sum(x is not None for x in (self.source, self.provider, self.codex_provider)) != 1:
            raise ValueError('Genau eine Quelle oder einen Anbieter angeben.')
        return self


class ToolName(Record):
    session: AgentID
    server: AgentName
    tool: AgentName
    disabled: bool


class CodexCall(ToolName):
    provider: AgentName | None = None
    id: AgentID
    ts: Stamp
    status: Literal['completed', 'failed', 'unknown']


class HermesCounter(Record):
    session: AgentID
    sub: bool
    calls: Count
    first: Stamp | None
    last: Stamp | None


class HermesTool(ToolName, HermesCounter):
    pass


class HermesModel(HermesCounter):
    provider: AgentName
    host: Annotated[str, Field(pattern=r'^[a-z0-9.-]{0,100}$')]
    model: Annotated[str, Field(pattern=r'^[a-zA-Z0-9._+:/@-]{1,160}$')]
    task: Annotated[str, Field(pattern=r'^[A-Za-z0-9_.+-]{0,100}$')]
    input: Count
    output: Count
    cached: Count
    write: Count
    reasoning: Count


class HermesProfile(Record):
    name: AgentName
    usage: list[HermesModel] = Field(max_length=10000)
    tools: list[HermesTool] = Field(max_length=10000)


class AgentReport(Record):
    providers: list[AgentName] | None = Field(default=None, max_length=64)
    observed: Annotated[int, Field(ge=0, strict=True, lt=4102444800000)]
    codex: list[CodexCall] | None = Field(default=None, max_length=25000)
    hermes: list[HermesProfile] | None = Field(default=None, max_length=256)

    @model_validator(mode='after')
    def single_source(self):
        if (self.codex is None) == (self.hermes is None):
            raise ValueError('Genau eine Quelle erforderlich.')
        if self.hermes is not None and self.providers is not None:
            raise ValueError('Nur für Codex.')
        if self.hermes and len(set(p.name for p in self.hermes)) != len(self.hermes):
            raise ValueError('Profil doppelt erfasst.')
        return self


# Volatile telemetry only. No user messages, file paths or tool parameters.
ActivityLabel = Annotated[str, Field(pattern=r'^[A-Za-z0-9._+:/@-]{1,160}$')]


class ActivityAction(Record):
    id: AgentID
    ts: Stamp
    tool: Annotated[str, Field(pattern=r'^[A-Za-z0-9._+-]{1,160}$')]


class Activity(Record):
    provider: AgentName | None = None
    source: Literal['codex', 'claude', 'hermes']
    session: AgentID
    parent: AgentID | None = None
    sub: bool
    state: Literal['running', 'waiting', 'finished', 'aborted', 'recent']
    actions: list[ActivityAction] = Field(default_factory=list, max_length=24)
    ts: Stamp
    started: Stamp | None = None
    model: ActivityLabel | None = None
    tool: ActivityLabel | None = None
    total: Count | None = None
    path_id: Annotated[str, Field(pattern=r'^[a-f0-9]{64}$')] | None = None


class ActivityReport(Record):
    observed: Annotated[int, Field(ge=0, strict=True, lt=4102444800000)]
    rows: list[Activity] = Field(max_length=64)

    @model_validator(mode='after')
    def coherent(self):
        seen = set()
        for row in self.rows:
            key = row.source, row.session
            if key in seen or row.session == row.parent:
                raise ValueError('Invalid session')
            if row.source == 'codex' and not row.path_id:
                raise ValueError('Missing project reference')
            if row.started is not None and row.started > row.ts or row.ts > self.observed // 1000 + 5:
                raise ValueError('Invalid observation time')
            if len({a.id for a in row.actions}) != len(row.actions) or any(
                    a.ts > self.observed // 1000 + 5 for a in row.actions):
                raise ValueError('Invalid activity trail')
            seen.add(key)
        return self
