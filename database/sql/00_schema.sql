-- =============================================================
-- BDM-1301 Movilidad Urbana — Schema DDL
-- Engine : PostgreSQL 16
-- File   : 00_schema.sql
-- Order  : 1 (runs before all other init scripts)
--
-- SQL Server / Azure SQL equivalents are noted inline where
-- the syntax differs meaningfully.
-- =============================================================

-- Ensure the script is re-runnable in development
-- (DROP only if the full schema needs to be rebuilt)
-- DO NOT uncomment in production without a data backup.
-- DROP SCHEMA IF EXISTS public CASCADE;

-- ─────────────────────────────────────────────────────────────
-- 1. rutas
--    One row per transit line/route.
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS rutas (
    id          SERIAL          PRIMARY KEY,
    -- SQL Server: id INT IDENTITY(1,1) PRIMARY KEY
    nombre      VARCHAR(100)    NOT NULL,
    tipo        VARCHAR(50)     NOT NULL
                CHECK (tipo IN ('Metro','Metrobús','Cablebús','Troncal','RTP','Trolebús')),
    color_hex   CHAR(7)         NOT NULL
                CHECK (color_hex ~ '^#[0-9A-Fa-f]{6}$'),
    activa      BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
    -- SQL Server: created_at DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
);

COMMENT ON TABLE  rutas IS 'Líneas o rutas del sistema de transporte público de la ZMVM.';
COMMENT ON COLUMN rutas.tipo      IS 'Tipo de transporte: Metro, Metrobús, Cablebús, Troncal, RTP o Trolebús.';
COMMENT ON COLUMN rutas.color_hex IS 'Color oficial de la línea en hexadecimal (#RRGGBB).';

-- ─────────────────────────────────────────────────────────────
-- 2. paradas
--    Physical boarding/alighting points with geo-coordinates.
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS paradas (
    id               SERIAL          PRIMARY KEY,
    id_ruta          INT             NOT NULL REFERENCES rutas(id) ON DELETE CASCADE,
    nombre           VARCHAR(100)    NOT NULL,
    orden_en_ruta    SMALLINT        NOT NULL CHECK (orden_en_ruta > 0),
    latitud          NUMERIC(9,6)    NOT NULL
                     CHECK (latitud  BETWEEN 18.0 AND 21.0),   -- ZMVM bounding box
    longitud         NUMERIC(9,6)    NOT NULL
                     CHECK (longitud BETWEEN -100.5 AND -97.5),
    capacidad_maxima INT             NOT NULL DEFAULT 500 CHECK (capacidad_maxima > 0),
    activa           BOOLEAN         NOT NULL DEFAULT TRUE
);

COMMENT ON TABLE  paradas IS 'Estaciones o paradas físicas de cada ruta.';
COMMENT ON COLUMN paradas.orden_en_ruta    IS 'Posición ordinal de la parada dentro de su ruta (1 = inicio).';
COMMENT ON COLUMN paradas.capacidad_maxima IS 'Aforo máximo permitido por servicio en esta parada.';

-- ─────────────────────────────────────────────────────────────
-- 3. horarios
--    Planned departure/arrival times per stop per route.
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS horarios (
    id                      SERIAL      PRIMARY KEY,
    id_parada               INT         NOT NULL REFERENCES paradas(id) ON DELETE CASCADE,
    id_ruta                 INT         NOT NULL REFERENCES rutas(id)   ON DELETE CASCADE,
    hora_programada_arribo  TIME        NOT NULL,
    hora_programada_salida  TIME        NOT NULL,
    dias_operacion          VARCHAR(20) NOT NULL DEFAULT 'L-D'
                            CHECK (dias_operacion IN ('L-D','L-V','L-S','S-D')),
    CONSTRAINT ck_horario_salida_despues_arribo
        CHECK (hora_programada_salida >= hora_programada_arribo)
);

COMMENT ON TABLE  horarios IS 'Horarios programados de arribo y salida por parada.';
COMMENT ON COLUMN horarios.dias_operacion IS 'L-D = Lunes a Domingo, L-V = Lunes a Viernes, etc.';

