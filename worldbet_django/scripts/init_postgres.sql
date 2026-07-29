-- Ejecutar en pgAdmin → Query Tool (conectado como postgres)
-- O: psql -U postgres -h localhost -f scripts/init_postgres.sql

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'quiniela') THEN
    CREATE ROLE quiniela LOGIN PASSWORD 'quiniela';
  ELSE
    ALTER ROLE quiniela WITH LOGIN PASSWORD 'quiniela';
  END IF;
END
$$;

-- Si la base ya existe, ignora el error "already exists"
CREATE DATABASE quiniela OWNER quiniela;

GRANT ALL PRIVILEGES ON DATABASE quiniela TO quiniela;
