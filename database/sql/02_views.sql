-- =============================================================
-- BDM-1301 Movilidad Urbana — Views
-- Engine : PostgreSQL 16
-- File   : 02_views.sql
-- Order  : 3
--
-- Views are read-only and require no special permissions
-- beyond SELECT on the base tables.
-- SQL Server equivalents: identical syntax (CREATE OR ALTER VIEW).
-- =============================================================

-- ─────────────────────────────────────────────────────────────
-- vw_puntualidad_ruta
-- One row per active route with on-time performance metrics.
-- Used by: Dashboard KPI, Puntualidad chart, Reports master row.
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_puntualidad_ruta AS
SELECT
    r.id                                        AS id_ruta,
    r.nombre                                    AS nombre_ruta,
    r.tipo                                      AS tipo_ruta,
    r.color_hex,
    -- Total arrivals that have an actual timestamp
    COUNT(ra.id)                                AS total_arribos,
    -- Arrivals within the tolerance window (default 3 min)
    -- The tolerance is stored in resumenes_diarios.puntualidad_pct by ETL;
    -- here we use a fixed 3-minute threshold for the live view.
    COUNT(ra.id) FILTER (
        WHERE ra.retraso_min IS NOT NULL
          AND ra.retraso_min <= 3
    )                                           AS arribos_a_tiempo,
    -- Puntualidad percentage (NULL when no arrivals recorded yet)
    CASE
        WHEN COUNT(ra.id) = 0 THEN NULL
        ELSE ROUND(
            100.0 *
            COUNT(ra.id) FILTER (
                WHERE ra.retraso_min IS NOT NULL
                  AND ra.retraso_min <= 3
            ) / NULLIF(COUNT(ra.id), 0),
        2)
    END                                         AS puntualidad_pct,
    -- Average delay across all recorded arrivals
    ROUND(AVG(ra.retraso_min), 2)               AS retraso_promedio_min
FROM
    rutas       r
    LEFT JOIN registros_arribo ra
           ON ra.id_ruta = r.id
          AND ra.fecha_hora_real_arribo IS NOT NULL
WHERE
    r.activa = TRUE
GROUP BY
    r.id, r.nombre, r.tipo, r.color_hex
ORDER BY
    r.id;

COMMENT ON VIEW vw_puntualidad_ruta IS
    'Métricas de puntualidad en tiempo real por ruta activa. Umbral fijo de 3 min; el ETL usa ON_TIME_TOLERANCE_MINUTES.';


-- ─────────────────────────────────────────────────────────────
-- vw_demanda_horaria
-- Passenger demand grouped by route and named time band.
-- Used by: Dashboard demand chart, ETL franja mapping.
--
-- FIX: use a CTE ("base") to materialise franja_horaria as a
-- real column before GROUP BY and ORDER BY reference it.
-- PostgreSQL does not allow a SELECT-list alias in GROUP BY or
-- in a CASE inside ORDER BY within the same query level.
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_demanda_horaria AS
WITH base AS (
    SELECT
        r.id                AS id_ruta,
        r.nombre            AS nombre_ruta,
        ra.aforo,
        ra.id               AS arribo_id,
        -- Materialise the time-band label here so GROUP BY / ORDER BY
        -- can reference it as an ordinary column.
        CASE
            WHEN EXTRACT(HOUR FROM ra.fecha_hora_real_arribo) BETWEEN  0 AND  4
                THEN 'Madrugada'
            WHEN EXTRACT(HOUR FROM ra.fecha_hora_real_arribo) BETWEEN  5 AND  6
                THEN 'Valle Temprano'
            WHEN EXTRACT(HOUR FROM ra.fecha_hora_real_arribo) BETWEEN  7 AND  9
                THEN 'Pico AM'
            WHEN EXTRACT(HOUR FROM ra.fecha_hora_real_arribo) BETWEEN 10 AND 16
                THEN 'Intermedia'
            WHEN EXTRACT(HOUR FROM ra.fecha_hora_real_arribo) BETWEEN 17 AND 20
                THEN 'Pico PM'
            ELSE 'Nocturna'
        END                 AS franja_horaria
    FROM
        rutas              r
        JOIN registros_arribo ra ON ra.id_ruta = r.id
    WHERE
        ra.fecha_hora_real_arribo IS NOT NULL
)
SELECT
    id_ruta,
    nombre_ruta,
    franja_horaria,
    SUM(aforo)              AS demanda_total,
    COUNT(arribo_id)        AS num_servicios
FROM base
GROUP BY
    id_ruta, nombre_ruta, franja_horaria
ORDER BY
    id_ruta,
    CASE franja_horaria
        WHEN 'Madrugada'      THEN 1
        WHEN 'Valle Temprano' THEN 2
        WHEN 'Pico AM'        THEN 3
        WHEN 'Intermedia'     THEN 4
        WHEN 'Pico PM'        THEN 5
        ELSE                       6
    END;

COMMENT ON VIEW vw_demanda_horaria IS
    'Demanda de pasajeros (suma de aforo) agrupada por ruta y franja horaria.';


-- ─────────────────────────────────────────────────────────────
-- vw_resumen_incidencias
-- Incident summary per route, excluding soft-deleted records.
-- Used by: Dashboard KPI (open incidents), Monitor page.
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_resumen_incidencias AS
SELECT
    r.id                                                        AS id_ruta,
    r.nombre                                                    AS nombre_ruta,
    COUNT(i.id)                                                 AS total_incidencias,
    COUNT(i.id) FILTER (WHERE i.severidad = 'critica')          AS incidencias_criticas,
    COUNT(i.id) FILTER (WHERE i.activa = TRUE)                  AS incidencias_activas,
    MAX(i.created_at)                                           AS ultima_incidencia,
    -- Most recent active incident description (useful for dashboard tooltip)
    (
        SELECT i2.descripcion
        FROM   incidencias i2
        WHERE  i2.id_ruta = r.id
          AND  i2.activa  = TRUE
        ORDER  BY i2.created_at DESC
        LIMIT  1
    )                                                           AS descripcion_ultima
FROM
    rutas r
    LEFT JOIN incidencias i
           ON i.id_ruta = r.id
          AND i.activa  = TRUE   -- only count active (non-soft-deleted)
WHERE
    r.activa = TRUE
GROUP BY
    r.id, r.nombre
ORDER BY
    incidencias_criticas DESC, total_incidencias DESC;

COMMENT ON VIEW vw_resumen_incidencias IS
    'Resumen de incidencias activas por ruta. Excluye registros con activa = FALSE (soft-delete).';