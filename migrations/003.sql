-- These are cumulative snapshots of local measurements, not Codex token events.
CREATE TABLE agent_reports (
    device text NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    source text NOT NULL CHECK (source IN ('codex', 'hermes')),
    observed bigint NOT NULL,
    received bigint NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (device, source)
);
