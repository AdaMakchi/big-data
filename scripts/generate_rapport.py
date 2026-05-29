"""
Génère le rapport PDF d'architecture de la plateforme Big Data GE.

Pré-requis : pip install fpdf2

Lancer depuis la racine du projet :
  python scripts/generate_rapport.py
"""

from pathlib import Path
from datetime import date
from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "rapport_architecture.pdf"

NAVY = (20, 50, 100)
GREY = (90, 90, 90)
LIGHT = (245, 245, 245)


class Rapport(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(*GREY)
        self.cell(0, 8, "Rapport d'architecture - Plateforme Big Data GE",
                  align="R")
        self.ln(10)
        self.set_text_color(0, 0, 0)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-15)
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(*GREY)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")
        self.set_text_color(0, 0, 0)

    def h1(self, text):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(*NAVY)
        self.ln(3)
        self.multi_cell(self.epw, 9, text)
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def h2(self, text):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(*NAVY)
        self.ln(2)
        self.multi_cell(self.epw, 7, text)
        self.set_text_color(0, 0, 0)
        self.ln(1)

    def p(self, text):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "", 11)
        self.multi_cell(self.epw, 5.5, text)
        self.ln(1)

    def b(self, text):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", 11)
        self.multi_cell(self.epw, 5.5, text)
        self.ln(0.5)

    def bullet(self, text):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "", 11)
        self.multi_cell(self.epw, 5.5, "  -  " + text)

    def code(self, text):
        self.set_x(self.l_margin)
        self.set_font("Courier", "", 9)
        self.set_fill_color(*LIGHT)
        self.multi_cell(self.epw, 4.5, text, fill=True)
        self.set_font("Helvetica", "", 11)
        self.ln(1)

    def table2(self, header, rows, w1=55):
        w2 = self.epw - w1
        self.set_font("Helvetica", "B", 10)
        self.set_fill_color(*NAVY)
        self.set_text_color(255, 255, 255)
        self.cell(w1, 7, header[0], border=1, fill=True)
        self.cell(w2, 7, header[1], border=1, fill=True)
        self.ln()
        self.set_text_color(0, 0, 0)
        self.set_font("Helvetica", "", 10)
        fill = False
        for a, b in rows:
            self.set_fill_color(248, 248, 248) if fill else self.set_fill_color(255, 255, 255)
            x = self.get_x()
            y = self.get_y()
            self.multi_cell(w1, 5.5, a, border="LR", fill=True)
            y2 = self.get_y()
            self.set_xy(x + w1, y)
            self.multi_cell(w2, 5.5, b, border="LR", fill=True)
            y3 = self.get_y()
            yf = max(y2, y3)
            # equalize row by drawing a bottom border
            self.set_xy(x, yf)
            self.cell(w1, 0, "", border="T")
            self.cell(w2, 0, "", border="T")
            self.set_xy(x, yf)
            fill = not fill
        self.ln(3)


def page_garde(pdf):
    pdf.add_page()
    W = pdf.epw
    pdf.ln(40)
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(*NAVY)
    pdf.multi_cell(W, 12, "Rapport d'architecture", align="C")
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(W, 10, "Plateforme Big Data GE", align="C")
    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 13)
    pdf.set_text_color(*GREY)
    pdf.multi_cell(W, 8,
                   "Stockage distribue des commandes et livraisons clients\n"
                   "(2021 - 2025)", align="C")
    pdf.ln(30)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 12)
    pdf.multi_cell(W, 7, "M1 Big Data & IA - Ecole 89", align="C")
    pdf.multi_cell(W, 7, "Annee 2025 - 2026", align="C")
    pdf.ln(6)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(*GREY)
    pdf.multi_cell(W, 6, f"Date : {date.today().strftime('%d/%m/%Y')}",
                   align="C")


