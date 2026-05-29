"""
Ingestion des CSV GE (commandes + livraisons) dans Cassandra.

Pré-requis :
  - le cluster Cassandra tourne (docker compose up -d)
  - le schéma est chargé :
      docker exec -i cassandra-node1 cqlsh < cassandra/init.cql
  - pip install cassandra-driver

Lancer depuis la racine du projet :
  python scripts/ingestion.py
"""

import csv
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from cassandra.cluster import Cluster
from cassandra.concurrent import execute_concurrent_with_args

ROOT = Path(__file__).resolve().parent.parent
CSV_COMMANDES = ROOT / "Extraction commande client 2021-2025.csv"
CSV_LIVRAISONS = ROOT / "Extraction livraison client 2021-2025.csv"

CONTACT_POINTS = ["127.0.0.1"]
PORT = 9042
KEYSPACE = "ge_supply"
CONCURRENCY = 100
FLUSH_EVERY = 5000          # taille du buffer avant flush vers Cassandra
REPORT_EVERY = 20000        # cadence des logs

# ------------------------------------------------------------------
# Parsing des champs CSV
# ------------------------------------------------------------------

def parse_date_fr(s):
    """'23/09/2020' -> datetime, ou None si vide/invalide."""
    s = (s or "").strip()
    if not s:
        return None
    try:
        return datetime.strptime(s, "%d/%m/%Y")
    except ValueError:
        return None


