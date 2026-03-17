-- Script para corregir las tablas de agenda
-- Elimina las tablas si existen para que se puedan recrear correctamente

DROP TABLE IF EXISTS agenda_events;
DROP TABLE IF EXISTS agenda_sessions;
DROP TABLE IF EXISTS agenda_schedules;
DROP TABLE IF EXISTS agenda_session_types;
DROP TABLE IF EXISTS agenda_event_types;

-- Las tablas se crearán automáticamente cuando se ejecuten los endpoints correspondientes