def section_1_contexte(pdf):
    pdf.add_page()
    pdf.h1("1. Contexte et objectifs")
    pdf.p(
        "General Electric (GE) recoit en continu des commandes et des livraisons "
        "industrielles aupres de ses clients dans plusieurs pays (France, Irlande, "
        "Portugal, etc.) et sur plusieurs activites strategiques (CONSTRUCTION, "
        "ELEVAGE...). Les donnees historiques 2021 - 2025 couvrent environ "
        "705 000 lignes reparties dans deux extractions CSV :")
    pdf.bullet("Extraction commande client 2021-2025.csv - environ 352 550 lignes (38 Mo)")
    pdf.bullet("Extraction livraison client 2021-2025.csv - environ 353 326 lignes (36 Mo)")
    pdf.ln(2)
    pdf.p(
        "L'objectif du projet est de construire une plateforme distribuee, scalable et "
        "reproductible permettant de :")
    pdf.bullet("Archiver les donnees brutes (tracabilite, replay).")
    pdf.bullet("Ingerer les transactions comme un flux continu.")
    pdf.bullet("Repondre rapidement aux questions metier (par client, article, segment, pays, retard).")
    pdf.bullet("Resister aux pannes (tolerance aux defaillances).")


def section_2_vue_ensemble(pdf):
    pdf.h1("2. Vue d'ensemble de l'architecture")
    pdf.p(
        "L'architecture s'appuie sur trois briques principales, orchestrees par "
        "Docker Compose :")
    pdf.code(
        "  Fichiers CSV bruts (GE)\n"
        "          |\n"
        "          v\n"
        "  Script Python (parsing, validation, calcul retard)\n"
        "       |                    |\n"
        "       v                    v\n"
        "  MinIO (Data Lake)    Cassandra (cluster 3 noeuds)\n"
        "  archivage brut       8 tables orientees requetes\n"
        "                            |\n"
        "                            v\n"
        "                       Requetes CQL (analyse)"
    )
    pdf.p(
        "MinIO joue le role de Data Lake (stockage objet S3-compatible) : il conserve "
        "les fichiers bruts pour audit et re-traitement. Cassandra recoit la version "
        "modelee et indexee des donnees, prete pour les requetes analytiques.")


def section_3_composants(pdf):
    pdf.h1("3. Composants techniques")
    pdf.table2(
        ("Composant", "Role"),
        [
            ("Docker Compose", "Orchestre tous les services dans des conteneurs isoles, garantissant la reproductibilite sur n'importe quelle machine."),
            ("Cassandra 4.1 (3 noeuds)", "Base distribuee orientee colonnes. Cluster local de 3 noeuds, datacenter1, replication factor = 3 (NetworkTopologyStrategy)."),
            ("MinIO", "Stockage objet compatible API S3 pour le Data Lake. Versionning des ingestions via prefixe date."),
            ("Python 3.10+", "Parsing des CSV (dates FR, encodage), insertion concurrente dans Cassandra via cassandra-driver, upload MinIO via minio-py."),
            ("CQL", "Cassandra Query Language pour interroger les donnees stockees."),
        ],
    )


