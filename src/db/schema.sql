-- Schéma de la base du réseau HTB.
-- Horodatages au format ISO 'YYYY-MM-DD HH:MM:SS', heure locale du fichier source.

PRAGMA foreign_keys = ON;

-- Postes électriques (feuille postes).
CREATE TABLE IF NOT EXISTS stations (
    name       TEXT PRIMARY KEY,
    latitude   REAL,
    longitude  REAL
);

-- Lignes HTB (feuille lignes). Le nom 'PosteA-PosteB_X' est découpé en extrémités et circuit.
CREATE TABLE IF NOT EXISTS lines (
    name       TEXT PRIMARY KEY,
    station_a  TEXT NOT NULL REFERENCES stations(name),
    station_b  TEXT NOT NULL REFERENCES stations(name),
    circuit    TEXT                      -- 'A', 'B' ou NULL si circuit unique
);

-- Disponibilité horaire des lignes (feuilles lignes_dispo_histo et lignes_dispo_prev),
-- en format long. available : 1 = sous tension, 0 = indisponible (consignée).
CREATE TABLE IF NOT EXISTS line_availability (
    timestamp  TEXT    NOT NULL,
    line       TEXT    NOT NULL REFERENCES lines(name),
    source     TEXT    NOT NULL CHECK (source IN ('histo', 'prev')),
    available  INTEGER NOT NULL CHECK (available IN (0, 1)),
    PRIMARY KEY (line, timestamp, source)
);
CREATE INDEX IF NOT EXISTS idx_availability_time ON line_availability (timestamp, source);

-- Transits horaires sur les lignes (feuille lignes_puissance_histo).
CREATE TABLE IF NOT EXISTS line_power (
    timestamp  TEXT NOT NULL,
    line       TEXT NOT NULL REFERENCES lines(name),
    power_mw   REAL,
    PRIMARY KEY (line, timestamp)
);
CREATE INDEX IF NOT EXISTS idx_power_time ON line_power (timestamp);

-- Travaux prévisionnels (feuille evenements_prev).
CREATE TABLE IF NOT EXISTS outage_events (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    line          TEXT NOT NULL REFERENCES lines(name),
    outage_begin  TEXT NOT NULL,
    outage_end    TEXT NOT NULL,
    duration_h    REAL,
    CHECK (outage_end >= outage_begin)
);
CREATE INDEX IF NOT EXISTS idx_events_period ON outage_events (outage_begin, outage_end);

-- Contraintes textuelles d'une ligne consignée (feuille contraintes_texte).
CREATE TABLE IF NOT EXISTS line_constraints (
    line    TEXT    NOT NULL REFERENCES lines(name),
    number  INTEGER NOT NULL,
    text    TEXT    NOT NULL,
    PRIMARY KEY (line, number)
);

-- Consommation hebdomadaire des postes, pointe du soir (feuille contrainte_postes_antenne).
CREATE TABLE IF NOT EXISTS station_load (
    station  TEXT    NOT NULL REFERENCES stations(name),
    week     INTEGER NOT NULL CHECK (week BETWEEN 1 AND 53),
    load_mw  REAL,
    PRIMARY KEY (station, week)
);

-- Capacité de reprise N-2 d'un poste, par saison (feuille contrainte_postes_antenne).
CREATE TABLE IF NOT EXISTS station_backup_limit (
    station   TEXT NOT NULL REFERENCES stations(name),
    season    TEXT NOT NULL CHECK (season IN ('hiver', 'ete')),
    limit_mw  REAL,
    PRIMARY KEY (station, season)
);
