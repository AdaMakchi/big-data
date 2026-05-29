# Guide complet — Projet Big Data avec les données GE

> Plateforme distribuée d'ingestion et d'analyse des commandes et livraisons industrielles de GE
> M1 Big Data IA — École 89 — 2025-2026

Ce guide accompagne le projet **du zéro jusqu'à la soutenance**. Toutes les étapes décrites correspondent au code réellement présent dans le dépôt.

---

## Vue d'ensemble — ce qu'on a construit

GE reçoit des **commandes** et des **livraisons** industrielles de clients à travers le monde (France, Irlande, Portugal, etc.). Les données historiques 2021-2025 représentent **≈ 705 000 lignes** réparties dans deux fichiers CSV. La plateforme construit :

1. **Archive** les CSV bruts dans MinIO (Data Lake)
2. **Ingère** les lignes (commandes + livraisons) dans un cluster Cassandra 3 nœuds
3. **Pré-calcule** les retards de livraison à l'ingestion (Cassandra ne fait pas de JOIN)
4. **Simule** un flux temps réel via un producteur Faker → Cassandra
5. **Analyse** rapidement via des requêtes CQL orientées métier

Le tout est orchestré par **Docker Compose** — `docker compose up -d` lance toute l'infra.

### Schéma de flux

```
Fichiers CSV bruts (GE 2021-2025)
          │
          ├─────────────────────► MinIO (Data Lake, bucket ge-raw-data)
          │                       upload_minio.py
          │
          ▼
   scripts/ingestion.py        producer_commandes.py
   (batch historique)          (flux temps réel Faker)
          │                              │
          └──────────────┬───────────────┘
                         ▼
         Cassandra (cluster 3 nœuds, keyspace ge_supply)
         8 tables orientées requêtes
                         │
                         ▼
                    Requêtes CQL
                  + rapport PDF
```

### Stack technique

| Outil | Rôle |
|---|---|
| **Docker Compose** | Orchestre Cassandra (×3) + MinIO en conteneurs |
| **Cassandra 4.1** | Base distribuée orientée colonnes — 3 nœuds, RF=3 |
| **MinIO** | Stockage objet compatible S3 — Data Lake des CSV bruts |
| **Python 3.10+** | Parsing CSV, ingestion concurrente, simulation flux |
| **Faker** | Génération de commandes réalistes pour le temps réel |
| **fpdf2** | Génération du rapport PDF d'architecture |
| **CQL** | Langage de requête de Cassandra |

---

## Structure du dépôt

```
big data/
├── docker-compose.yml                        # Cassandra ×3 + MinIO
├── cassandra/
│   └── init.cql                              # keyspace ge_supply + 8 tables
├── scripts/
│   ├── ingestion.py                          # ingestion batch des CSV
│   ├── upload_minio.py                       # archivage Data Lake
│   └── generate_rapport.py                   # génération PDF
├── producer_commandes.py                     # simulateur temps réel (Faker)
├── Extraction commande client 2021-2025.csv  # 352 550 lignes (38 Mo)
├── Extraction livraison client 2021-2025.csv # 353 326 lignes (36 Mo)
├── rapport_architecture.pdf                  # rapport généré
├── requirements.txt
└── Guide_Projet_BigData_GE.md                # ce fichier
```

---

## Prérequis

### 1. Docker Desktop
- Télécharger : https://www.docker.com/products/docker-desktop
- Vérifier :
```powershell
docker --version
docker compose version
```

### 2. Python 3.10+
- Télécharger : https://www.python.org/downloads
- Vérifier :
```powershell
python --version
```

### 3. Dépendances Python

Le fichier `requirements.txt` actuel contient :
```
cassandra-driver==3.29.1
minio==7.2.5
```

Pour utiliser **tous** les scripts du projet, ajouter aussi :
```
faker
fpdf2
```

Installer :
```powershell
pip install -r requirements.txt
pip install faker fpdf2
```

---

## ÉTAPE 1 — Infrastructure Docker