def section_4_modele(pdf):
    pdf.h1("4. Modele de donnees Cassandra")
    pdf.p(
        "La philosophie Cassandra est inversee par rapport au SQL classique : on part "
        "des requetes metier puis on construit une table dediee a chacune. Le keyspace "
        "ge_supply contient donc 8 tables organisees en deux categories.")

    pdf.h2("4.1 Tables sources (verite, bucketees par mois)")
    pdf.bullet("commandes_by_month - cle (year_month, date_enreg, num_commande, article_id)")
    pdf.bullet("livraisons_by_month - cle (year_month, date_livr_reelle, num_commande, article_id)")
    pdf.p(
        "Le bucket year_month (ex. '2024-03') sert de partition key : chaque mois "
        "correspond a une partition stockee sur un (ou plusieurs) noeuds. Cela evite "
        "les wide partitions (limite pratique : environ 100 Mo et 100 000 lignes par "
        "partition).")

    pdf.h2("4.2 Vues denormalisees (1 table = 1 requete)")
    pdf.bullet("commandes_par_client - 'Toutes les commandes d'un client triees par date'")
    pdf.bullet("commandes_par_article - 'Toutes les commandes d'un article triees par date'")
    pdf.bullet("commandes_par_segment_mois - 'Volume et CA par segment strategique et par mois' (PK composite)")
    pdf.bullet("commandes_par_pays_mois - 'Volume et CA par pays et par mois' (PK composite)")
    pdf.bullet("livraisons_par_commande - 'Retrouver les livraisons d'une commande precise'")
    pdf.bullet("retards_par_article - 'Analyse des retards de livraison' (jointure pre-calculee a l'ingestion)")

    pdf.h2("4.3 Exemple : structure de commandes_par_client")
    pdf.code(
        "CREATE TABLE commandes_par_client (\n"
        "  client_id     TEXT,        -- partition key\n"
        "  date_enreg    TIMESTAMP,   -- clustering key (DESC)\n"
        "  num_commande  INT,         -- clustering key\n"
        "  article_id    TEXT,        -- clustering key\n"
        "  quantite      INT,\n"
        "  prix          DECIMAL,\n"
        "  devise        TEXT,\n"
        "  segment       TEXT,\n"
        "  pays          TEXT,\n"
        "  PRIMARY KEY (client_id, date_enreg, num_commande, article_id)\n"
        ") WITH CLUSTERING ORDER BY (date_enreg DESC);"
    )
    pdf.p(
        "Toutes les commandes d'un client donne se retrouvent physiquement sur le meme "
        "noeud (grace a la partition key client_id), triees par date la plus recente "
        "d'abord. Une requete WHERE client_id = '...' est ainsi servie par une seule "
        "partition et reste tres rapide meme avec plusieurs millions de lignes.")


