-- ═══════════════════════════════════════════════════════════
-- CareIQ: Row-Level Security Initialization
-- Runs on first PostgreSQL container start
-- ═══════════════════════════════════════════════════════════

-- Enable the pgcrypto extension for UUID generation
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create a function to get the current tenant_id from session variable
CREATE OR REPLACE FUNCTION current_tenant_id() RETURNS UUID AS $$
BEGIN
    RETURN NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql STABLE;

-- RLS policies will be applied after Django migrations create the tables.
-- See backend/app/migrations/ for the RLS policy migration.
