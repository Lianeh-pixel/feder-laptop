#!/bin/bash
# Schreibt dist/versionen.json (Liste aller Dateien in dist/).
# Control liest diese Liste statt der GitHub-API (kein Limit von 60 Abfragen pro Stunde).
# Nach jedem Hinzufügen oder Entfernen einer Datei in dist/ ausführen und mit committen.
set -e
cd "$(dirname "$0")/dist"
python3 - <<'PY'
import json, os
names = sorted(f for f in os.listdir('.') if os.path.isfile(f) and f != 'versionen.json')
with open('versionen.json', 'w') as f:
    json.dump({'dateien': names}, f, indent=1, ensure_ascii=False)
    f.write('\n')
print(len(names), 'Dateien in dist/versionen.json')
PY
