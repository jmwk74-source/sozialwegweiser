#!/usr/bin/env python3
"""Rückmeldung eines Landratsamts (ausgefülltes Prüfblatt) auswerten und – nur auf Wunsch – sichere Teile übernehmen.

Aufruf:
  python scripts/rueckmeldung.py PFAD/zum/Pruefblatt.xlsx               -> nur Übersicht, ändert nichts
  python scripts/rueckmeldung.py PFAD/zum/Pruefblatt.xlsx --uebernehmen -> übernimmt zusätzlich:
      "Stimmt so"            -> Konfidenz (Spalte M) = "hoch – bestätigt durch <Stelle> am <Datum> (vorher: …)"
      "Gibt es nicht mehr"   -> Prüfstatus (Spalte N) = "entfernt <heute> (laut Rückmeldung <Stelle>)"  -> verschwindet aus der App
      "Korrigiert"           -> NICHT automatisch. Die Korrektur wird in Spalte O (Hinweis) vermerkt, die Übersicht nennt
                                Datei, Zeile und Spalte; die Änderung selbst trägst du von Hand ein (freier Text kann falsch gelesen werden).
      alles andere           -> nur in der Übersicht.
  Tübinger Einträge (data/angebote.xlsx) haben keine Spalten M–O: dort wird nichts geschrieben, nur aufgelistet.
Die Übersicht wird zusätzlich als Markdown neben das Prüfblatt geschrieben (…_Auswertung.md)."""
import argparse, datetime, re, sys
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SP = {"C": 3, "G": 7, "H": 8, "K": 11, "M": 13, "N": 14, "O": 15}
SPALTENNAME = {3: "C (Name)", 7: "G (Zeiten)", 8: "H (Kontaktdaten)", 9: "I (Zielgruppe)", 4: "D (Träger)"}

def wo_steht(i_d):
    """-> (Datei, Zeile, Tübingen?) für eine ID"""
    for f in sorted((ROOT / "data/regionen").glob("*.xlsx")):
        ws = load_workbook(f, read_only=True)["Übersicht"]
        for z, r in enumerate(ws.iter_rows(min_row=3, values_only=True), 3):
            if len(r) > 10 and str(r[10] or "").strip() == i_d: return f, z, False
    ws = load_workbook(ROOT / "data/angebote.xlsx", read_only=True)["Übersicht"]
    for z, r in enumerate(ws.iter_rows(min_row=3, values_only=True), 3):
        if len(r) > 10 and str(r[10] or "").strip() == i_d: return ROOT / "data/angebote.xlsx", z, True
    return None, None, None

