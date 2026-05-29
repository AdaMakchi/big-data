"""
Simulateur de commandes GE en temps réel.

Génère des commandes (et livraisons associées) avec Faker et les insère
directement dans le cluster Cassandra `ge_supply` — mêmes tables et mêmes
champs que scripts/ingestion.py.

Pré-requis :
  - le cluster tourne :        docker compose up -d
  - le schéma est chargé :     docker exec -i cassandra-node1 cqlsh < cassandra/init.cql
  - dépendances Python :       pip install cassandra-driver faker

Lancer depuis la racine du projet :
  python producer_commandes.py
"""

import random
import sys
import time
import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from cassandra.cluster import Cluster
from faker import Faker

# ---------- Configuration ----------
CONTACT_POINTS = ["127.0.0.1"]
PORT = 9042
KEYSPACE = "ge_supply"

INTERVALLE_MIN = 0.5    # délai mini entre 2 commandes (secondes)
INTERVALLE_MAX = 2.5    # délai maxi entre 2 commandes (secondes)
PROBA_LIVRAISON = 0.7   # part des commandes qui génèrent une livraison immédiate

# ---------- Référentiel métier GE ----------
SEGMENTS = [
    "Aviation", "Healthcare", "Power", "Renewable Energy",
    "Oil & Gas", "Digital", "Transportation",
]
ACTIVITES_CLIENT = [
    "Compagnie aérienne", "Hôpital", "Producteur électricité",
    "Opérateur éolien", "Raffinerie", "Constructeur ferroviaire",
    "Distributeur industriel",
]
ACTIVITES_ARTICLE = [
    "Turbine", "Moteur", "Pièce détachée", "Capteur",
    "Carte électronique", "Pompe", "Échangeur thermique",
]
TYPES_ACTIVITE = ["Vente", "Service", "Maintenance", "Location"]
PAYS = [
    "France", "Allemagne", "États-Unis", "Royaume-Uni", "Italie",
    "Espagne", "Pologne", "Brésil", "Inde", "Chine", "Japon", "Maroc",
]
DEVISES = ["EUR", "USD", "GBP"]

fake = Faker("fr_FR")


# ---------- Générateurs ----------

def generer_commande(num_commande: int) -> dict:
    """Construit une commande conforme au schéma ge_supply."""
    date_enreg = datetime.utcnow()
    date_livr_dem = (date_enreg + timedelta(days=random.randint(7, 60))).date()
    quantite = random.randint(1, 50)
    prix = Decimal(str(round(random.uniform(150, 50_000), 2)))

    return {
        "num_commande":     num_commande,
        "article_id":       f"ART-{random.randint(10_000, 99_999)}",
        "client_id":        f"CLI-{random.randint(1_000, 9_999)}",
        "quantite":         quantite,
        "date_enreg":       date_enreg,
        "date_livr_dem":    date_livr_dem,
        "activite_client":  random.choice(ACTIVITES_CLIENT),
        "activite_article": random.choice(ACTIVITES_ARTICLE),
        "segment":          random.choice(SEGMENTS),
        "type_activite":    random.choice(TYPES_ACTIVITE),
        "pays":             random.choice(PAYS),
        "prix":             prix,
        "devise":           random.choice(DEVISES),
    }


def generer_livraison(cmd: dict) -> dict:
    """Génère la livraison associée à une commande (avec un éventuel retard)."""
    retard_jours = random.randint(-5, 20)  # négatif = en avance
    date_livr_reelle_dt = datetime.combine(
        cmd["date_livr_dem"] + timedelta(days=retard_jours),
        datetime.min.time(),
    )
    return {
        "num_commande":     cmd["num_commande"],
        "article_id":       cmd["article_id"],
        "client_id":        cmd["client_id"],
        "quantite":         cmd["quantite"],
        "date_livr_reelle": date_livr_reelle_dt,
        "date_livr_dem":    cmd["date_livr_dem"],
        "retard_jours":     retard_jours,
        "segment":          cmd["segment"],
        "pays":             cmd["pays"],
        "prix":             cmd["prix"],
        "devise":           cmd["devise"],
    }


# ---------- Connexion Cassandra ----------

def connect():
    cluster = Cluster(CONTACT_POINTS, port=PORT)
    session = cluster.connect(KEYSPACE)
    return cluster, session


