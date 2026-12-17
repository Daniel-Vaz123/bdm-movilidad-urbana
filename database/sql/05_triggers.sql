-- =============================================================
-- BDM-1301 Movilidad Urbana — Triggers
-- Engine : PostgreSQL 16
-- File   : 05_triggers.sql
-- Order  : 6
--
-- PostgreSQL triggers require two objects:
--   1. A FUNCTION returning TRIGGER (the trigger body)
--   2. A CREATE TRIGGER statement that binds it to a table
--
-- SQL Server equivalent: single CREATE OR ALTER TRIGGER block
-- (shown in comments for each trigger).
-- =============================================================


-- =============================================================
-- ── AUDIT TRIGGERS ON incidencias ───────────────────────────
-- =============================================================

-- ─────────────────────────────────────────────────────────────
-- trg_audit_incidencias_insert
--
-- Fires AFTER INSERT on incidencias.
-- Writes one row to bitacora_incidencias with operacion='INSERT'.
--
-- SQL Server equivalent:
-- CREATE OR ALTER TRIGGER trg_audit_incidencias_insert
-- ON dbo.incidencias AFTER INSERT AS
-- BEGIN
--     SET NOCOUNT ON;
--     INSERT INTO dbo.bitacora_incidencias
--         (operacion, fecha_hora, usuario_bd, id_incidencia, id_ruta,
--          descripcion_antes, descripcion_despues)
--     SELECT 'INSERT', SYSDATETIMEOFFSET(), SYSTEM_USER,
--            i.id, i.id_ruta, NULL, i.descripcion
--     FROM   inserted i;
-- END;
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION _fn_trg_audit_incidencias_insert()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO bitacora_incidencias (
        operacion,
        fecha_hora,
        usuario_bd,
        id_incidencia,
        id_ruta,
        descripcion_antes,
        descripcion_despues
    ) VALUES (
        'INSERT',
        NOW(),
        CURRENT_USER,
        NEW.id,
        NEW.id_ruta,
        NULL,
        NEW.descripcion
    );
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_audit_incidencias_insert ON incidencias;
CREATE TRIGGER trg_audit_incidencias_insert
    AFTER INSERT ON incidencias
    FOR EACH ROW
    EXECUTE FUNCTION _fn_trg_audit_incidencias_insert();

COMMENT ON TRIGGER trg_audit_incidencias_insert ON incidencias IS
    'Registra cada INSERT en incidencias dentro de bitacora_incidencias.';


-- ─────────────────────────────────────────────────────────────
-- trg_audit_incidencias_update
--
-- Fires AFTER UPDATE on incidencias.
-- Captures OLD.descripcion and NEW.descripcion.
--
-- SQL Server equivalent:
-- CREATE OR ALTER TRIGGER trg_audit_incidencias_update
-- ON dbo.incidencias AFTER UPDATE AS
-- BEGIN
--     SET NOCOUNT ON;
--     INSERT INTO dbo.bitacora_incidencias
--         (operacion, fecha_hora, usuario_bd, id_incidencia, id_ruta,
--          descripcion_antes, descripcion_despues)
--     SELECT 'UPDATE', SYSDATETIMEOFFSET(), SYSTEM_USER,
--            d.id, d.id_ruta, d.descripcion, i.descripcion
--     FROM   deleted d JOIN inserted i ON d.id = i.id;
-- END;
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION _fn_trg_audit_incidencias_update()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO bitacora_incidencias (
        operacion,
        fecha_hora,
        usuario_bd,
        id_incidencia,
        id_ruta,
        descripcion_antes,
        descripcion_despues
    ) VALUES (
        'UPDATE',
        NOW(),
        CURRENT_USER,
        NEW.id,
        NEW.id_ruta,
        OLD.descripcion,
        NEW.descripcion
    );
    -- Also update updated_at automatically
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_audit_incidencias_update ON incidencias;
CREATE TRIGGER trg_audit_incidencias_update
    BEFORE UPDATE ON incidencias
    FOR EACH ROW
    EXECUTE FUNCTION _fn_trg_audit_incidencias_update();

