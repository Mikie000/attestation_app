-- Схема БД подсистемы аттестации специалистов (по модели IDEF1X)
CREATE TABLE department (
    dep_id      INTEGER PRIMARY KEY,
    dep_name    VARCHAR(100) NOT NULL,
    dep_head    VARCHAR(100)
);
CREATE TABLE position (
    pos_id           INTEGER PRIMARY KEY,
    pos_name         VARCHAR(100) NOT NULL,
    dep_id           INTEGER NOT NULL REFERENCES department(dep_id),
    pos_requirements TEXT
);
CREATE TABLE specialist (
    sp_id         INTEGER PRIMARY KEY,
    sp_fullname   VARCHAR(150) NOT NULL,
    sp_hire_date  DATE,
    sp_experience SMALLINT,
    pos_id        INTEGER NOT NULL REFERENCES position(pos_id)
);
CREATE TABLE criterion (
    cr_id     INTEGER PRIMARY KEY,
    cr_name   VARCHAR(150) NOT NULL,
    cr_scale  VARCHAR(50) DEFAULT '1–5',
    cr_weight NUMERIC(3,2) NOT NULL CHECK (cr_weight > 0),
    pos_id    INTEGER NOT NULL REFERENCES position(pos_id)
);
CREATE TABLE commission (
    com_id        INTEGER PRIMARY KEY,
    com_chairman  VARCHAR(150) NOT NULL,
    com_secretary VARCHAR(150) NOT NULL,
    com_date      DATE NOT NULL
);
CREATE TABLE attestation (
    at_id     BIGSERIAL PRIMARY KEY,
    at_date   DATE NOT NULL,
    at_type   SMALLINT NOT NULL CHECK (at_type BETWEEN 1 AND 3),  -- 1 плановая, 2 внеочередная, 3 повторная
    at_status SMALLINT NOT NULL DEFAULT 1,                         -- 1 запланирована, 2 проводится, 3 завершена
    com_id    INTEGER NOT NULL REFERENCES commission(com_id)
);
CREATE TABLE att_sheet (
    at_id       BIGINT  REFERENCES attestation(at_id),
    sp_id       INTEGER REFERENCES specialist(sp_id),
    sh_date     DATE,
    sh_admitted BOOLEAN DEFAULT FALSE,
    sh_total    NUMERIC(5,2),
    PRIMARY KEY (at_id, sp_id)
);
CREATE TABLE assessment (
    at_id    BIGINT,
    sp_id    INTEGER,
    cr_id    INTEGER REFERENCES criterion(cr_id),
    as_score NUMERIC(4,1) CHECK (as_score BETWEEN 1 AND 5),
    as_note  VARCHAR(255),
    PRIMARY KEY (at_id, sp_id, cr_id),
    FOREIGN KEY (at_id, sp_id) REFERENCES att_sheet(at_id, sp_id)
);
CREATE TABLE decision (
    dc_id             CHAR(16) PRIMARY KEY,          -- регистрационный номер (раздел 1.10)
    at_id             BIGINT  NOT NULL,
    sp_id             INTEGER NOT NULL,
    dc_type           SMALLINT NOT NULL CHECK (dc_type BETWEEN 1 AND 3),
    dc_date           DATE NOT NULL,
    dc_qualification  VARCHAR(100),
    dc_valid_until    DATE,
    dc_program        VARCHAR(150),
    dc_reason         VARCHAR(255),
    dc_recommendation VARCHAR(255),
    FOREIGN KEY (at_id, sp_id) REFERENCES att_sheet(at_id, sp_id)
);