def section_5_justifications(pdf):
    pdf.add_page()
    pdf.h1("5. Justification des choix techniques")

    pdf.h2("5.1 Pourquoi Cassandra (et pas PostgreSQL / MySQL) ?")
    pdf.bullet("Scalabilite horizontale : ajouter un noeud augmente la capacite, sans re-architecturer. Un SGBD relationnel scale mal au-dela de quelques noeuds.")
    pdf.bullet("Disponibilite continue : pas de point de defaillance unique. Cassandra reste accessible meme si un noeud tombe.")
    pdf.bullet("Tres haut debit en ecriture : architecture log-structured (LSM-tree), parfaite pour ingerer des flux continus de commandes.")
    pdf.bullet("Modele orient-requete : on optimise les latences pour les questions metier connues a l'avance, plutot que les requetes ad-hoc.")
    pdf.bullet("Adapte aux series temporelles (commandes, livraisons horodatees).")

    pdf.h2("5.2 Pourquoi un cluster de 3 noeuds avec RF = 3 ?")
    pdf.p(
        "Avec replication_factor = 3 sur 3 noeuds, chaque ligne est presente sur les "
        "3 machines. Cela permet :")
    pdf.bullet("Tolerance a la panne d'un noeud sans perte de donnees.")
    pdf.bullet("Lectures rapides : on peut lire depuis le noeud le plus proche.")
    pdf.bullet("Demonstration concrete du caractere distribue (point apprecie en soutenance).")
    pdf.p(
        "Le choix de NetworkTopologyStrategy (vs SimpleStrategy) prepare l'architecture "
        "a un deploiement multi-datacenter en production.")

    pdf.h2("5.3 Pourquoi la denormalisation (6 vues pour les memes donnees) ?")
    pdf.p(
        "Cassandra ne supporte pas les JOIN. La philosophie est donc : 'duplique les "
        "donnees pour servir chaque requete par une seule partition'. C'est un compromis "
        "assume :")
    pdf.bullet("Couts : stockage multiplie par 5 a 6 (le stockage est bon marche).")
    pdf.bullet("Gains : latences en milliseconde, scalabilite lineaire, pas de jointure lente.")
    pdf.bullet("Coherence assuree par l'ingestion : chaque ecriture met a jour toutes les vues en parallele.")

    pdf.h2("5.4 Pourquoi le bucketing par mois (year_month) ?")
    pdf.p(
        "Sans bucketing, une partition comme 'pays = FR' contiendrait plusieurs annees "
        "de commandes : risque de wide partition (degradation des performances, "
        "compaction lente, voire pannes). En decomposant par mois, chaque partition "
        "garde une taille raisonnable :")
    pdf.bullet("60 mois sur 5 ans, environ 6 000 lignes par mois = partitions saines.")
    pdf.bullet("Permet aussi un scan efficace par periode (range sur la clustering key).")

    pdf.h2("5.5 Pourquoi pre-calculer le retard a l'ingestion ?")
    pdf.p(
        "Le retard = date_livraison_reelle - date_livraison_demandee necessite une "
        "jointure entre la table commandes et la table livraisons sur (num_commande, "
        "article_id). Cassandra ne sait pas faire de JOIN en CQL. La solution est donc "
        "de pre-calculer ce retard cote Python pendant l'ingestion :")
    pdf.bullet("On charge d'abord les commandes en construisant un lookup {(num, article) : date_demandee}.")
    pdf.bullet("On traite ensuite les livraisons : pour chaque ligne, on retrouve la date demandee dans le lookup et on calcule le delta en jours.")
    pdf.bullet("Le resultat est stocke dans la table retards_par_article, prete a etre interrogee.")

    pdf.h2("5.6 Pourquoi MinIO ?")
    pdf.bullet("Separation stockage / calcul : principe fondamental du Big Data moderne.")
    pdf.bullet("Conservation des donnees brutes : permet de rejouer une ingestion en cas de bug ou d'evolution du schema.")
    pdf.bullet("API S3 : 100 % compatible avec AWS S3, Azure Blob, Google Cloud Storage. La migration vers le cloud demande zero adaptation cote code.")
    pdf.bullet("Versionning : chaque upload est prefixe par la date (YYYY-MM-DD/) - on garde l'historique des ingestions.")

    pdf.h2("5.7 Pourquoi Docker / Docker Compose ?")
    pdf.bullet("Reproductibilite : 'docker compose up' lance la stack complete sur n'importe quel poste, sans installation manuelle.")
    pdf.bullet("Isolation : aucun conflit avec les outils deja installes localement.")
    pdf.bullet("Persistance via volumes nommes : cassandra_data1/2/3 et minio_data survivent aux redemarrages.")
    pdf.bullet("Demonstration : on peut montrer toute l'infra en soutenance avec une seule commande.")