def welche_spalte(text):
    """grobe Zuordnung einer Korrektur zur Spalte, nur als Hilfe für dich"""
    t = (text or "").lower()
    if re.search(r"uhr|mo\b|di\b|mi\b|do\b|fr\b|montag|zeiten|erreichbar|sprechstunde", t): return 7
    if re.search(r"tel|mail|@|www|http|adresse|str\.|straße|platz|\b\d{5}\b", t): return 8
    if re.search(r"alter|jahre|zielgruppe|ab \d+", t): return 9
    if re.search(r"träger|verein|e\. ?v\.", t): return 4
    return 8

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pruefblatt")
    ap.add_argument("--uebernehmen", action="store_true")
    a = ap.parse_args()
    pfad = Path(a.pruefblatt)
    wb = load_workbook(pfad)
    if "Angebote prüfen" not in wb.sheetnames: sys.exit("Das ist kein Prüfblatt im neuen Format (Blatt „Angebote prüfen“ fehlt).")
    # Angaben aus der Anleitung
    stelle = datum = rueckfragen = ""
    for r in wb["Anleitung"].iter_rows(values_only=True):
        if r and len(r) > 2 and r[1]:
            if str(r[1]).startswith("Ausgefüllt von"): stelle = str(r[2] or "").strip()
            elif str(r[1]).startswith("Datum"): datum = r[2].strftime("%d.%m.%Y") if hasattr(r[2], "strftime") else str(r[2] or "").strip()
            elif str(r[1]).startswith("Dienstliche Rückfragen"): rueckfragen = str(r[2] or "").strip()
    kreis = wb["Anleitung"].cell(2, 2).value or pfad.stem
    stelle = stelle or "Landratsamt (ohne Angabe)"; datum = datum or "ohne Datum"
    heute = datetime.date.today().strftime("%d.%m.%Y")
    gruppen = {k: [] for k in ("Stimmt so", "Korrigiert – siehe Spalte H", "Gibt es nicht mehr", "Nicht in unserem Kreis", "Wissen wir nicht", "")}
    for r in wb["Angebote prüfen"].iter_rows(min_row=2, values_only=True):
        if not r or not r[8]: continue
        antwort = str(r[6] or "").strip(); korr = str(r[7] or "").strip()
        if antwort not in gruppen: antwort = "Korrigiert – siehe Spalte H" if korr else ""
        if not antwort and korr: antwort = "Korrigiert – siehe Spalte H"
        name = str(r[2] or "").split("\n")[0]
        gruppen[antwort].append((str(r[8]).strip(), name, korr))
    luecken = [(r[1], r[3], r[4]) for r in wb["Fehlende Angebote"].iter_rows(min_row=2, values_only=True) if r and (r[3] or r[4])]
    neue = [r for r in wb["Neue Angebote"].iter_rows(min_row=2, values_only=True) if r and any(r)]

    aenderungen = {}   # Datei -> [(zeile, spalte, neuer Wert)]
    zeilen = [f"# Rückmeldung {kreis}", "", f"- Ausgefüllt von: {stelle}", f"- Datum: {datum}", f"- Rückfragen an: {rueckfragen or '–'}",
              f"- Ausgewertet am {heute}" + (" – sichere Teile übernommen" if a.uebernehmen else " – nur angesehen, nichts geändert"), ""]
    def eintrag(i_d, name):
        f, z, tue = wo_steht(i_d)
        ort = f"{f.name}, Zeile {z}" if f else "nicht gefunden"
        return f, z, tue, f"`{i_d}` {name} ({ort})"
    zeilen += [f"## Korrigiert – bitte von Hand eintragen ({len(gruppen['Korrigiert – siehe Spalte H'])})", ""]
    for i_d, name, korr in gruppen["Korrigiert – siehe Spalte H"]:
        f, z, tue, txt = eintrag(i_d, name)
        sp = welche_spalte(korr)
        zeilen += [f"- {txt}", f"  - Korrektur: „{korr or '(keine Angabe in Spalte H)'}“", f"  - vermutlich Spalte {SPALTENNAME.get(sp, sp)}"]
        if f and not tue: aenderungen.setdefault(f, []).append((z, SP["O"], ("anhaengen", f"Rückmeldung {stelle} vom {datum}: „{korr}“ – noch eintragen.")))
    zeilen += ["", f"## Gibt es nicht mehr ({len(gruppen['Gibt es nicht mehr'])})", ""]
    for i_d, name, korr in gruppen["Gibt es nicht mehr"]:
        f, z, tue, txt = eintrag(i_d, name)
        zeilen.append(f"- {txt}" + (f" – Bemerkung: „{korr}“" if korr else "") + (" – **Tübingen: bitte selbst entfernen**" if tue else ""))
        if f and not tue: aenderungen.setdefault(f, []).append((z, SP["N"], ("setzen", f"entfernt {heute} (laut Rückmeldung {stelle} vom {datum})")))
    for titel, key in (("Nicht in unserem Kreis", "Nicht in unserem Kreis"), ("Wissen wir nicht", "Wissen wir nicht"), ("Ohne Antwort", "")):
        zeilen += ["", f"## {titel} ({len(gruppen[key])})", ""]
        zeilen += [f"- {eintrag(i, n)[3]}" + (f" – „{k}“" if k else "") for i, n, k in gruppen[key]] or ["- keine"]
    zeilen += ["", f"## Stimmt so ({len(gruppen['Stimmt so'])})", ""]
    for i_d, name, korr in gruppen["Stimmt so"]:
        f, z, tue, txt = eintrag(i_d, name)
        zeilen.append(f"- {txt}")
        if f and not tue: aenderungen.setdefault(f, []).append((z, SP["M"], ("bestaetigt", f"hoch – bestätigt durch {stelle} am {datum}")))
    zeilen += ["", f"## Fehlende Angebote – Antworten ({len(luecken)})", ""]
    zeilen += [f"- {t}: {antw or '–'}" + (f" – „{erg}“" if erg else "") for t, antw, erg in luecken] or ["- keine"]
    zeilen += ["", f"## Neue Angebote ({len(neue)}) – bitte prüfen und als neue Zeile in die Regionsdatei übernehmen", ""]
    zeilen += ["- " + " | ".join(str(x) for x in r if x) for r in neue] or ["- keine"]

    if a.uebernehmen and aenderungen:
        for f, liste in aenderungen.items():
            wbf = load_workbook(f); ws = wbf["Übersicht"]
            vorher = [[c.value for c in row] for row in ws.iter_rows()]
            for z, sp, (art, wert) in liste:
                alt = ws.cell(z, sp).value
                if art == "anhaengen": ws.cell(z, sp).value = (str(alt).rstrip() + " " if alt else "") + wert
                elif art == "bestaetigt":
                    if str(alt or "").startswith("hoch – bestätigt"): continue
                    ws.cell(z, sp).value = wert + (f" (vorher: {alt})" if alt else "")
                else: ws.cell(z, sp).value = wert
            wbf.save(f)
            # Kontrolle: nur die gewollten Zellen geändert
            nach = load_workbook(f)["Übersicht"]; erlaubt = {(z, sp) for z, sp, _ in liste}
            for zi, row in enumerate(vorher, 1):
                for si, v in enumerate(row, 1):
                    if (zi, si) not in erlaubt and nach.cell(zi, si).value != v: sys.exit(f"FEHLER: {f.name} Zelle {zi}/{si} unerwartet verändert")
            print(f"{f.name}: {len(liste)} Zellen in Spalte M/N/O geändert")
        zeilen.insert(7, f"**Übernommen:** {sum(len(v) for v in aenderungen.values())} Zellen in {len(aenderungen)} Datei(en). Danach: `python scripts/build_data.py`.")
        zeilen.insert(8, "")
    md = pfad.with_name(pfad.stem + "_Auswertung.md")
    md.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("\n".join(zeilen))
    print(f"\nÜbersicht gespeichert: {md}")
    if not a.uebernehmen and aenderungen:
        print("Es wurde nichts geändert. Zum Übernehmen der sicheren Teile denselben Befehl mit --uebernehmen ausführen.")

if __name__ == "__main__":
    main()