### 1.1 Le `docker-compose.yml`

L'infra lance **3 nœuds Cassandra** (`cassandra-node1/2/3`) sur le même datacenter (`datacenter1`) plus **MinIO**. Toutes les données sont persistées via des volumes nommés.

Extrait :
```yaml
services:
  cassandra-node1:
    image: cassandra:4.1
    container_name: cassandra-node1
    environment:
      - CASSANDRA_CLUSTER_NAME=MonCluster
      - CASSANDRA_DC=datacenter1
      - CASSANDRA_RACK=rack1
      - CASSANDRA_SEEDS=cassandra-node1
    ports:
      - "9042:9042"
    volumes:
      - cassandra_data1:/var/lib/cassandra
    networks:
      - cassandra-net

  # cassandra-node2 et cassandra-node3 : même config, dépendent du healthcheck du précédent

  minio:
    image: minio/minio:latest
    container_name: minio-ge
    ports:
      - "9000:9000"     # API S3
      - "9001:9001"     # Console web
    environment:
      - MINIO_ROOT_USER=admin
      - MINIO_ROOT_PASSWORD=admin12345
    command: server /data --console-address ":9001"
```

> Les nœuds 2 et 3 démarrent uniquement après le healthcheck du précédent (`condition: service_healthy`) pour éviter les erreurs de bootstrap.

### 1.2 Lancer la stack

```powershell
docker compose up -d
docker compose ps
```

Tu dois voir 4 conteneurs **Up** : `cassandra-node1`, `cassandra-node2`, `cassandra-node3`, `minio-ge`.

> Compte **2 à 3 minutes** le temps que les 3 nœuds Cassandra se découvrent et soient tous "healthy".

### 1.3 Vérifier le cluster

```powershell
docker exec -it cassandra-node1 nodetool status
```

Tu dois voir 3 lignes `UN` (Up Normal) :
```
Datacenter: datacenter1
=======================
Status=Up/Down
|/ State=Normal/Leaving/Joining/Moving
--  Address     Load    Tokens  Owns  Host ID  Rack
UN  172.x.x.2   ...     16      ...   ...      rack1
UN  172.x.x.3   ...     16      ...   ...      rack1
UN  172.x.x.4   ...     16      ...   ...      rack1
```

---

## ÉTAPE 2 — Modélisation Cassandra

### 2.1 Le keyspace `ge_supply`

```sql
CREATE KEYSPACE IF NOT EXISTS ge_supply
WITH replication = {
  'class': 'NetworkTopologyStrategy',
  'datacenter1': 3
};
```

**Pourquoi NetworkTopologyStrategy avec RF=3 ?**
- Chaque ligne est répliquée sur les 3 nœuds → tolérance à la panne d'un nœud
- Prépare un déploiement multi-datacenter (Europe + US) sans changer le code

### 2.2 Les 8 tables — philosophie "1 table = 1 requête"

Cassandra ne fait **pas de JOIN**. La règle : on dénormalise, on duplique, on crée une table par question métier.

**Tables sources (vérité, bucketées par mois) :**

| Table | Partition key | Clustering | Usage |
|---|---|---|---|
| `commandes_by_month` | `year_month` | `date_enreg DESC, num_commande, article_id` | scan d'un mois entier de commandes |
| `livraisons_by_month` | `year_month` | `date_livr_reelle DESC, num_commande, article_id` | scan d'un mois entier de livraisons |

**Vues dénormalisées (1 table = 1 requête) :**

| Table | Partition key | Question répondue |
|---|---|---|
| `commandes_par_client` | `client_id` | Toutes les commandes d'un client |
| `commandes_par_article` | `article_id` | Toutes les commandes d'un article |
| `commandes_par_segment_mois` | `(segment, year_month)` | Volume/CA par segment et par mois |
| `commandes_par_pays_mois` | `(pays, year_month)` | Volume/CA par pays et par mois |
| `livraisons_par_commande` | `num_commande` | Livraisons d'une commande |
| `retards_par_article` | `article_id` | Analyse des retards (jointure pré-calculée) |