def section_6_analyse_bigdata(pdf):
    pdf.add_page()
    pdf.h1("6. Analyse Big Data")

    pdf.h2("6.1 Les 5V appliques au projet GE")
    pdf.table2(
        ("Critere", "Application dans le projet"),
        [
            ("Volume", "705 000 lignes historiques sur 5 ans, scalable a plusieurs millions en production (commandes mondiales)."),
            ("Velocity", "Ingestion en flux continu, simulee par un script Python pouvant tourner en temps reel."),
            ("Variety", "Donnees structurees (CSV) - mais l'archivage MinIO accepterait JSON, parquet, images de bons de commande..."),
            ("Veracity", "Validation des champs a l'ingestion (dates parseables, num_commande entier, prix decimal). Les lignes incompletes sont rejetees et tracees."),
            ("Value", "Permet la prevision de la demande par article / segment / pays et la detection des retards de livraison."),
        ],
        w1=30,
    )

    pdf.h2("6.2 Theoreme CAP et choix AP")
    pdf.p(
        "Le theoreme CAP (Brewer, 2000) etablit qu'un systeme distribue ne peut "
        "garantir que deux proprietes parmi trois :")
    pdf.bullet("Consistency : tous les noeuds renvoient la meme donnee a un instant t.")
    pdf.bullet("Availability : chaque requete recoit une reponse, meme en cas de panne.")
    pdf.bullet("Partition tolerance : le systeme continue de fonctionner malgre une coupure reseau entre noeuds.")
    pdf.p(
        "Cassandra est un systeme AP : il privilegie la disponibilite et la tolerance "
        "aux partitions, au prix d'une coherence dite 'eventuelle' (les noeuds "
        "convergent vers le meme etat apres quelques millisecondes).")
    pdf.b("Pourquoi AP convient au cas GE :")
    pdf.bullet("Les commandes peuvent etre enregistrees meme si un noeud est temporairement injoignable - on ne veut surtout pas bloquer la prise de commande.")
    pdf.bullet("La latence d'analyse n'est pas critique a la milliseconde : un decalage de quelques millisecondes entre noeuds est acceptable.")
    pdf.bullet("Un systeme CP (comme HBase ou MongoDB en mode strict) refuserait d'ecrire pendant une panne, ce qui penaliserait l'activite commerciale.")

    pdf.h2("6.3 RGPD et donnees sensibles")
    pdf.bullet("Les client_id sont des codes anonymises (C10379, C90158) - pas de nom ni de coordonnees.")
    pdf.bullet("En production, les donnees sensibles peuvent etre chiffrees au repos (Transparent Data Encryption de Cassandra) et en transit (TLS).")
    pdf.bullet("MinIO supporte aussi le chiffrement cote serveur et la gestion des droits par bucket.")


def section_7_limites(pdf):
    pdf.h1("7. Limites actuelles et evolutions possibles")
    pdf.bullet("Pas de broker de messages : Kafka serait la prochaine etape pour decoupler l'ingestion du traitement et permettre plusieurs consommateurs.")
    pdf.bullet("Pas de moteur d'analyse distribue : Spark (avec le connecteur spark-cassandra-connector) permettrait des agregations lourdes sur l'ensemble du dataset.")
    pdf.bullet("Cluster local 3 noeuds : en production, un deploiement multi-datacenter (Europe + US) avec NetworkTopologyStrategy adapterait la replication geographiquement.")
    pdf.bullet("Visualisation : ajouter un dashboard (Grafana, Metabase, Superset) connecte a Cassandra pour rendre les analyses accessibles aux equipes metier.")
    pdf.bullet("Monitoring : Prometheus + JMX exporters pour surveiller la sante du cluster (latences, compaction, heap).")


def section_8_conclusion(pdf):
    pdf.h1("8. Conclusion")
    pdf.p(
        "L'architecture proposee repond aux exigences metier de GE - stocker, ingerer "
        "et analyser rapidement un volume important de commandes industrielles - tout "
        "en respectant les bonnes pratiques du Big Data : separation stockage / "
        "calcul, dénormalisation orientee requetes, replication multi-noeuds, "
        "conteneurisation reproductible.")
    pdf.p(
        "Les choix techniques (Cassandra AP, dénormalisation, bucketing temporel, "
        "MinIO Data Lake) sont coherents entre eux et tous justifies par les "
        "contraintes de scalabilite, de disponibilite et de performance analytique du "
        "projet. La plateforme est extensible vers des composants plus avances (Kafka, "
        "Spark, multi-datacenter) sans remettre en cause les fondations.")


def main():
    pdf = Rapport()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.set_margins(left=20, top=20, right=20)

    page_garde(pdf)
    section_1_contexte(pdf)
    section_2_vue_ensemble(pdf)
    section_3_composants(pdf)
    section_4_modele(pdf)
    section_5_justifications(pdf)
    section_6_analyse_bigdata(pdf)
    section_7_limites(pdf)
    section_8_conclusion(pdf)

    pdf.output(str(OUTPUT))
    size_ko = OUTPUT.stat().st_size / 1024
    print(f"OK - rapport genere : {OUTPUT}")
    print(f"     taille : {size_ko:.1f} Ko / {pdf.page_no()} pages")


if __name__ == "__main__":
    main()
