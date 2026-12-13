#!/usr/bin/env python3
"""Korrigiert in data/zuordnung.xlsx fuenf Kachel-Zuordnungen (Pruefung vom 13.12.2026).
Bricht ab, ohne etwas zu aendern, falls eine Zeile nicht zum erwarteten Angebot passt. Danach: python scripts/build_data.py"""
import sys
from pathlib import Path
from openpyxl import load_workbook

DATEI = Path(__file__).resolve().parent.parent / "data/zuordnung.xlsx"
# (Zeile in Blatt 2, Namensanfang, Kachel, "an" oder "aus")
AENDERUNGEN = [
    (4,  "Youth-Life-Line",              "SOFORT", "aus"),   # Mailberatung, Antwort in der Regel innerhalb von 48 Std.
    (6,  "[U25]",                        "SOFORT", "aus"),   # Mailberatung, erste Antwort innerhalb von 48 Std.
    (39, "Ambulante, tagesklinische",    "SOFORT", "an"),    # Notfallnummer 24/7 laut Spalte G
    (26, "Allgemeiner Sozialer Dienst",  "GEWALT", "an"),    # Schutz bei Kindeswohlgefaehrdung, Inobhutnahme
    (29, "Kreisjugendreferat",           "SCHULE", "an"),    # Jugendarbeitsschutz
]
wb = load_workbook(DATEI); ws = wb["Zuordnung"]
kopf = [c.value for c in ws[1]]
zeilen = {int(r[0].value): r for r in ws.iter_rows(min_row=2) if r[0].value is not None}
for nr, anfang, kachel, wie in AENDERUNGEN:
    r = zeilen.get(nr)
    if r is None or not str(r[1].value).startswith(anfang):
        sys.exit(f"ABBRUCH: Zeile {nr} ist nicht '{anfang}' (steht: {r[1].value if r else 'fehlt'}). Nichts wurde geaendert.")
for nr, anfang, kachel, wie in AENDERUNGEN:
    zelle = zeilen[nr][kopf.index(kachel)]
    alt = zelle.value
    zelle.value = "x" if wie == "an" else None
    print(f"Zeile {nr} {anfang}: {kachel} {'gesetzt' if wie == 'an' else 'entfernt'} (vorher: {alt!r})")
wb.save(DATEI)
print("gespeichert:", DATEI)