### 2.3 Exemple : `commandes_par_client`

```sql
CREATE TABLE commandes_par_client (
  client_id     TEXT,        -- partition key
  date_enreg    TIMESTAMP,   -- clustering (DESC)
  num_commande  INT,         -- clustering
  article_id    TEXT,        -- clustering
  quantite      INT,
  prix          DECIMAL,
  devise        TEXT,
  segment       TEXT,
  pays          TEXT,
  PRIMARY KEY (client_id, date_enreg, num_commande, article_id)
) WITH CLUSTERING ORDER BY (date_enreg DESC);
```

Toutes les commandes du même `client_id` sont **physiquement sur le même nœud**, triées par date décroissante. Une requête `WHERE client_id = ...` ne touche qu'une seule partition → latence en millisecondes même avec des millions de lignes.

### 2.4 Pourquoi le bucketing `year_month` ?

Sans bucket, une partition `pays = 'France'` contiendrait 5 ans de commandes → **wide partition** (limite pratique ≈ 100 Mo / 100 000 lignes). En partitionnant par `(pays, year_month)` on garde des partitions de taille saine (≈ 6 000 lignes/mois en moyenne).

### 2.5 Charger le schéma

```powershell
docker exec -i cassandra-node1 cqlsh < cassandra/init.cql
```

Vérifier :
```powershell
docker exec -it cassandra-node1 cqlsh -e "DESCRIBE KEYSPACE ge_supply"
```

---

## ÉTAPE 3 — Archivage MinIO (Data Lake)

`scripts/upload_minio.py` envoie les 2 CSV bruts dans le bucket `ge-raw-data`, préfixés par la date du jour (versioning).

```powershell
python scripts/upload_minio.py
```

Sortie attendue :
```
✓ Bucket 'ge-raw-data' créé.
→ Upload Extraction commande client 2021-2025.csv (38.0 Mo) → ge-raw-data/2026-05-26/...
→ Upload Extraction livraison client 2021-2025.csv (36.0 Mo) → ge-raw-data/2026-05-26/...
✅ Archivage terminé.
```

**Console web** : http://localhost:9001  (admin / admin12345)

> MinIO joue le rôle du **Data Lake** : il garde les fichiers bruts pour **traçabilité et re-traitement** en cas d'évolution du schéma. C'est la **séparation stockage / calcul**, exigence du CDC.

---

## ÉTAPE 4 — Ingestion batch des historiques

`scripts/ingestion.py` lit les 2 CSV et insère dans les 8 tables Cassandra. Particularités :

- **Détection d'encodage** : essaie `utf-8-sig`, `cp1252`, `latin-1` (les exports Excel FR varient)
- **Parsing tolérant** : dates au format `dd/mm/yyyy`, prix avec virgule décimale, lignes incomplètes ignorées
- **Insertion concurrente** : `execute_concurrent_with_args` avec `CONCURRENCY=100`, flush tous les 5 000 lignes
- **Pré-calcul des retards** : un dictionnaire `lookup_retard = {(num_commande, article_id): date_demandée}` est construit pendant l'ingestion des commandes, puis utilisé lors du traitement des livraisons pour calculer `retard_jours = réelle − demandée`

Lancer :
```powershell
python scripts/ingestion.py
```

Sortie typique :
```
→ Connexion à Cassandra ['127.0.0.1']:9042 / keyspace ge_supply

[1/2] Ingestion des commandes
    encoding détecté : cp1252
    commandes :   20000 lignes...
    ...
  ✓ commandes : 352550 lignes ingérées (xxx ignorées)

[2/2] Ingestion des livraisons (lookup retard : xxx clés)
    livraisons :   20000 lignes...
    ...
  ✓ livraisons : 353326 lignes ingérées (xxx ignorées, xxx sans commande correspondante)

✅ Ingestion terminée.
```

---

## ÉTAPE 5 — Simulation temps réel (Faker)