COMMENT ON TRIGGER trg_audit_incidencias_update ON incidencias IS
    'Registra cada UPDATE en incidencias, capturando descripción antes/después.';


-- =============================================================
-- ── VALIDATION TRIGGERS ON registros_arribo ─────────────────
-- =============================================================

-- ─────────────────────────────────────────────────────────────
-- trg_validate_arribo_aforo
--
-- Fires BEFORE INSERT on registros_arribo.
-- Rejects rows where aforo > paradas.capacidad_maxima.
--
-- SQL Server equivalent:
-- CREATE OR ALTER TRIGGER trg_validate_arribo_aforo
-- ON dbo.registros_arribo INSTEAD OF INSERT AS
-- BEGIN
--     IF EXISTS (
--         SELECT 1 FROM inserted i
--         JOIN dbo.paradas p ON p.id = i.id_parada
--         WHERE i.aforo > p.capacidad_maxima
--     )
--     BEGIN
--         RAISERROR('Aforo supera la capacidad máxima de la parada.', 16, 1);
--         ROLLBACK TRANSACTION; RETURN;
--     END
--     INSERT INTO dbo.registros_arribo (...) SELECT ... FROM inserted;
-- END;
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION _fn_trg_validate_arribo_aforo()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_capacidad INT;
BEGIN
    SELECT capacidad_maxima
      INTO v_capacidad
      FROM paradas
     WHERE id = NEW.id_parada;

    IF v_capacidad IS NOT NULL AND NEW.aforo > v_capacidad THEN
        RAISE EXCEPTION
            'CONSTRAINT VIOLATION: aforo=% supera capacidad_maxima=% para parada %.',
            NEW.aforo, v_capacidad, NEW.id_parada
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validate_arribo_aforo ON registros_arribo;
CREATE TRIGGER trg_validate_arribo_aforo
    BEFORE INSERT ON registros_arribo
    FOR EACH ROW
    EXECUTE FUNCTION _fn_trg_validate_arribo_aforo();

COMMENT ON TRIGGER trg_validate_arribo_aforo ON registros_arribo IS
    'Rechaza inserciones donde aforo > paradas.capacidad_maxima.';


-- ─────────────────────────────────────────────────────────────
-- trg_validate_arribo_fecha
--
-- Fires BEFORE INSERT on registros_arribo.
-- Rejects rows where fecha_hora_real_arribo > NOW() + 24 h.
--
-- SQL Server equivalent:
-- CREATE OR ALTER TRIGGER trg_validate_arribo_fecha
-- ON dbo.registros_arribo INSTEAD OF INSERT AS
-- BEGIN
--     IF EXISTS (
--         SELECT 1 FROM inserted
--         WHERE fecha_hora_real_arribo > DATEADD(HOUR, 24, SYSDATETIMEOFFSET())
--     )
--     BEGIN
--         RAISERROR('fecha_hora_real_arribo está más de 24 h en el futuro.', 16, 1);
--         ROLLBACK TRANSACTION; RETURN;
--     END
--     INSERT INTO dbo.registros_arribo (...) SELECT ... FROM inserted;
-- END;
-- ─────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION _fn_trg_validate_arribo_fecha()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.fecha_hora_real_arribo IS NOT NULL
       AND NEW.fecha_hora_real_arribo > NOW() + INTERVAL '24 hours' THEN
        RAISE EXCEPTION
            'CONSTRAINT VIOLATION: fecha_hora_real_arribo=% está más de 24 h en el futuro.',
            NEW.fecha_hora_real_arribo
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_validate_arribo_fecha ON registros_arribo;
CREATE TRIGGER trg_validate_arribo_fecha
    BEFORE INSERT ON registros_arribo
    FOR EACH ROW
    EXECUTE FUNCTION _fn_trg_validate_arribo_fecha();

COMMENT ON TRIGGER trg_validate_arribo_fecha ON registros_arribo IS
    'Rechaza inserciones donde fecha_hora_real_arribo está más de 24 h en el futuro.';