def preparer_statements(session):
    """Prépare toutes les requêtes une fois pour toutes."""
    return {
        # --- commandes : 5 tables ---
        "cmd_source": session.prepare("""
            INSERT INTO commandes_by_month
            (year_month, date_enreg, num_commande, article_id, client_id, quantite,
             date_livr_dem, activite_client, activite_article, segment, type_activite,
             pays, prix, devise)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """),
        "cmd_client": session.prepare("""
            INSERT INTO commandes_par_client
            (client_id, date_enreg, num_commande, article_id, quantite, prix, devise, segment, pays)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """),
        "cmd_article": session.prepare("""
            INSERT INTO commandes_par_article
            (article_id, date_enreg, num_commande, client_id, quantite, prix, devise, segment, pays)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """),
        "cmd_segment": session.prepare("""
            INSERT INTO commandes_par_segment_mois
            (segment, year_month, date_enreg, num_commande, article_id, client_id, quantite, prix)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """),
        "cmd_pays": session.prepare("""
            INSERT INTO commandes_par_pays_mois
            (pays, year_month, date_enreg, num_commande, article_id, client_id, quantite, prix)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """),
        # --- livraisons : 3 tables ---
        "liv_source": session.prepare("""
            INSERT INTO livraisons_by_month
            (year_month, date_livr_reelle, num_commande, article_id, client_id,
             quantite, segment, pays, prix, devise)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """),
        "liv_par_cmd": session.prepare("""
            INSERT INTO livraisons_par_commande
            (num_commande, article_id, date_livr_reelle, client_id, quantite, prix)
            VALUES (?, ?, ?, ?, ?, ?)
        """),
        "liv_retard": session.prepare("""
            INSERT INTO retards_par_article
            (article_id, date_livr_dem, num_commande, client_id, date_livr_reelle,
             retard_jours, quantite)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """),
    }


# ---------- Insertions ----------

def inserer_commande(session, ps, cmd: dict) -> None:
    ym = cmd["date_enreg"].strftime("%Y-%m")

    session.execute(ps["cmd_source"], (
        ym, cmd["date_enreg"], cmd["num_commande"], cmd["article_id"], cmd["client_id"],
        cmd["quantite"], cmd["date_livr_dem"], cmd["activite_client"], cmd["activite_article"],
        cmd["segment"], cmd["type_activite"], cmd["pays"], cmd["prix"], cmd["devise"],
    ))
    session.execute(ps["cmd_client"], (
        cmd["client_id"], cmd["date_enreg"], cmd["num_commande"], cmd["article_id"],
        cmd["quantite"], cmd["prix"], cmd["devise"], cmd["segment"], cmd["pays"],
    ))
    session.execute(ps["cmd_article"], (
        cmd["article_id"], cmd["date_enreg"], cmd["num_commande"], cmd["client_id"],
        cmd["quantite"], cmd["prix"], cmd["devise"], cmd["segment"], cmd["pays"],
    ))
    session.execute(ps["cmd_segment"], (
        cmd["segment"], ym, cmd["date_enreg"], cmd["num_commande"], cmd["article_id"],
        cmd["client_id"], cmd["quantite"], cmd["prix"],
    ))
    session.execute(ps["cmd_pays"], (
        cmd["pays"], ym, cmd["date_enreg"], cmd["num_commande"], cmd["article_id"],
        cmd["client_id"], cmd["quantite"], cmd["prix"],
    ))


def inserer_livraison(session, ps, liv: dict) -> None:
    ym = liv["date_livr_reelle"].strftime("%Y-%m")

    session.execute(ps["liv_source"], (
        ym, liv["date_livr_reelle"], liv["num_commande"], liv["article_id"],
        liv["client_id"], liv["quantite"], liv["segment"], liv["pays"],
        liv["prix"], liv["devise"],
    ))
    session.execute(ps["liv_par_cmd"], (
        liv["num_commande"], liv["article_id"], liv["date_livr_reelle"],
        liv["client_id"], liv["quantite"], liv["prix"],
    ))
    session.execute(ps["liv_retard"], (
        liv["article_id"], liv["date_livr_dem"], liv["num_commande"], liv["client_id"],
        liv["date_livr_reelle"].date(), liv["retard_jours"], liv["quantite"],
    ))


# ---------- Main loop ----------

def main() -> None:
    print(f"→ Connexion à Cassandra {CONTACT_POINTS}:{PORT} / keyspace {KEYSPACE}")
    cluster, session = connect()
    ps = preparer_statements(session)

    # Point de départ du num_commande : timestamp tronqué pour éviter les collisions
    num_commande = int(time.time()) % 1_000_000_000

    print(f"→ Streaming démarré (Ctrl+C pour arrêter)\n")
    nb_cmd = nb_liv = 0
    try:
        while True:
            num_commande += 1
            cmd = generer_commande(num_commande)
            inserer_commande(session, ps, cmd)
            nb_cmd += 1

            ligne = (
                f"[{nb_cmd:05d}] CMD {cmd['num_commande']} | "
                f"{cmd['date_enreg'].strftime('%H:%M:%S')} | "
                f"{cmd['segment']:<18} | {cmd['pays']:<14} | "
                f"{cmd['article_id']} x{cmd['quantite']:>2} | "
                f"{cmd['prix']} {cmd['devise']}"
            )

            if random.random() < PROBA_LIVRAISON:
                liv = generer_livraison(cmd)
                inserer_livraison(session, ps, liv)
                nb_liv += 1
                ligne += f"  → LIV retard={liv['retard_jours']:+d}j"

            print(ligne)
            time.sleep(random.uniform(INTERVALLE_MIN, INTERVALLE_MAX))

    except KeyboardInterrupt:
        print(f"\n→ Arrêt demandé. {nb_cmd} commandes / {nb_liv} livraisons insérées.")
    finally:
        cluster.shutdown()
        print("→ Connexion Cassandra fermée.")


if __name__ == "__main__":
    sys.exit(main())
