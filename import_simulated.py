#!/usr/bin/env python3
"""Importe les tickets simulés exportés depuis le dashboard dans issues/.

Usage :
  python import_simulated.py                      # prend le plus récent simulated-tickets*.json / PROD-*.json de Téléchargements
  python import_simulated.py chemin/fichier.json  # ou un fichier précis
  python import_simulated.py --push               # + git commit + git push (la routine les triera)

Accepte un tableau de tickets (export groupé) ou un ticket seul (export individuel).
Les tickets sont écrits à l'état « non trié » ; un id déjà présent dans issues/ est ignoré.
"""
import argparse
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
ISSUES = os.path.join(ROOT, "issues")
REQUIRED = ("id", "title", "body", "opened_at", "reporter")


def newest_download():
    dl = os.path.join(os.path.expanduser("~"), "Downloads")
    cands = glob.glob(os.path.join(dl, "simulated-tickets*.json")) + glob.glob(os.path.join(dl, "PROD-*.json"))
    return max(cands, key=os.path.getmtime) if cands else None


def git(*args, check=True):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=check)


def identity_args():
    """Si git n'a pas d'identité, reprend celle du dernier commit du dépôt."""
    if git("config", "user.email", check=False).stdout.strip():
        return []
    name, email = git("log", "-1", "--format=%an%n%ae").stdout.split("\n")[:2]
    print(f"Pas d'identité git configurée : utilisation de {name} (dernier commit du dépôt).")
    return ["-c", f"user.name={name}", "-c", f"user.email={email}"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", help="fichier JSON exporté (défaut : le plus récent dans Téléchargements)")
    ap.add_argument("--push", action="store_true", help="commit + push après import")
    args = ap.parse_args()

    path = args.file or newest_download()
    if not path or not os.path.isfile(path):
        sys.exit("Aucun fichier à importer. Exportez d'abord depuis le dashboard (bouton « Exporter les simulés »).")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    tickets = data if isinstance(data, list) else [data]
    print(f"Import depuis {path} ({len(tickets)} ticket(s))")

    written = []
    for t in tickets:
        missing = [k for k in REQUIRED if not t.get(k)]
        if missing:
            print(f"  ! ignoré (champs manquants {missing}) : {t.get('id', '?')}")
            continue
        if not str(t["id"]).startswith("PROD-") or not str(t["id"])[5:].isdigit():
            print(f"  ! ignoré (id invalide) : {t['id']}")
            continue
        dest = os.path.join(ISSUES, f"{t['id']}.json")
        if os.path.exists(dest):
            print(f"  = {t['id']} existe déjà dans issues/, ignoré")
            continue
        clean = {
            "id": t["id"], "title": t["title"], "status": t.get("status", "open"),
            "severity": None, "labels": [], "assignee": None,
            "opened_at": t["opened_at"], "reporter": t["reporter"], "body": t["body"], "comments": [],
        }
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)
            f.write("\n")
        written.append(dest)
        print(f"  + {t['id']} : {t['title']}")

    if not written:
        print("Rien à importer.")
        return
    if not args.push:
        print(f"\n{len(written)} ticket(s) écrit(s) dans issues/. Relancez avec --push, ou commitez à la main.")
        return

    ident = identity_args()
    git("add", *written)
    msg = f"Add {len(written)} simulated incoming ticket(s) for triage"
    subprocess.run(["git", "-C", ROOT, *ident, "commit", "-m", msg], check=True)
    subprocess.run(["git", "-C", ROOT, "push", "origin", "HEAD"], check=True)
    print("\nPoussé. Lancez la routine de triage, puis : git pull && python build_dashboard.py")


if __name__ == "__main__":
    main()
