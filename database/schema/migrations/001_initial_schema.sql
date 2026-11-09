-- PLANNED example only. Never executed in Phase 05.
-- Migration naming: NNN_description.sql. Application tool records schema version separately.
CREATE SCHEMA IF NOT EXISTS application;
CREATE TABLE IF NOT EXISTS application.service_metadata (
  id uuid PRIMARY KEY,
  service_name text NOT NULL UNIQUE,
  created_at timestamptz NOT NULL DEFAULT now()
);