`producer_commandes.py` simule un **flux continu** de nouvelles commandes industrielles GE et les insère directement dans les 8 tables Cassandra (mêmes champs que l'ingestion batch).

**Caractéristiques :**
- Référentiel métier réaliste : segments (`Aviation`, `Healthcare`, `Power`, `Renewable Energy`...), activités, devises, pays
- Insère dans les **5 tables commandes**
- Pour 70 % des commandes, génère aussi une **livraison** avec retard aléatoire (-5 à +20 jours) → insère dans les **3 tables livraisons**
- Cadence aléatoire 0.5–2.5 s entre chaque commande
- Arrêt propre avec **Ctrl+C**

Lancer :
```powershell
python producer_commandes.py
```

Sortie type :
```
[00001] CMD 1745832001 | 14:23:11 | Aviation           | France         | ART-47281 x12 | 24850.50 EUR  → LIV retard=+3j
[00002] CMD 1745832002 | 14:23:13 | Healthcare         | Allemagne      | ART-19023 x 2 | 8430.00 USD
[00003] CMD 1745832003 | 14:23:15 | Renewable Energy   | Brésil         | ART-65812 x25 | 41200.75 EUR  → LIV retard=-2j
```

Paramètres ajustables en haut du fichier :
```python
INTERVALLE_MIN = 0.5     # délai mini entre 2 commandes
INTERVALLE_MAX = 2.5     # délai maxi
PROBA_LIVRAISON = 0.7    # part des commandes livrées immédiatement
```

> Ce script couvre la dimension **Velocity** des 5V : ingestion en continu d'événements horodatés.

---

## ÉTAPE 6 — Requêtes CQL d'analyse

Ouvrir la console :
```powershell
docker exec -it cassandra-node1 cqlsh
```

```sql
USE ge_supply;

-- Les 10 dernières commandes d'un client
SELECT date_enreg, num_commande, article_id, quantite, prix, devise
FROM commandes_par_client
WHERE client_id = 'C10379'
LIMIT 10;

-- Toutes les commandes d'un article sur une période
SELECT date_enreg, client_id, quantite, prix
FROM commandes_par_article
WHERE article_id = 'ART-12345'
  AND date_enreg >= '2024-01-01'
  AND date_enreg <  '2024-07-01';

-- Volume mensuel pour un segment stratégique
SELECT date_enreg, num_commande, quantite, prix
FROM commandes_par_segment_mois
WHERE segment = 'Aviation' AND year_month = '2024-03';

-- Activité d'un pays sur un mois
SELECT date_enreg, num_commande, client_id, prix
FROM commandes_par_pays_mois
WHERE pays = 'France' AND year_month = '2024-03';

-- Retards de livraison d'un article (du plus récent au plus ancien)
SELECT date_livr_dem, num_commande, retard_jours, quantite
FROM retards_par_article
WHERE article_id = 'ART-12345';

-- Toutes les livraisons d'une commande
SELECT article_id, date_livr_reelle, quantite, prix
FROM livraisons_par_commande
WHERE num_commande = 1234567;
```

> **Règle d'or Cassandra** : tu ne peux filtrer **que** sur la partition key et la clustering key. Un `WHERE pays = ...` sur une table qui n'a pas `pays` en PK plantera (ou demandera un `ALLOW FILTERING`, à proscrire).

---

## ÉTAPE 7 — Rapport PDF

`scripts/generate_rapport.py` produit `rapport_architecture.pdf` (8 sections : contexte, architecture, composants, modélisation, justifications, 5V + CAP, limites, conclusion).

```powershell
python scripts/generate_rapport.py
```

Le PDF contient déjà tout ce qu'il faut pour la soutenance : schéma de flux, justifications des choix (Cassandra AP, dénormalisation, bucketing temporel, MinIO), analyse 5V, théorème CAP, RGPD, évolutions possibles.

---

## ÉTAPE 8 — Analyse Big Data

### 8.1 Les 5V appliqués au projet GE

| V | Application |
|---|---|
| **Volume** | 705 000 lignes historiques sur 5 ans, scalable à plusieurs millions |
| **Velocity** | Ingestion en flux continu via `producer_commandes.py` (Faker) |
| **Variety** | CSV structurés en base, MinIO accepte aussi JSON, parquet, scans de bons de commande |
| **Veracity** | Validation à l'ingestion (dates parseables, num entier, prix décimal), lignes incomplètes tracées |
| **Value** | Prévision de demande par article/segment/pays, détection des retards |

### 8.2 Théorème CAP — Cassandra est **AP**

Un système distribué ne peut garantir que 2 propriétés sur 3 :
- **C**onsistency — tous les nœuds renvoient la même donnée à un instant *t*
- **A**vailability — chaque requête reçoit une réponse, même en cas de panne
- **P**artition tolerance — le système fonctionne malgré une coupure réseau

Cassandra privilégie **AP** : il accepte une cohérence "éventuelle" (les nœuds convergent en quelques ms) pour rester disponible. Pour GE c'est le bon choix : on veut **enregistrer la commande coûte que coûte**, même si un nœud est temporairement injoignable.

### 8.3 RGPD

- Les `client_id` sont des codes anonymes (`C10379`) — pas de noms ni coordonnées
- En production : chiffrement au repos (TDE de Cassandra) + TLS en transit
- MinIO supporte le chiffrement côté serveur et la gestion fine des droits par bucket

---

## ÉTAPE 9 — Dépôt GitHub et soutenance

### 9.1 Commits propres

```
feat: docker-compose cluster Cassandra 3 noeuds + MinIO
feat: schema Cassandra ge_supply orienté requêtes (8 tables)
feat: ingestion batch des CSV historiques avec pré-calcul des retards
feat: archivage Data Lake MinIO avec versioning daté
feat: producteur temps réel Faker pour simulation flux
docs: rapport architecture PDF + guide complet
```

### 9.2 Plan de soutenance (12 min)

1. **Problème** (2 min) — GE, 705 k lignes, besoin scalable
2. **Démo** (5 min) — `docker compose up`, `nodetool status`, ingestion, producteur live, requêtes CQL
3. **Choix techniques** (3 min) — Cassandra AP, dénormalisation, bucketing year_month, MinIO Data Lake
4. **Analyse critique** (2 min) — limites (pas de Kafka/Spark), évolutions multi-DC

---

## Checklist finale

- [x] Docker Compose lance 3 nœuds Cassandra + MinIO
- [x] Volumes persistants (`cassandra_data1/2/3`, `minio_data`)
- [x] Keyspace `ge_supply` + 8 tables (NetworkTopologyStrategy RF=3)
- [x] Partition/clustering keys justifiées
- [x] Données réelles GE (705 k lignes 2021-2025)
- [x] Ingestion batch concurrente (`scripts/ingestion.py`)
- [x] Pré-calcul des retards à l'ingestion
- [x] Archivage Data Lake (`scripts/upload_minio.py`)
- [x] Simulation temps réel Faker (`producer_commandes.py`)
- [x] Requêtes CQL d'exemple
- [x] Rapport PDF auto-généré (`scripts/generate_rapport.py`)
- [ ] Dépôt GitHub propre avec README
- [ ] Plan de soutenance répété

---

## Évolutions possibles (à mentionner en soutenance)

- **Kafka** entre producteur et Cassandra → découplage, multiples consommateurs (analytics, alerting, ML)
- **Spark + spark-cassandra-connector** pour les agrégations lourdes sur l'ensemble du dataset
- **Multi-datacenter** Europe/US avec `NetworkTopologyStrategy` adaptée géographiquement
- **Dashboard** Grafana/Metabase/Superset connecté à Cassandra
- **Monitoring** Prometheus + JMX exporters (latences, compaction, heap)

---

*Plateforme GE — Adam Marrakchi — M1 Big Data IA, École 89, 2025-2026.*
