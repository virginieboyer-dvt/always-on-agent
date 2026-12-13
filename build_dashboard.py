#!/usr/bin/env python3
"""Génère dashboard.html (autonome) à partir de issues/*.json, deploys/recent.json
et du modèle dashboard_template.html.

Usage : python build_dashboard.py   puis ouvrir dashboard.html dans le navigateur.
À relancer après chaque exécution de la routine de triage.
"""
import json
import glob
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


issues = [load(p) for p in sorted(glob.glob(os.path.join(ROOT, "issues", "*.json")))]
deploys = load(os.path.join(ROOT, "deploys", "recent.json"))["deploys"]
data = json.dumps({"issues": issues, "deploys": deploys}, ensure_ascii=False).replace("</", "<\\/")

with open(os.path.join(ROOT, "dashboard_template.html"), encoding="utf-8") as f:
    template = f.read()

out = os.path.join(ROOT, "dashboard.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(template.replace("__DATA__", data))
print(f"OK : {out} ({len(issues)} tickets, {len(deploys)} déploiements)")
