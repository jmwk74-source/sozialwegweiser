#!/usr/bin/env python3
"""Erzeugt Suchschlagworte je Angebot und schreibt sie in data/zuordnung.xlsx (Spalte 'Schlagworte (für die Suche)').
Ein Begriffsfeld wird einem Angebot nur zugewiesen, wenn dessen eigener Text (Kategorie, Stichworte, Beschreibung,
Zielgruppe) einen Ausloeser enthaelt. Zuordnung ueber die ID (Uebersicht Spalte K = Zuordnung Spalte A). Eigene Ergaenzungen gehoeren in die Spalte 'Zusatz-Schlagworte (manuell)':
sie wird nie ueberschrieben."""
import re
from copy import copy
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parent.parent
import sys; sys.path.insert(0, str(Path(__file__).resolve().parent))
from schlagwortlogik import G, BASIS, NACH_TYP, STOP
ALT2K = [("Akute Notlagen","SOFORT"),("Psychische","PSYCHE"),("Familie","FAMILIE"),("Gewalt","GEWALT"),("Medien","MOBBING"),("Antidiskriminierung","MOBBING"),
 ("Sexualität","LIEBE"),("Finanzen","GELD"),("Schule","SCHULE"),("Jugendsozialarbeit","SCHULE"),("Sucht","SUCHT"),("Jugendhilfe","RECHT"),
 ("Migration","LEBENSLAGE"),("Inklusion","LEBENSLAGE"),("Queere","LEBENSLAGE"),("Care Leaver","LEBENSLAGE")]
def typ_von(e):
    e = str(e or "").strip()
    if e.startswith("Nur persönlicher") or e.startswith("Persönlicher Kontakt"): return "persönlich"
    if e.startswith("Nur online") or e.startswith("Nur telefonisch"): return "online/telefonisch"
    if e.startswith("Persönlicher &"): return "beides"
    return "KLÄREN"

zwb = load_workbook(ROOT/"data/zuordnung.xlsx"); zws = zwb["Zuordnung"]
head = [c.value for c in zws[1]]
cols = {}
for h in ("Schlagworte (für die Suche)", "Zusatz-Schlagworte (manuell)"):
    if h not in head: head.append(h); zws.cell(1, len(head), h); zws.cell(1, len(head)).font = copy(zws.cell(1, 1).font); zws.cell(1, len(head)).fill = copy(zws.cell(1, 1).fill)
    cols[h] = head.index(h) + 1
    zws.column_dimensions[zws.cell(1, cols[h]).column_letter].width = 70
src = load_workbook(ROOT/"data/angebote.xlsx")["Übersicht"]
n = 0
KODES = [c for c in head if c in ("SOFORT","PSYCHE","FAMILIE","GEWALT","MOBBING","LIEBE","GELD","SCHULE","SUCHT","RECHT","LEBENSLAGE")]
def zeile_finden(i_d, r):
    """Zuordnungszeile ueber die stabile ID (Uebersicht Spalte K = Zuordnung Spalte A)."""
    for x in range(2, zws.max_row + 1):
        if str(zws.cell(x, 1).value or "").strip() == i_d: return x
    x = zws.max_row + 1   # neues Angebot in Blatt 2: Zuordnungszeile automatisch anlegen
    for c in range(1, len(head) + 1): zws.cell(x, c)._style = copy(zws.cell(x - 1, c)._style)
    name = re.split(r"\s[–-]\s|:\s", str(r[2]).replace("\n", " ").strip())[0][:80]
    ks = {k for alt, k in ALT2K if alt.lower() in str(r[0]).lower()}
    vals = {1: i_d, 2: name, 3: r[0], 4: typ_von(r[4]), 5: r[4], 6: "NEU: Kacheln und Kontakt-Typ bitte prüfen"}
    for c, v in vals.items(): zws.cell(x, c, v)
    for k in KODES: zws.cell(x, head.index(k) + 1, "x" if k in ks else "")
    print(f"  -> NEU angelegt (Zeile {x}): Kacheln {sorted(ks) or 'KEINE'}, Kontakt-Typ {vals[4]}")
    return x
assert str(head[0] or "").strip() == "ID", "data/zuordnung.xlsx: Spalte A muss 'ID' heissen"
def vorschlag(name):
    s = name.lower().replace("ä","ae").replace("ö","oe").replace("ü","ue").replace("ß","ss")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50].strip("-")
for i, r in enumerate(src.iter_rows(min_row=3, values_only=True), 3):
    if not r[2]: continue
    i_d = str(r[10] or "").strip() if len(r) > 10 else ""
    if not i_d:
        kurz = re.split(r"\s[–-]\s|:\s", str(r[2]).replace("\n", " ").strip())[0]
        print(f"Zeile {i}: keine ID in Spalte K – bitte eintragen (Vorschlag: {vorschlag(kurz)}). Übersprungen."); continue
    kurzname = re.split(r"\s[–-]\s|:\s", str(r[2]).replace("\n", " ").strip())[0]
    # Ausloeser nur aus Kategorie, Problemlagen-Stichworten und Namen (nicht aus Freitext-Beschreibung/Zielgruppe): praeziser
    text = " ".join(str(x) for x in (r[0], r[1], kurzname) if x).lower().replace("jugendsozialarbeit & care leaver", "jugendsozialarbeit")
    hit = [g for g, (rx, _) in G.items() if re.search(rx, text)]
    if "schutzkonzept" in hit and "schule" in hit and "schule, ausbildung" not in str(r[0]).lower(): hit.remove("schule")
    words = {w for g in hit for w in G[g][1].split()}
    row = zeile_finden(i_d, r)
    words = sorted({w for w in words | set(BASIS.split()) | set(NACH_TYP.get(zws.cell(row, 4).value, "").split()) if w not in STOP})
    c = zws.cell(row, cols["Schlagworte (für die Suche)"], " ".join(words)); c.alignment = Alignment(wrap_text=True, vertical="top")
    print(f"Zeile {i}: {', '.join(hit) or '(keine Gruppe)'} -> {len(words)} Schlagworte"); n += 1
zwb.save(ROOT/"data/zuordnung.xlsx"); print(f"{n} Angebote aktualisiert")