def parse_int(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        return None


def parse_decimal(s):
    s = (s or "").strip().replace(",", ".")
    if not s:
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def year_month(dt):
    return dt.strftime("%Y-%m") if dt else None


def open_csv(path):
    """Ouvre un CSV en essayant utf-8 puis cp1252 (les exports Excel FR varient)."""
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            f = open(path, "r", encoding=enc, newline="")
            f.readline()
            f.seek(0)
            print(f"    encoding détecté : {enc}")
            return f
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Impossible de décoder {path}")


# ------------------------------------------------------------------
# Connexion Cassandra
# ------------------------------------------------------------------

def connect():
    cluster = Cluster(CONTACT_POINTS, port=PORT)
    session = cluster.connect(KEYSPACE)
    return cluster, session


def flush(session, batches):
    """Vide chaque buffer (prepared, list_of_tuples) en parallèle."""
    for ps, rows in batches:
        if rows:
            execute_concurrent_with_args(session, ps, rows,
                                         concurrency=CONCURRENCY,
                                         raise_on_first_error=False)
            rows.clear()


# ------------------------------------------------------------------
# Étape 1 : commandes -> 5 tables, et lookup {(num, art): date_dem}
# ------------------------------------------------------------------

def ingerer_commandes(session, lookup_retard):
    ps_source = session.prepare("""
        INSERT INTO commandes_by_month
        (year_month, date_enreg, num_commande, article_id, client_id, quantite,
         date_livr_dem, activite_client, activite_article, segment, type_activite,
         pays, prix, devise)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """)
    ps_client = session.prepare("""
        INSERT INTO commandes_par_client
        (client_id, date_enreg, num_commande, article_id, quantite, prix, devise, segment, pays)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """)
    ps_article = session.prepare("""
        INSERT INTO commandes_par_article
        (article_id, date_enreg, num_commande, client_id, quantite, prix, devise, segment, pays)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """)
    ps_segment = session.prepare("""
        INSERT INTO commandes_par_segment_mois
        (segment, year_month, date_enreg, num_commande, article_id, client_id, quantite, prix)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """)
    ps_pays = session.prepare("""
        INSERT INTO commandes_par_pays_mois
        (pays, year_month, date_enreg, num_commande, article_id, client_id, quantite, prix)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """)

    buf_source, buf_client, buf_article, buf_segment, buf_pays = [], [], [], [], []
    total = ignored = 0

    with open_csv(CSV_COMMANDES) as f:
        reader = csv.DictReader(f)
        for row in reader:
            num   = parse_int(row.get("Num commande"))
            art   = (row.get("Numéro d'article") or "").strip()
            cli   = (row.get("Code client/fournisseur") or "").strip()
            qte   = parse_int(row.get("Quantité"))
            denr  = parse_date_fr(row.get("Date d'enregistrement"))
            ddem  = parse_date_fr(row.get("Date de livraison demandée"))
            prix  = parse_decimal(row.get("Prix de vente"))
            dev   = (row.get("Devise du prix") or "").strip()
            actcl = (row.get("Activité stratégique client") or "").strip()
            actar = (row.get("Activité stratégique article") or "").strip()
            seg   = (row.get("Ségment stratégique") or "").strip()
            tact  = (row.get("Type activité") or "").strip()
            pays  = (row.get("Pays/région") or "").strip()

            if not (num and art and denr):
                ignored += 1
                continue

            ym = year_month(denr)
            ddem_date = ddem.date() if ddem else None

            buf_source.append((ym, denr, num, art, cli, qte, ddem_date,
                               actcl, actar, seg, tact, pays, prix, dev))
            if cli:
                buf_client.append((cli, denr, num, art, qte, prix, dev, seg, pays))
            buf_article.append((art, denr, num, cli, qte, prix, dev, seg, pays))
            if seg:
                buf_segment.append((seg, ym, denr, num, art, cli, qte, prix))
            if pays:
                buf_pays.append((pays, ym, denr, num, art, cli, qte, prix))

            if ddem_date:
                lookup_retard[(num, art)] = ddem_date

            total += 1
            if total % FLUSH_EVERY == 0:
                flush(session, [
                    (ps_source, buf_source),
                    (ps_client, buf_client),
                    (ps_article, buf_article),
                    (ps_segment, buf_segment),
                    (ps_pays, buf_pays),
                ])
            if total % REPORT_EVERY == 0:
                print(f"    commandes : {total:>7} lignes...")

        flush(session, [
            (ps_source, buf_source),
            (ps_client, buf_client),
            (ps_article, buf_article),
            (ps_segment, buf_segment),
            (ps_pays, buf_pays),
        ])

    print(f"  ✓ commandes : {total} lignes ingérées ({ignored} ignorées)")


# ------------------------------------------------------------------
# Étape 2 : livraisons -> 3 tables (avec calcul retard via lookup)
# ------------------------------------------------------------------

def ingerer_livraisons(session, lookup_retard):
    ps_source = session.prepare("""
        INSERT INTO livraisons_by_month
        (year_month, date_livr_reelle, num_commande, article_id, client_id,
         quantite, segment, pays, prix, devise)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """)
    ps_par_cmd = session.prepare("""
        INSERT INTO livraisons_par_commande
        (num_commande, article_id, date_livr_reelle, client_id, quantite, prix)
        VALUES (?, ?, ?, ?, ?, ?)
    """)
    ps_retard = session.prepare("""
        INSERT INTO retards_par_article
        (article_id, date_livr_dem, num_commande, client_id, date_livr_reelle,
         retard_jours, quantite)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """)

    buf_source, buf_par_cmd, buf_retard = [], [], []
    total = ignored = sans_match = 0

    with open_csv(CSV_LIVRAISONS) as f:
        reader = csv.DictReader(f)
        for row in reader:
            num   = parse_int(row.get("Num commande"))
            art   = (row.get("Numéro d'article") or "").strip()
            cli   = (row.get("Code client/fournisseur") or "").strip()
            qte   = parse_int(row.get("Qté"))
            dreel = parse_date_fr(row.get("Date de livraison réelle"))
            prix  = parse_decimal(row.get("Prix de vente"))
            dev   = (row.get("Devise du prix") or "").strip()
            seg   = (row.get("Ségment stratégique") or "").strip()
            pays  = (row.get("Pays/région") or "").strip()

            if not (num and art and dreel):
                ignored += 1
                continue

            ym = year_month(dreel)
            dreel_date = dreel.date()

            buf_source.append((ym, dreel, num, art, cli, qte, seg, pays, prix, dev))
            buf_par_cmd.append((num, art, dreel, cli, qte, prix))

            ddem_date = lookup_retard.get((num, art))
            if ddem_date:
                retard = (dreel_date - ddem_date).days
                buf_retard.append((art, ddem_date, num, cli, dreel_date, retard, qte))
            else:
                sans_match += 1

            total += 1
            if total % FLUSH_EVERY == 0:
                flush(session, [
                    (ps_source, buf_source),
                    (ps_par_cmd, buf_par_cmd),
                    (ps_retard, buf_retard),
                ])
            if total % REPORT_EVERY == 0:
                print(f"    livraisons : {total:>7} lignes...")

        flush(session, [
            (ps_source, buf_source),
            (ps_par_cmd, buf_par_cmd),
            (ps_retard, buf_retard),
        ])

    print(f"  ✓ livraisons : {total} lignes ingérées "
          f"({ignored} ignorées, {sans_match} sans commande correspondante)")


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

def main():
    print(f"→ Connexion à Cassandra {CONTACT_POINTS}:{PORT} / keyspace {KEYSPACE}")
    cluster, session = connect()
    try:
        lookup_retard = {}

        print("\n[1/2] Ingestion des commandes")
        ingerer_commandes(session, lookup_retard)

        print(f"\n[2/2] Ingestion des livraisons "
              f"(lookup retard : {len(lookup_retard)} clés)")
        ingerer_livraisons(session, lookup_retard)

        print("\n✅ Ingestion terminée.")
    finally:
        cluster.shutdown()


if __name__ == "__main__":
    sys.exit(main())