-- ─────────────────────────────────────────────────────────────
-- 4. registros_arribo
--    Actual arrival/departure log with computed delay.
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS registros_arribo (
    id                      SERIAL          PRIMARY KEY,
    id_parada               INT             NOT NULL REFERENCES paradas(id),
    id_ruta                 INT             NOT NULL REFERENCES rutas(id),
    fecha_hora_programada   TIMESTAMPTZ     NOT NULL,
    fecha_hora_real_arribo  TIMESTAMPTZ,    -- NULL = pendiente / no registrado
    fecha_hora_real_salida  TIMESTAMPTZ,
    aforo                   INT             NOT NULL DEFAULT 0
                            CHECK (aforo >= 0),
    -- Computed column: minutes of delay (positive = late, negative = early)
    -- PostgreSQL 12+ GENERATED ALWAYS AS STORED
    retraso_min             NUMERIC(8,2)    GENERATED ALWAYS AS (
        CASE
            WHEN fecha_hora_real_arribo IS NOT NULL
            THEN EXTRACT(EPOCH FROM (fecha_hora_real_arribo - fecha_hora_programada)) / 60.0
            ELSE NULL
        END
    ) STORED
    -- SQL Server equivalent (computed column):
    -- retraso_min AS (
    --     CASE WHEN fecha_hora_real_arribo IS NOT NULL
    --          THEN DATEDIFF(SECOND, fecha_hora_programada, fecha_hora_real_arribo) / 60.0
    --          ELSE NULL END
    -- ) PERSISTED
);

COMMENT ON TABLE  registros_arribo IS 'Registro real de cada arribo/salida de una unidad en una parada.';
COMMENT ON COLUMN registros_arribo.retraso_min IS
    'Columna computada persistida. Minutos de retraso (positivo = tarde, negativo = adelantado).';

-- ─────────────────────────────────────────────────────────────
-- 5. incidencias
--    Service disruption events.
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS incidencias (
    id           SERIAL          PRIMARY KEY,
    id_ruta      INT             NOT NULL REFERENCES rutas(id),
    id_parada    INT             REFERENCES paradas(id),   -- nullable (can affect whole route)
    tipo         VARCHAR(50)     NOT NULL,
    descripcion  TEXT,
    severidad    VARCHAR(20)     NOT NULL
                 CHECK (severidad IN ('baja','media','alta','critica')),
    activa       BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  incidencias IS 'Eventos de incidencia o interrupción del servicio.';
COMMENT ON COLUMN incidencias.activa IS 'FALSE = soft-deleted (no se muestra en UI pero se conserva para auditoría).';

-- ─────────────────────────────────────────────────────────────
-- 6. resumenes_diarios
--    ETL output: one aggregated row per route per day.
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS resumenes_diarios (
    id                  SERIAL          PRIMARY KEY,
    id_ruta             INT             NOT NULL REFERENCES rutas(id),
    fecha               DATE            NOT NULL,
    total_arribos       INT             NOT NULL DEFAULT 0 CHECK (total_arribos >= 0),
    puntualidad_pct     NUMERIC(5,2),   -- 0.00 – 100.00
    retraso_promedio    NUMERIC(8,2),   -- minutes
    demanda_total       INT             NOT NULL DEFAULT 0 CHECK (demanda_total >= 0),
    generado_en         TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_resumen_ruta_fecha UNIQUE (id_ruta, fecha)
);

COMMENT ON TABLE resumenes_diarios IS 'Resumen diario por ruta generado por el pipeline ETL.';

-- ─────────────────────────────────────────────────────────────
-- 7. bitacora_incidencias
--    Audit log populated exclusively by triggers.
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS bitacora_incidencias (
    id                   SERIAL          PRIMARY KEY,
    operacion            VARCHAR(10)     NOT NULL CHECK (operacion IN ('INSERT','UPDATE','DELETE')),
    fecha_hora           TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    usuario_bd           VARCHAR(100)    NOT NULL DEFAULT CURRENT_USER,
    id_incidencia        INT             NOT NULL,
    id_ruta              INT,
    descripcion_antes    TEXT,
    descripcion_despues  TEXT
);

COMMENT ON TABLE  bitacora_incidencias IS 'Tabla de auditoría poblada por triggers sobre incidencias.';
COMMENT ON COLUMN bitacora_incidencias.operacion IS 'INSERT, UPDATE o DELETE.';
