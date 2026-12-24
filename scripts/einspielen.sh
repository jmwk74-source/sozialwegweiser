#!/usr/bin/env bash
# Rückmeldungen der Fachstellen per Push einspielen – ohne GitHub-Webseite.
# Aufruf (im Projektordner):  scripts/einspielen.sh ~/Downloads/Pruefblatt_*.xlsx
# Ablauf: Eingangsprüfung hier auf dem Rechner -> lesbare Dateien nach arbeitsdateien/rueckmeldungen/eingang/
#         -> Commit + Push -> GitHub übernimmt, veröffentlicht und legt ein Issue an (mit Mail).
# Nicht lesbare Dateien werden NICHT hochgeladen; die Begründung steht in der Ausgabe.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ $# -eq 0 ]; then echo "Aufruf: scripts/einspielen.sh DATEI.xlsx [weitere …]"; exit 1; fi
[ -f .venv/bin/activate ] && source .venv/bin/activate

echo "1/4  Aktuellen Stand von GitHub holen …"
git pull --rebase --autostash --quiet

echo "2/4  Eingangsprüfung …"
gut=()
for f in "$@"; do
  if [ ! -f "$f" ]; then echo "FEHLER $f – Datei nicht gefunden"; continue; fi
  if python scripts/rueckmeldung.py "$f" --nur-pruefen; then gut+=("$f"); fi
done
if [ ${#gut[@]} -eq 0 ]; then echo "Keine lesbare Datei – nichts hochgeladen."; exit 1; fi

echo "3/4  ${#gut[@]} Datei(en) in den Eingang legen …"
ziel=arbeitsdateien/rueckmeldungen/eingang
mkdir -p "$ziel"
namen=()
for f in "${gut[@]}"; do
  cp "$f" "$ziel/"; git add "$ziel/$(basename "$f")"; namen+=("$(basename "$f")")
done
git commit --quiet -m "Rückmeldung eingereicht: ${namen[*]}"

echo "4/4  Hochladen …"
git push --quiet
echo
echo "Fertig. GitHub übernimmt die Daten jetzt (1–2 Minuten) und legt ein Issue mit der Auswertung an."
echo "Bevor du selbst wieder etwas an den Daten änderst: git pull"
