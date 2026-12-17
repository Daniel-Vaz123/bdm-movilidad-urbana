-- =============================================================
-- BDM-1301 Movilidad Urbana — Indexes
-- Engine : PostgreSQL 16
-- File   : 01_indexes.sql
-- Order  : 2
-- =============================================================

-- ── registros_arribo ─────────────────────────────────────────
-- Supports date-range reporting queries and JOINs from the views

CREATE INDEX IF NOT EXISTS idx_arribo_fecha
    ON registros_arribo (fecha_hora_real_arribo);
-- SQL Server: CREATE INDEX idx_arribo_fecha ON registros_arribo (fecha_hora_real_arribo);

CREATE INDEX IF NOT EXISTS idx_arribo_id_parada
    ON registros_arribo (id_parada);

CREATE INDEX IF NOT EXISTS idx_arribo_id_ruta
    ON registros_arribo (id_ruta);

-- Composite index for the common (ruta, date) filter pattern
CREATE INDEX IF NOT EXISTS idx_arribo_ruta_fecha
    ON registros_arribo (id_ruta, fecha_hora_real_arribo);

-- ── incidencias ──────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_incidencia_id_ruta
    ON incidencias (id_ruta);

-- Partial index: only active incidents (most queries filter activa=TRUE)
CREATE INDEX IF NOT EXISTS idx_incidencia_activa
    ON incidencias (id_ruta) WHERE activa = TRUE;
-- SQL Server partial index equivalent:
-- CREATE INDEX idx_incidencia_activa ON incidencias (id_ruta) WHERE activa = 1;

-- ── resumenes_diarios ────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_resumen_ruta_fecha
    ON resumenes_diarios (id_ruta, fecha DESC);

-- ── bitacora_incidencias ─────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_bitacora_id_incidencia
    ON bitacora_incidencias (id_incidencia);

CREATE INDEX IF NOT EXISTS idx_bitacora_fecha
    ON bitacora_incidencias (fecha_hora DESC);
