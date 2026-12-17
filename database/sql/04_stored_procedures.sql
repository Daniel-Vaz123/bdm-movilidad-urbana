-- =============================================================
-- BDM-1301 Movilidad Urbana â€” Stored Procedures
-- Engine : PostgreSQL 16
-- File   : 04_stored_procedures.sql
-- Order  : 5
--
-- PostgreSQL does not have T-SQL-style stored procedures that
-- return result sets natively; we use LANGUAGE plpgsql procedures
-- (for DML with OUT params) and LANGUAGE sql FUNCTIONS that
-- return TABLE or SETOF for queries.
--
-- SQL Server equivalents are shown in comments for each object.
-- =============================================================

-- â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
-- sp_registrar_arribo
--
-- Registers an actual arrival at a stop and returns the new ID.
-- Calls fn_calcular_retraso_min implicitly via the generated
-- column; validates inputs before insert.
--
-- Parameters:
--   p_id_parada             INT        -- stop ID
--   p_id_ruta               INT        -- route ID
--   p_fecha_hora_programada TIMESTAMPTZ
--   p_fecha_hora_real       TIMESTAMPTZ
--   p_fecha_hora_salida     TIMESTAMPTZ (nullable)
--   p_aforo                 INT
--
-- Returns: id of the inserted row (OUT parameter p_new_id)
--
-- SQL Server equivalent:
-- CREATE OR ALTER PROCEDURE dbo.sp_registrar_arribo
--     @p_id_parada             INT,
--     @p_id_ruta               INT,
--     @p_fecha_hora_programada DATETIMEOFFSET,
--     @p_fecha_hora_real       DATETIMEOFFSET,
--     @p_fecha_hora_salida     DATETIMEOFFSET = NULL,
--     @p_aforo                 INT,
--     @new_id                  INT OUTPUT
-- AS BEGIN
--     SET NOCOUNT ON;
--     INSERT INTO registros_arribo (id_parada, id_ruta, fecha_hora_programada,
--         fecha_hora_real_arribo, fecha_hora_real_salida, aforo)
--     VALUES (@p_id_parada, @p_id_ruta, @p_fecha_hora_programada,
--             @p_fecha_hora_real, @p_fecha_hora_salida, @p_aforo);
--     SET @new_id = SCOPE_IDENTITY();
-- END;
-- â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
CREATE OR REPLACE PROCEDURE sp_registrar_arribo(
    -- OUT parameter listed first so no IN...DEFAULT precedes it.
    -- PostgreSQL 16 rule: an OUT parameter may not follow an IN
    -- parameter that carries a DEFAULT value.
    OUT p_new_id                INT,
    IN  p_id_parada             INT,
    IN  p_id_ruta               INT,
    IN  p_fecha_hora_programada TIMESTAMPTZ,
    IN  p_fecha_hora_real       TIMESTAMPTZ,
    -- Callers pass NULL explicitly when salida is unknown.
    IN  p_fecha_hora_salida     TIMESTAMPTZ,
    -- Callers pass 0 explicitly when aforo is not measured.
    IN  p_aforo                 INT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_capacidad     INT;
    v_salida        TIMESTAMPTZ;
    v_aforo         INT;
BEGIN
    -- Apply in-body defaults so callers may pass NULL
    v_salida := p_fecha_hora_salida;          -- NULL is a valid value
    v_aforo  := COALESCE(p_aforo, 0);

    -- â”€â”€ Validation 1: aforo vs capacidad_maxima â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    SELECT capacidad_maxima
      INTO v_capacidad
      FROM paradas
     WHERE id = p_id_parada;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Parada % no existe.', p_id_parada
            USING ERRCODE = 'foreign_key_violation';
    END IF;

    IF v_aforo > v_capacidad THEN
        RAISE EXCEPTION
            'Aforo % supera la capacidad mÃ¡xima % de la parada %.',
            v_aforo, v_capacidad, p_id_parada
            USING ERRCODE = 'check_violation';
    END IF;

    -- â”€â”€ Validation 2: real arrival not more than 24 h in future
    IF p_fecha_hora_real IS NOT NULL
       AND p_fecha_hora_real > NOW() + INTERVAL '24 hours' THEN
        RAISE EXCEPTION
            'fecha_hora_real_arribo % estÃ¡ mÃ¡s de 24 horas en el futuro.',
            p_fecha_hora_real
            USING ERRCODE = 'check_violation';
    END IF;

    -- â”€â”€ Insert â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    INSERT INTO registros_arribo (
        id_parada,
        id_ruta,
        fecha_hora_programada,
        fecha_hora_real_arribo,
        fecha_hora_real_salida,
        aforo
    )
    VALUES (
        p_id_parada,
        p_id_ruta,
        p_fecha_hora_programada,
        p_fecha_hora_real,
        v_salida,
        v_aforo
    )
    RETURNING id INTO p_new_id;
END;
$$;

COMMENT ON PROCEDURE sp_registrar_arribo IS
    'Registra un arribo real en una parada. Valida aforo y fecha futura. '
    'Devuelve el id del registro insertado vÃ­a parÃ¡metro OUT p_new_id.';


-- â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
-- sp_generar_resumen_diario
--
-- Aggregates arrival data for a given date and upserts one row
-- per route into resumenes_diarios.
-- Designed to run once per day (after midnight).
--
-- Parameters:
--   p_fecha   DATE  -- date to summarize (default: yesterday)
--
-- FIX: CURRENT_DATE - INTERVAL '1 day' returns TIMESTAMPTZ in
-- some PostgreSQL contexts; cast explicitly to DATE.
--
-- SQL Server equivalent:
-- CREATE OR ALTER PROCEDURE dbo.sp_generar_resumen_diario
--     @p_fecha DATE = NULL
-- AS BEGIN
--     SET NOCOUNT ON;
--     DECLARE @target DATE = ISNULL(@p_fecha, CAST(DATEADD(DAY,-1,GETDATE()) AS DATE));
--     MERGE resumenes_diarios AS tgt
--     USING (
--         SELECT id_ruta, COUNT(*) AS total_arribos,
--                AVG(CAST(retraso_min AS FLOAT)) AS retraso_prom,
--                SUM(aforo) AS demanda_total,
--                100.0 * SUM(CASE WHEN retraso_min <= 3 THEN 1 ELSE 0 END)
--                       / NULLIF(COUNT(*),0) AS puntualidad_pct
--         FROM registros_arribo
--         WHERE CAST(fecha_hora_real_arribo AS DATE) = @target
--           AND fecha_hora_real_arribo IS NOT NULL
--         GROUP BY id_ruta
--     ) AS src ON tgt.id_ruta = src.id_ruta AND tgt.fecha = @target
--     WHEN MATCHED THEN UPDATE SET ...
--     WHEN NOT MATCHED THEN INSERT ...;
-- END;
-- â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
CREATE OR REPLACE PROCEDURE sp_generar_resumen_diario(
    IN p_fecha DATE DEFAULT NULL
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_fecha DATE;
BEGIN
    -- Default to yesterday; cast explicitly to DATE to avoid
    -- TIMESTAMPTZ type mismatch in the WHERE clause below.
    v_fecha := COALESCE(p_fecha, (CURRENT_DATE - INTERVAL '1 day')::DATE);

    INSERT INTO resumenes_diarios (
        id_ruta,
        fecha,
        total_arribos,
        puntualidad_pct,
        retraso_promedio,
        demanda_total,
        generado_en
    )
    SELECT
        ra.id_ruta,
        v_fecha,
        COUNT(*)                                                AS total_arribos,
        ROUND(
            100.0 * COUNT(*) FILTER (WHERE ra.retraso_min <= 3)
            / NULLIF(COUNT(*), 0),
        2)                                                      AS puntualidad_pct,
        ROUND(AVG(ra.retraso_min), 2)                           AS retraso_promedio,
        SUM(ra.aforo)                                           AS demanda_total,
        NOW()
    FROM registros_arribo ra
    WHERE ra.fecha_hora_real_arribo::DATE = v_fecha
      AND ra.fecha_hora_real_arribo IS NOT NULL
    GROUP BY ra.id_ruta
    ON CONFLICT (id_ruta, fecha)
    DO UPDATE SET
        total_arribos    = EXCLUDED.total_arribos,
        puntualidad_pct  = EXCLUDED.puntualidad_pct,
        retraso_promedio = EXCLUDED.retraso_promedio,
        demanda_total    = EXCLUDED.demanda_total,
        generado_en      = EXCLUDED.generado_en;

    RAISE NOTICE 'sp_generar_resumen_diario: procesada fecha %.', v_fecha;
END;
$$;

COMMENT ON PROCEDURE sp_generar_resumen_diario IS
    'Agrega registros_arribo del dÃ­a p_fecha (default: ayer) y hace UPSERT en resumenes_diarios.';


-- â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
-- sp_consultar_reporte_maestro_detalle   (implemented as FUNCTION)
--
-- Returns a combined recordset with:
--   - master: one row per route (from vw_puntualidad_ruta)
--   - detail: stops (type='parada') and latest 3 incidents
--             (type='incidencia') per route
--
-- Called by the backend repository layer for the Reports page.
-- p_id_ruta = NULL returns all routes.
--
-- FIX: COALESCE(p.nombre, 'Ruta completa') in the UNION ALL
-- branch must be cast to VARCHAR to match the first branch's
-- p.nombre VARCHAR(100) type; without the cast PostgreSQL
-- cannot resolve the UNION column type.
--
-- SQL Server equivalent:
-- CREATE OR ALTER PROCEDURE dbo.sp_consultar_reporte_maestro_detalle
--     @p_id_ruta INT = NULL
-- AS BEGIN
--     SET NOCOUNT ON;
--     -- Result set 1: master
--     SELECT * FROM vw_puntualidad_ruta
--     WHERE @p_id_ruta IS NULL OR id_ruta = @p_id_ruta;
--     -- Result set 2: detail
--     SELECT p.id, p.nombre, p.orden_en_ruta, p.latitud, p.longitud,
--            h.hora_programada_arribo, h.hora_programada_salida,
--            i.tipo, i.severidad, i.descripcion, i.created_at
--     FROM paradas p ...;
-- END;
-- â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
CREATE OR REPLACE FUNCTION sp_consultar_reporte_maestro_detalle(
    p_id_ruta INT DEFAULT NULL
)
RETURNS TABLE (
    -- â”€â”€ master columns â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    m_id_ruta           INT,
    m_nombre_ruta       VARCHAR,
    m_tipo_ruta         VARCHAR,
    m_color_hex         CHAR(7),
    m_total_arribos     BIGINT,
    m_puntualidad_pct   NUMERIC,
    m_retraso_prom      NUMERIC,
    -- â”€â”€ detail columns â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    d_tipo              VARCHAR,   -- 'parada' | 'incidencia'
    d_id                INT,
    d_nombre            VARCHAR,
    d_orden             SMALLINT,
    d_latitud           NUMERIC,
    d_longitud          NUMERIC,
    d_hora_arribo       TIME,
    d_hora_salida       TIME,
    d_severidad         VARCHAR,
    d_descripcion       TEXT,
    d_fecha             TIMESTAMPTZ
)
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    -- â”€â”€ Paradas (detail type = 'parada') â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    RETURN QUERY
    SELECT
        v.id_ruta::INT,
        v.nombre_ruta::VARCHAR,
        v.tipo_ruta::VARCHAR,
        v.color_hex::CHAR(7),
        v.total_arribos::BIGINT,
        v.puntualidad_pct::NUMERIC,
        v.retraso_promedio_min::NUMERIC,
        'parada'::VARCHAR           AS d_tipo,
        p.id::INT,
        p.nombre::VARCHAR,
        p.orden_en_ruta::SMALLINT,
        p.latitud::NUMERIC,
        p.longitud::NUMERIC,
        h.hora_programada_arribo::TIME,
        h.hora_programada_salida::TIME,
        NULL::VARCHAR               AS d_severidad,
        NULL::TEXT                  AS d_descripcion,
        NULL::TIMESTAMPTZ           AS d_fecha
    FROM vw_puntualidad_ruta v
    JOIN paradas  p ON p.id_ruta = v.id_ruta
    LEFT JOIN (
        -- Latest schedule for each stop
        SELECT DISTINCT ON (id_parada)
               id_parada, hora_programada_arribo, hora_programada_salida
        FROM   horarios
        ORDER  BY id_parada, hora_programada_salida DESC
    ) h ON h.id_parada = p.id
    WHERE (p_id_ruta IS NULL OR v.id_ruta = p_id_ruta)

    UNION ALL

    -- â”€â”€ Latest 3 incidents per route (detail type = 'incidencia') â”€â”€
    SELECT
        v.id_ruta::INT,
        v.nombre_ruta::VARCHAR,
        v.tipo_ruta::VARCHAR,
        v.color_hex::CHAR(7),
        v.total_arribos::BIGINT,
        v.puntualidad_pct::NUMERIC,
        v.retraso_promedio_min::NUMERIC,
        'incidencia'::VARCHAR                       AS d_tipo,
        i.id::INT,
        -- FIX: cast to VARCHAR so the UNION column types match
        COALESCE(p.nombre, 'Ruta completa')::VARCHAR,
        NULL::SMALLINT,
        NULL::NUMERIC,
        NULL::NUMERIC,
        NULL::TIME,
        NULL::TIME,
        i.severidad::VARCHAR,
        i.descripcion::TEXT,
        i.created_at::TIMESTAMPTZ
    FROM vw_puntualidad_ruta v
    JOIN LATERAL (
        SELECT *
        FROM   incidencias
        WHERE  id_ruta = v.id_ruta
          AND  activa  = TRUE
        ORDER  BY created_at DESC
        LIMIT  3
    ) i ON TRUE
    LEFT JOIN paradas p ON p.id = i.id_parada
    WHERE (p_id_ruta IS NULL OR v.id_ruta = p_id_ruta)

    -- FIX: Use column positions (not aliases) for ORDER BY in UNION
    ORDER BY 1, 8, 11 NULLS LAST, 18 DESC NULLS LAST;
END;
$$;

COMMENT ON FUNCTION sp_consultar_reporte_maestro_detalle(INT) IS
    'Devuelve filas maestro (ruta) + detalle (paradas e incidencias) para la vista Reports. '
    'p_id_ruta = NULL retorna todas las rutas.';