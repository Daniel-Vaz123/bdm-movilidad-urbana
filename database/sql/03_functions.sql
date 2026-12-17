-- =============================================================
-- BDM-1301 Movilidad Urbana — Scalar Functions
-- Engine : PostgreSQL 16
-- File   : 03_functions.sql
-- Order  : 4
--
-- PostgreSQL uses CREATE OR REPLACE FUNCTION.
-- SQL Server equivalents are shown in comments as
-- CREATE OR ALTER FUNCTION (requires SQL Server 2016+).
-- =============================================================

-- ─────────────────────────────────────────────────────────────
-- fn_calcular_retraso_min
--
-- Returns the delay in minutes between two timestamps.
-- Positive  = late  (real > scheduled)
-- Negative  = early (real < scheduled)
-- NULL      = when either argument is NULL
--
-- SQL Server equivalent:
-- CREATE OR ALTER FUNCTION dbo.fn_calcular_retraso_min (
--     @hora_programada DATETIMEOFFSET,
--     @hora_real       DATETIMEOFFSET
-- ) RETURNS NUMERIC(8,2) AS
-- BEGIN
--     IF @hora_programada IS NULL OR @hora_real IS NULL RETURN NULL;
--     RETURN CAST(DATEDIFF(SECOND, @hora_programada, @hora_real) AS NUMERIC(8,2)) / 60.0;
-- END;
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION fn_calcular_retraso_min(
    p_hora_programada   TIMESTAMPTZ,
    p_hora_real         TIMESTAMPTZ
)
RETURNS NUMERIC(8,2)
LANGUAGE SQL
IMMUTABLE
RETURNS NULL ON NULL INPUT   -- automatically returns NULL if any arg is NULL
AS $$
    SELECT ROUND(
        EXTRACT(EPOCH FROM (p_hora_real - p_hora_programada)) / 60.0,
        2
    )::NUMERIC(8,2);
$$;

COMMENT ON FUNCTION fn_calcular_retraso_min(TIMESTAMPTZ, TIMESTAMPTZ) IS
    'Calcula el retraso en minutos entre hora programada y hora real. '
    'Devuelve NULL si cualquier argumento es NULL. '
    'Positivo = retraso; negativo = adelanto.';


-- ─────────────────────────────────────────────────────────────
-- fn_clasificar_puntualidad
--
-- Classifies a delay value into one of three labels.
-- Thresholds match ON_TIME_TOLERANCE_MINUTES default (3 min).
--
-- Returns:
--   'A Tiempo'       if retraso_min <= 3
--   'Retraso Leve'   if retraso_min <= 10
--   'Retraso Crítico' if retraso_min > 10
--   NULL             if retraso_min IS NULL
--
-- SQL Server equivalent:
-- CREATE OR ALTER FUNCTION dbo.fn_clasificar_puntualidad (
--     @retraso_min NUMERIC(8,2)
-- ) RETURNS VARCHAR(20) AS
-- BEGIN
--     IF @retraso_min IS NULL RETURN NULL;
--     IF @retraso_min <= 3   RETURN N'A Tiempo';
--     IF @retraso_min <= 10  RETURN N'Retraso Leve';
--     RETURN N'Retraso Crítico';
-- END;
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION fn_clasificar_puntualidad(
    p_retraso_min   NUMERIC
)
RETURNS VARCHAR(20)
LANGUAGE SQL
IMMUTABLE
AS $$
    SELECT
        CASE
            WHEN p_retraso_min IS NULL   THEN NULL
            WHEN p_retraso_min <= 3      THEN 'A Tiempo'
            WHEN p_retraso_min <= 10     THEN 'Retraso Leve'
            ELSE                              'Retraso Crítico'
        END;
$$;

COMMENT ON FUNCTION fn_clasificar_puntualidad(NUMERIC) IS
    'Clasifica un retraso en minutos: '
    '"A Tiempo" (≤3 min), "Retraso Leve" (≤10 min), "Retraso Crítico" (>10 min). '
    'Devuelve NULL si el argumento es NULL.';
