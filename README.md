# Big Data Project – Cassandra, Docker & MinIO

## Description

Ce projet a pour objectif de concevoir et mettre en œuvre une plateforme Big Data distribuée permettant de gérer des données de commandes et de livraisons dans un environnement industriel.

L’architecture repose principalement sur :

* Apache Cassandra pour le stockage distribué,
* Docker et Docker Compose pour la conteneurisation,
* MinIO pour le stockage objet compatible S3,
* Python pour l’ingestion et la génération des données.

Le projet combine :

* ingestion batch à partir de fichiers CSV historiques,
* génération de données temps réel via un producteur Python,
* stockage distribué dans un cluster Cassandra,
* archivage des données avec MinIO.

---

# Architecture du projet

Le système est composé des éléments suivants :

* un cluster Cassandra à 3 nœuds,
* un service MinIO,
* des scripts Python d’ingestion et de streaming,
* des fichiers CSV contenant les données historiques.

Flux général :

```text
CSV historiques + Producteur Python
                ↓
        Scripts d’ingestion
                ↓
        Cluster Cassandra
                ↓
      Requêtes et analyses
                ↓
             MinIO
```

---

# Technologies utilisées

| Technologie    | Rôle                             |
| -------------- | -------------------------------- |
| Python         | Scripts d’ingestion et streaming |
| Cassandra      | Base de données distribuée       |
| Docker         | Conteneurisation                 |
| Docker Compose | Orchestration                    |
| MinIO          | Stockage objet                   |
| Faker          | Génération de données            |

---

# Structure du projet

```text
big-data/
│
├── cassandra/
│   └── init.cql
│
├── scripts/
│   ├── ingestion.py
│   └── upload_minio.py
│
├── producer_commandes.py
├── docker-compose.yml
├── requirements.txt
├── Extraction commande client 2021-2025.csv
├── Extraction livraison client 2021-2025.csv
└── Guide_Projet_BigData_GE.md
```

---

# Installation et exécution

## 1. Cloner le projet

```bash
git clone https://github.com/USERNAME/big-data.git
cd big-data
```

---

## 2. Installer les dépendances Python

```bash
pip install -r requirements.txt
```

---

## 3. Démarrer les services Docker

```bash
docker compose up -d
```

Vérification :

```bash
docker ps
```

---

## 4. Créer le keyspace Cassandra

```bash
docker exec -it cassandra-node1 cqlsh
```

Puis :

```sql
CREATE KEYSPACE IF NOT EXISTS ge_supply
WITH replication = {
    'class': 'SimpleStrategy',
    'replication_factor': 3
};
```

---

## 5. Exécuter le script CQL

Sous PowerShell :

```powershell
Get-Content .\cassandra\init.cql | docker exec -i cassandra-node1 cqlsh
```

---

## 6. Lancer l’ingestion batch

```bash
python scripts/ingestion.py
```

---

## 7. Lancer le producteur temps réel

```bash
python producer_commandes.py
```

---

# Requêtes Cassandra

Connexion :

```bash
docker exec -it cassandra-node1 cqlsh
```

Utilisation du keyspace :

```sql
USE ge_supply;
```

Afficher des données :

```sql
SELECT * FROM commandes_by_month LIMIT 5;
```

---

# Fonctionnalités principales

* Ingestion batch depuis CSV
* Génération de commandes temps réel
* Cluster Cassandra distribué
* Réplication des données
* Archivage avec MinIO
* Requêtes analytiques CQL
* Conteneurisation Docker

---

# Avantages de l’architecture

* Haute disponibilité
* Tolérance aux pannes
* Scalabilité horizontale
* Traitement distribué
* Reproductibilité avec Docker

---

# Auteurs

Projet réalisé dans le cadre du module Big Data.

* Ghizlane Benallal
* Adham Marrakchi
* Youssef Elboukhliki

---

