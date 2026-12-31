CREATE TABLE devices(id text PRIMARY KEY, name text NOT NULL, digest text UNIQUE NOT NULL, last bigint, quality jsonb DEFAULT '{}', revoked boolean DEFAULT false);
CREATE TABLE sessions(digest text PRIMARY KEY, expires bigint NOT NULL);
CREATE TABLE pairing(digest text PRIMARY KEY, expires bigint NOT NULL);
CREATE TABLE events(id text PRIMARY KEY, device text REFERENCES devices, ts bigint NOT NULL, payload jsonb NOT NULL);
CREATE INDEX events_ts ON events(ts);
CREATE TABLE limits(id text PRIMARY KEY, ts bigint NOT NULL, payload jsonb NOT NULL);
CREATE TABLE kv(key text PRIMARY KEY, value jsonb NOT NULL);
INSERT INTO kv VALUES ('settings','{"projects":{},"prices":[],"rates":[],"bookings":[],"disabled":[],"read":[]}'),('backup','0'),('saved','0'),('news','{}');
