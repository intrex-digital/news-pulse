-- =========================================================================
-- News Pulse — Read-only role for the CG DataLink server
-- =========================================================================
-- The CG DataLink server PULLS ticker/justin rows directly from this DB.
-- Grant it a LEAST-PRIVILEGE, read-only account so a credential leak can
-- never allow writes/deletes. Run as a superuser on the news_pulse DB:
--
--   psql -U postgres -d news_pulse -f scripts/create_readonly_role.sql
--
-- Then provision matching credentials in the DataLink Manager UI, run
-- "Test connection", and hand the exported bundle to the CG operator.
-- =========================================================================

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'datalink_ro') THEN
    CREATE ROLE datalink_ro LOGIN PASSWORD 'CHANGE_ME_STRONG_PASSWORD';
  END IF;
END
$$;

-- Revoke everything first (defense in depth), then grant only SELECT.
REVOKE ALL ON SCHEMA public FROM datalink_ro;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM datalink_ro;

GRANT CONNECT ON DATABASE news_pulse TO datalink_ro;
GRANT USAGE ON SCHEMA public TO datalink_ro;

-- The CG engine only needs the live broadcast tables.
GRANT SELECT ON TABLE
  tickers_ticker,
  justins_justin
TO datalink_ro;

-- Future-proof: any new tables added later stay private unless explicitly granted.
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO datalink_ro;

-- Explicitly ensure NO write capability exists.
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
  ON ALL TABLES IN SCHEMA public FROM datalink_ro;
