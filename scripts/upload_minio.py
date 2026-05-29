"""
Archivage des CSV bruts GE dans MinIO (Data Lake).

Pré-requis :
  - le service MinIO tourne (docker compose up -d)
  - pip install minio

Lancer depuis la racine du projet :
  python scripts/upload_minio.py

Console web : http://localhost:9001  (admin / admin12345)
"""

import sys
from datetime import date
from pathlib import Path

from minio import Minio
from minio.error import S3Error

ROOT = Path(__file__).resolve().parent.parent
FICHIERS = [
    ROOT / "Extraction commande client 2021-2025.csv",
    ROOT / "Extraction livraison client 2021-2025.csv",
]

ENDPOINT   = "127.0.0.1:9000"
ACCESS_KEY = "admin"
SECRET_KEY = "admin12345"
BUCKET     = "ge-raw-data"


def main():
    client = Minio(
        ENDPOINT,
        access_key=ACCESS_KEY,
        secret_key=SECRET_KEY,
        secure=False,                # HTTP en local
    )

    if not client.bucket_exists(BUCKET):
        client.make_bucket(BUCKET)
        print(f"✓ Bucket '{BUCKET}' créé.")
    else:
        print(f"  Bucket '{BUCKET}' déjà existant.")

    # Préfixe daté pour garder l'historique des ingestions
    prefix = date.today().isoformat()

    for path in FICHIERS:
        if not path.exists():
            print(f"  ⚠ Fichier introuvable, ignoré : {path.name}")
            continue

        object_name = f"{prefix}/{path.name}"
        size_mo = path.stat().st_size / (1024 * 1024)
        print(f"→ Upload {path.name} ({size_mo:.1f} Mo) → {BUCKET}/{object_name}")
        client.fput_object(
            BUCKET,
            object_name,
            str(path),
            content_type="text/csv",
        )

    print("\n✅ Archivage terminé.")
    print(f"   Console : http://localhost:9001 ({ACCESS_KEY}/{SECRET_KEY})")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except S3Error as e:
        print(f"❌ Erreur MinIO : {e}", file=sys.stderr)
        sys.exit(1)
