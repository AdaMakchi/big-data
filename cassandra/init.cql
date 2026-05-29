-- ============================================================
-- Projet Big Data GE — Schéma Cassandra
-- Cluster : 3 nœuds, datacenter1 (cf. docker-compose.yml)
-- ============================================================

CREATE KEYSPACE IF NOT EXISTS ge_supply
WITH replication = {
  'class': 'NetworkTopologyStrategy',
  'datacenter1': 3
};

USE ge_supply;

-- ============================================================
-- 1) TABLES SOURCES (vérité, bucketées par mois)
-- ============================================================

-- Une partition = un mois de commandes
-- Évite les wide partitions et permet le scan par période
CREATE TABLE IF NOT EXISTS commandes_by_month (
  year_month       TEXT,           -- ex: '2024-03'
  date_enreg       TIMESTAMP,
  num_commande     INT,
  article_id       TEXT,
  client_id        TEXT,
  quantite         INT,
  date_livr_dem    DATE,
  activite_client  TEXT,
  activite_article TEXT,
  segment          TEXT,
  type_activite    TEXT,
  pays             TEXT,
  prix             DECIMAL,
  devise           TEXT,
  PRIMARY KEY (year_month, date_enreg, num_commande, article_id)
) WITH CLUSTERING ORDER BY (date_enreg DESC);

CREATE TABLE IF NOT EXISTS livraisons_by_month (
  year_month       TEXT,
  date_livr_reelle TIMESTAMP,
  num_commande     INT,
  article_id       TEXT,
  client_id        TEXT,
  quantite         INT,
  segment          TEXT,
  pays             TEXT,
  prix             DECIMAL,
  devise           TEXT,
  PRIMARY KEY (year_month, date_livr_reelle, num_commande, article_id)
) WITH CLUSTERING ORDER BY (date_livr_reelle DESC);

-- ============================================================
-- 2) VUES ORIENTÉES REQUÊTES (dénormalisation assumée)
-- ============================================================

-- Q : toutes les commandes d'un client, triées par date
CREATE TABLE IF NOT EXISTS commandes_par_client (
  client_id     TEXT,
  date_enreg    TIMESTAMP,
  num_commande  INT,
  article_id    TEXT,
  quantite      INT,
  prix          DECIMAL,
  devise        TEXT,
  segment       TEXT,
  pays          TEXT,
  PRIMARY KEY (client_id, date_enreg, num_commande, article_id)
) WITH CLUSTERING ORDER BY (date_enreg DESC);

-- Q : toutes les commandes d'un article, triées par date
CREATE TABLE IF NOT EXISTS commandes_par_article (
  article_id    TEXT,
  date_enreg    TIMESTAMP,
  num_commande  INT,
  client_id     TEXT,
  quantite      INT,
  prix          DECIMAL,
  devise        TEXT,
  segment       TEXT,
  pays          TEXT,
  PRIMARY KEY (article_id, date_enreg, num_commande, client_id)
) WITH CLUSTERING ORDER BY (date_enreg DESC);

-- Q : volume / CA par segment stratégique et par mois
CREATE TABLE IF NOT EXISTS commandes_par_segment_mois (
  segment       TEXT,
  year_month    TEXT,
  date_enreg    TIMESTAMP,
  num_commande  INT,
  article_id    TEXT,
  client_id     TEXT,
  quantite      INT,
  prix          DECIMAL,
  PRIMARY KEY ((segment, year_month), date_enreg, num_commande, article_id)
) WITH CLUSTERING ORDER BY (date_enreg DESC);

-- Q : volume / CA par pays et par mois
CREATE TABLE IF NOT EXISTS commandes_par_pays_mois (
  pays          TEXT,
  year_month    TEXT,
  date_enreg    TIMESTAMP,
  num_commande  INT,
  article_id    TEXT,
  client_id     TEXT,
  quantite      INT,
  prix          DECIMAL,
  PRIMARY KEY ((pays, year_month), date_enreg, num_commande, article_id)
) WITH CLUSTERING ORDER BY (date_enreg DESC);

-- Q : retrouver les livraisons d'une commande donnée
CREATE TABLE IF NOT EXISTS livraisons_par_commande (
  num_commande     INT,
  article_id       TEXT,
  date_livr_reelle TIMESTAMP,
  client_id        TEXT,
  quantite         INT,
  prix             DECIMAL,
  PRIMARY KEY (num_commande, article_id, date_livr_reelle)
);

-- Q : analyse des retards par article (jointure pré-calculée à l'ingestion)
CREATE TABLE IF NOT EXISTS retards_par_article (
  article_id        TEXT,
  date_livr_dem     DATE,
  num_commande      INT,
  client_id         TEXT,
  date_livr_reelle  DATE,
  retard_jours      INT,        -- (réelle - demandée) ; négatif = en avance
  quantite          INT,
  PRIMARY KEY (article_id, date_livr_dem, num_commande)
) WITH CLUSTERING ORDER BY (date_livr_dem DESC);
