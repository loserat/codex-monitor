-- A single, stable, opaque user handle for this personal dashboard.
INSERT INTO kv(key, value) VALUES ('passkey_user', to_jsonb(gen_random_uuid()::text));
CREATE TABLE passkeys (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rp text NOT NULL,
    credential_id bytea NOT NULL UNIQUE,
    public_key bytea NOT NULL,
    sign_count bigint NOT NULL CHECK(sign_count >= 0),
    created bigint NOT NULL,
    last_used bigint
);
ALTER TABLE sessions ADD COLUMN passkey_id bigint REFERENCES passkeys(id) ON DELETE CASCADE;
ALTER TABLE sessions ADD COLUMN password_until bigint;
