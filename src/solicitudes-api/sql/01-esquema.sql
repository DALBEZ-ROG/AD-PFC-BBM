CREATE TABLE periodo (
    codigo VARCHAR(20) PRIMARY KEY
);

CREATE TABLE docente (
    correo VARCHAR(120) PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL
);

CREATE SEQUENCE solicitud_numero;

CREATE TABLE solicitud (
    id                  VARCHAR(12) PRIMARY KEY,
    periodo             VARCHAR(20)  NOT NULL REFERENCES periodo (codigo),
    titulo              VARCHAR(250) NOT NULL,
    estudiante_nombre   VARCHAR(120) NOT NULL,
    estudiante_correo   VARCHAR(120) NOT NULL,
    tutor_correo        VARCHAR(120) NOT NULL REFERENCES docente (correo),
    estado              VARCHAR(25)  NOT NULL DEFAULT 'ENVIADA',
    informe_cargado     BOOLEAN      NOT NULL DEFAULT FALSE,
    fecha_registro      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    fecha_actualizacion TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX solicitud_periodo_estado ON solicitud (periodo, estado);

CREATE TABLE reporte_urkund (
    solicitud_id   VARCHAR(12) PRIMARY KEY REFERENCES solicitud (id),
    porcentaje     NUMERIC(5, 2) NOT NULL CHECK (porcentaje BETWEEN 0 AND 100),
    nombre_archivo VARCHAR(255)  NOT NULL,
    archivo        BYTEA         NOT NULL,
    registrado_por VARCHAR(120)  NOT NULL,
    fecha_registro TIMESTAMPTZ   NOT NULL DEFAULT now()
);

INSERT INTO periodo (codigo) VALUES ('SPA-2026-2027');

INSERT INTO docente (correo, nombre) VALUES
    ('candrade@uteq.edu.ec', 'Carlos Andrade Ruiz'),
    ('mparedes@uteq.edu.ec', 'María José Paredes León');
