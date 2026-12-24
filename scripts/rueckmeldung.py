#!/usr/bin/env python3
"""Rückmeldungen der Landratsämter (ausgefüllte Prüfblätter) prüfen und automatisch in die Daten übernehmen.

Aufruf:
  python scripts/rueckmeldung.py DATEI.xlsx [weitere …]                 -> Eingangsprüfung + Vorschau, ändert nichts
  python scripts/rueckmeldung.py DATEI.xlsx [weitere …] --uebernehmen   -> übernimmt alles Eindeutige und baut die App-Daten neu
  Zusätzlich (für GitHub):  --verschieben  verschiebt jede Datei danach nach erledigt/ bzw. fehler/ (neben eingang/)
                            --issue PFAD   schreibt den Text für die Benachrichtigung

Eingangsprüfung: Eine Datei mit Fehlern (nicht lesbar, altes Format, Kreis unbekannt, Blätter oder Spalten verändert)
wird komplett zurückgewiesen – nichts daraus wird übernommen. Kleinere Mängel (fehlende Stelle, unbekannter Auswahlwert,
neues Angebot ohne Thema) sind Warnungen: Der Rest wird übernommen, der Mangel steht in der Auswertung.

Übernommen wird (die Angaben der Fachstellen gelten als geprüft):
  Kontakt in Spalte D geändert        -> ersetzt die Kontaktdaten (Spalte H) des Angebots
  Erreichbarkeit in Spalte E geändert -> ersetzt die Zeiten (Spalte G)
  "Stimmt so"                         -> Konfidenz (Spalte M) = "hoch – bestätigt durch <Stelle> am <Datum>"
  "Gibt es nicht mehr"                -> Prüfstatus (Spalte N) = "entfernt …" (verschwindet aus der App, bleibt in der Datei)
  Blatt "Neue Angebote"               -> neue, freigegebene Zeile in data/regionen/<Kreis>_Rueckmeldungen.xlsx
Nicht automatisch (steht in der Auswertung): "Sonstige Anmerkung", "Nicht in unserem Kreis", "Wissen wir nicht",
  Antworten im Blatt "Fehlende Angebote", Änderungen ohne Telefon/Mail/Webseite.
Tübinger Einträge (data/angebote.xlsx): Kontakt und Zeiten werden übernommen; Spalten M/N gibt es dort nicht."""
import argparse, datetime, os, re, shutil, subprocess, sys
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from regionen import REGIONEN

THEMEN = {"Sofort-Hilfe / Notfall": "SOFORT", "Psyche": "PSYCHE", "Familie": "FAMILIE", "Gewalt, Missbrauch": "GEWALT", "Mobbing, Diskriminierung": "MOBBING",
          "Liebe, Sexualität, Schwangerschaft": "LIEBE", "Geld, Schulden, Wohnen": "GELD", "Schule, Ausbildung, Arbeit": "SCHULE", "Sucht": "SUCHT",
          "Jugendamt, Recht": "RECHT", "Besondere Lebenslage (z. B. Migration)": "LEBENSLAGE"}
KONTAKTWEG = {"persönlich vor Ort": "persönlich", "telefonisch / online": "online/telefonisch", "beides": "beides"}
ANTWORTEN = {"Stimmt so", "Korrigiert (direkt in der Zeile)", "Gibt es nicht mehr", "Nicht in unserem Kreis", "Wissen wir nicht"}
BLAETTER = ["Anleitung", "Angebote prüfen", "Fehlende Angebote", "Neue Angebote"]
KOPF_ANGEBOTE = ["Nr.", "Priorität", "Angebot und Träger", "Kontakt – bei Bedarf direkt hier korrigieren", "Erreichbarkeit – bei Bedarf hier korrigieren",
                 "Unsere Frage an Sie", "Ihre Bestätigung ▼", "Sonstige Anmerkung", "ID", "Kontakt (Original)", "Erreichbarkeit (Original)"]
VORLAGE = ROOT / "data/regionen/DE_Bundesweit_Ergaenzung2_Entwurf.xlsx"   # nur für die Spaltenköpfe neuer Dateien
heute = datetime.date.today().strftime("%d.%m.%Y")
TMP = ROOT / ".rueckmeldung_zwischenablage"   # Zwischendateien beim Speichern (wird danach wieder entfernt)

def t(v): return str(v or "").strip()
def norm(v): return re.sub(r"\s+", " ", t(v))
def hat_kontakt(k): return bool(re.search(r"(?<!\d)\d[\d /-]{4,}\d|@|www\.|https?://|\.de\b|\.org\b|\.com\b", k or ""))
def short(c): return re.split(r"\s[–-]\s|:\s", c.replace("\n", " ").strip())[0][:80]

INDEX = {}
def index_aufbauen():
    for f in sorted((ROOT / "data/regionen").glob("*.xlsx")):
        for z, r in enumerate(load_workbook(f, read_only=True)["Übersicht"].iter_rows(min_row=3, values_only=True), 3):
            if len(r) > 10 and t(r[10]): INDEX[t(r[10])] = (f, z, False)
    for z, r in enumerate(load_workbook(ROOT / "data/angebote.xlsx", read_only=True)["Übersicht"].iter_rows(min_row=3, values_only=True), 3):
        if len(r) > 10 and t(r[10]): INDEX[t(r[10])] = (ROOT / "data/angebote.xlsx", z, True)

def lies(pfad):
    """-> (info, zeilen, luecken, neue, fehler, warnungen). Bei Fehlern sind die übrigen Werte leer."""
    fehler, warn = [], []
    if pfad.suffix.lower() != ".xlsx": return None, [], [], [], [f"keine Excel-Datei (.xlsx), sondern „{pfad.suffix}“ – bitte als .xlsx speichern lassen"], []
    try: wb = load_workbook(pfad)
    except Exception as ex: return None, [], [], [], [f"Datei lässt sich nicht öffnen ({type(ex).__name__}) – evtl. beschädigt oder passwortgeschützt"], []
    fehlend = [b for b in BLAETTER if b not in wb.sheetnames]
    if fehlend: return None, [], [], [], [f"Blätter fehlen oder wurden umbenannt: {', '.join(fehlend)}"], []
    kopf = [t(c.value) for c in wb["Angebote prüfen"][1]][:len(KOPF_ANGEBOTE)]
    if "Kontakt (Original)" not in kopf: return None, [], [], [], ["altes Prüfblatt-Format (vor dem 24.12.2026) – bitte das aktuelle Prüfblatt verwenden"], []
    if kopf != KOPF_ANGEBOTE: return None, [], [], [], ["Spalten im Blatt „Angebote prüfen“ wurden verändert (verschoben, gelöscht oder umbenannt)"], []
    m = re.search(r"kreis[:\s]+(\w+)", wb.properties.keywords or "")      # LibreOffice macht aus "kreis:08415" gern "kreis 08415"
    kreis = m.group(1) if m else next((k for k, v in REGIONEN.items() if v == t(wb["Anleitung"].cell(2, 2).value)), None)
    if not kreis and "Bundesweit" in t(wb["Anleitung"].cell(2, 2).value): kreis = "DE"
    if not kreis or (kreis != "DE" and kreis not in REGIONEN): return None, [], [], [], ["Kreis des Prüfblatts nicht erkennbar"], []
    info = {"stelle": "", "datum": "", "rueckfragen": "", "kreis": kreis, "kreisname": REGIONEN.get(kreis, "bundesweit")}
    for r in wb["Anleitung"].iter_rows(values_only=True):
        if r and len(r) > 2 and r[1]:
            b = t(r[1]); v = r[2]; v = v.strftime("%d.%m.%Y") if hasattr(v, "strftime") else t(v)
            if b.startswith("Ausgefüllt von"): info["stelle"] = v
            elif b.startswith("Datum"): info["datum"] = v
            elif b.startswith("Dienstliche Rückfragen"): info["rueckfragen"] = v
    if not info["stelle"]: warn.append("„Ausgefüllt von“ ist leer – als Quelle steht „Landratsamt (ohne Angabe)“"); info["stelle"] = "Landratsamt (ohne Angabe)"
    if not info["datum"]: warn.append("Datum fehlt – heutiges Datum verwendet"); info["datum"] = heute
    zeilen = []
    for nr, r in enumerate(wb["Angebote prüfen"].iter_rows(min_row=2, values_only=True), 2):
        if not r or not t(r[8]): continue
        e = {"id": t(r[8]), "name": t(r[2]).split("\n")[0], "kontakt": t(r[3]), "zeiten": t(r[4]), "antwort": t(r[6]), "sonst": t(r[7]),
             "kontakt_alt": t(r[9]), "zeiten_alt": t(r[10])}
        if e["antwort"] and e["antwort"] not in ANTWORTEN:
            warn.append(f"Zeile {nr} ({e['name']}): unbekannte Antwort „{e['antwort']}“ – wie „ohne Antwort“ behandelt"); e["antwort"] = ""
        if e["id"] not in INDEX: warn.append(f"Zeile {nr}: ID {e['id']} ({e['name']}) gibt es in den Daten nicht mehr – übersprungen"); continue
        zeilen.append(e)
    if not zeilen: fehler.append("Blatt „Angebote prüfen“ enthält keine lesbaren Angebote")
    luecken = [(t(r[1]), t(r[3]), t(r[4])) for r in wb["Fehlende Angebote"].iter_rows(min_row=2, values_only=True) if r and len(r) > 4 and (t(r[3]) or t(r[4]))]
    neue = []
    for nr, r in enumerate(wb["Neue Angebote"].iter_rows(min_row=2, values_only=True), 2):
        w = [t(x) for x in list(r or []) + [None] * 12][:12]
        if not any(w): continue
        if not w[0]: warn.append(f"Neue Angebote, Zeile {nr}: ohne Namen – übersprungen ({' | '.join(x for x in w if x)[:80]})"); continue
        for sp, erlaubt, was in ((8, THEMEN, "Thema"), (9, THEMEN, "2. Thema"), (10, KONTAKTWEG, "Kontaktweg")):
            if w[sp] and w[sp] not in erlaubt: warn.append(f"Neue Angebote, „{w[0]}“: unbekannter Wert bei {was} „{w[sp]}“ – ignoriert"); w[sp] = ""
        if not w[8] and not w[9]: warn.append(f"Neue Angebote, „{w[0]}“: kein Thema gewählt – nur über die Suche auffindbar")
        neue.append(w)
    return info, zeilen, luecken, neue, fehler, warn

def kontaktblock(adr, tel, mail, web):
    teile = [adr] if adr else []
    teile += [f"Tel.: {x.strip()}" for x in re.split(r"[;\n]", tel) if x.strip()]
    if mail: teile.append(f"Mail: {mail}")
    if web: teile.append(re.sub(r"^https?://", "", web))
    return "\n".join(teile)

def rueckmeldungsdatei(kreis, kreisname):
    name = f"{kreis}_{kreisname.replace(' ', '_')}_Rueckmeldungen.xlsx" if kreis != "DE" else "DE_Bundesweit_Rueckmeldungen.xlsx"
    pfad = ROOT / "data/regionen" / name
    if pfad.exists(): return pfad, load_workbook(pfad)
    wb = load_workbook(VORLAGE)            # Vorlage kopieren (Spaltenköpfe, Formate), Daten entfernen
    for n in list(wb.sheetnames):
        if n not in ("Übersicht", "Zuordnung"): del wb[n]
    ws, z = wb["Übersicht"], wb["Zuordnung"]
    if ws.max_row > 2: ws.delete_rows(3, ws.max_row - 2)
    if z.max_row > 1: z.delete_rows(2, z.max_row - 1)
    ws.cell(1, 1).value = f"{kreisname} – Angebote aus Rückmeldungen der Fachstellen (automatisch angelegt)"
    return pfad, wb

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pruefblatt", nargs="+")
    ap.add_argument("--uebernehmen", action="store_true")
    ap.add_argument("--verschieben", action="store_true")
    ap.add_argument("--issue", default="")
    ap.add_argument("--nur-pruefen", action="store_true", help="nur Eingangsprüfung, kurze Ausgabe, schreibt nichts")
    a = ap.parse_args()
    index_aufbauen()
    offen_wb, soll = {}, {}
    def zelle(pfad, blatt, z, sp, wert):
        if pfad not in offen_wb: offen_wb[pfad] = load_workbook(pfad)
        ws = offen_wb[pfad][blatt]
        if norm(ws.cell(z, sp).value) == norm(wert): return False
        ws.cell(z, sp).value = wert; soll.setdefault(pfad, set()).add((blatt, z, sp)); return True
    ergebnisse = []        # (pfad, ok, markdown)
    for p in a.pruefblatt:
        pfad = Path(p)
        info, zeilen, luecken, neue, fehler, warn = lies(pfad)
        if a.nur_pruefen:
            print(f"{'FEHLER' if fehler else 'OK    '} {pfad.name}" + (f" – {fehler[0]}" if fehler else f" ({info['kreisname']}, {len(zeilen)} Angebote, {len(neue)} neue{', ' + str(len(warn)) + ' Hinweise' if warn else ''})"))
            ergebnisse.append((pfad, not fehler, [])); continue
        if fehler:
            md = [f"# Rückmeldung {pfad.name} – ZURÜCKGEWIESEN", "", "Aus dieser Datei wurde **nichts** übernommen:", ""] + [f"- {x}" for x in fehler]
            ergebnisse.append((pfad, False, md)); print("\n".join(md) + "\n"); continue
        quelle = f"Rückmeldung {info['stelle']} vom {info['datum']}"
        auto, offen, neu_liste = [], [], []
        for e in zeilen:
            f, z, tue = INDEX[e["id"]]
            geaendert = []
            if norm(e["kontakt"]) != norm(e["kontakt_alt"]):
                if not hat_kontakt(e["kontakt"]): offen.append(f"`{e['id']}` {e['name']}: neuer Kontakt enthält weder Telefon, Mail noch Webseite – nicht übernommen: „{e['kontakt']}“")
                elif zelle(f, "Übersicht", z, 8, e["kontakt"]): geaendert.append("Kontakt")
            if norm(e["zeiten"]) != norm(e["zeiten_alt"]) and e["zeiten"]:
                if zelle(f, "Übersicht", z, 7, e["zeiten"]): geaendert.append("Erreichbarkeit")
            if e["antwort"] == "Gibt es nicht mehr":
                if tue: offen.append(f"`{e['id']}` {e['name']}: laut Rückmeldung eingestellt – Tübinger Eintrag, bitte in data/angebote.xlsx selbst entfernen")
                elif zelle(f, "Übersicht", z, 14, f"entfernt {heute} ({quelle})"): geaendert.append("entfernt")
            elif e["antwort"] == "Stimmt so" and not tue:
                alt = t((offen_wb.get(f) or load_workbook(f, read_only=True))["Übersicht"].cell(z, 13).value)
                if not alt.startswith("hoch – bestätigt") and zelle(f, "Übersicht", z, 13, f"hoch – bestätigt durch {info['stelle']} am {info['datum']}" + (f" (vorher: {alt})" if alt else "")):
                    geaendert.append("bestätigt")
            if not tue and any(g in geaendert for g in ("Kontakt", "Erreichbarkeit")):
                alt_o = t(offen_wb[f]["Übersicht"].cell(z, 15).value)
                zelle(f, "Übersicht", z, 15, (alt_o + " " if alt_o else "") + f"{' und '.join(g for g in geaendert if g in ('Kontakt', 'Erreichbarkeit'))} am {heute} laut {quelle} aktualisiert.")
            if geaendert: auto.append(f"`{e['id']}` {e['name']}: {', '.join(geaendert)}")
            for wert, text in ((e["antwort"] == "Nicht in unserem Kreis", "laut Rückmeldung nicht für diesen Kreis zuständig"),
                               (e["antwort"] == "Wissen wir nicht", "Fachstelle konnte es nicht beurteilen"), (bool(e["sonst"]), f"Anmerkung: „{e['sonst']}“")):
                if wert: offen.append(f"`{e['id']}` {e['name']}: {text}")
        if neue:
            rf, rwb = rueckmeldungsdatei(info["kreis"], info["kreisname"])
            offen_wb.setdefault(rf, rwb); rwb = offen_wb[rf]; ws, zo = rwb["Übersicht"], rwb["Zuordnung"]
            vorhanden = {norm(e2["name"]).lower() for e2 in zeilen} | {norm(short(t(r[2]))).lower() for r in ws.iter_rows(min_row=3, values_only=True) if r[2]}
            nrs = [int(m.group(1)) for r in ws.iter_rows(min_row=3, values_only=True) for m in [re.match(rf"{info['kreis']}-R(\d+)$", t(r[10] if len(r) > 10 else ""))] if m]
            kopf_z = [t(c.value) for c in zo[1]]
            for (name, traeger, adr, tel, mail, web, fuer, zeiten, th1, th2, weg, beschr) in neue:
                name_s = re.sub(r"\s[–-]\s|:\s", ", ", name)
                if name_s.lower() in vorhanden: offen.append(f"Neues Angebot „{name}“ gibt es schon – nicht doppelt angelegt"); continue
                kontakt = kontaktblock(adr, tel, mail, web)
                if not hat_kontakt(kontakt): offen.append(f"Neues Angebot „{name}“: ohne Telefon, Mail oder Webseite – nicht übernommen"); continue
                kach = [THEMEN[x] for x in (th1, th2) if x in THEMEN]
                n = (max(nrs) + 1) if nrs else 1; nrs.append(n); i_d = f"{info['kreis']}-R{n:02d}"
                z = max(ws.max_row, 2) + 1
                werte = [th1 or "", ", ".join(x for x in (th1, th2) if x), name_s + (f" – {beschr}" if beschr else ""), traeger, weg, info["kreisname"], zeiten,
                         kontakt, fuer, beschr, i_d, quelle, "hoch – Angabe der Fachstelle", f"freigegeben {heute} ({quelle})", None, "Landratsamt", None]
                for sp, w in enumerate(werte, 1): ws.cell(z, sp, w)
                zr = max(zo.max_row, 1) + 1
                zo.cell(zr, 1, z); zo.cell(zr, 2, short(name_s)); zo.cell(zr, 4, KONTAKTWEG.get(weg, "beides"))
                for k in kach: zo.cell(zr, kopf_z.index(k) + 1, "x")
                zo.cell(zr, kopf_z.index("Gebiet (Kreisschlüssel)") + 1, info["kreis"])
                soll.setdefault(rf, set()).add(("neu", 0, 0)); vorhanden.add(name_s.lower())
                neu_liste.append(f"`{i_d}` {name_s} – Themen: {', '.join(kach) or 'keins gewählt (nur über die Suche auffindbar)'}")
        md = [f"# Rückmeldung {info['kreisname']} ({pfad.name})", "", f"- Ausgefüllt von: {info['stelle']}", f"- Datum: {info['datum']}",
              f"- Rückfragen an: {info['rueckfragen'] or '–'}", f"- Ausgewertet am {heute}: " + ("übernommen" if a.uebernehmen else "nur Vorschau, nichts geändert"), ""]
        if warn: md += [f"## Hinweise zur Datei ({len(warn)})", ""] + [f"- {x}" for x in warn] + [""]
        md += [f"## Automatisch übernommen ({len(auto) + len(neu_liste)})", ""] + [f"- {x}" for x in auto] + [f"- neu: {x}" for x in neu_liste]
        if not auto and not neu_liste: md.append("- nichts")
        md += ["", f"## Nicht automatisch möglich – nur zur Kenntnis ({len(offen)})", ""] + ([f"- {x}" for x in offen] or ["- nichts"])
        md += ["", f"## Antworten zu fehlenden Angeboten ({len(luecken)})", ""] + ([f"- {th}: {an or '–'}" + (f" – „{er}“" if er else "") for th, an, er in luecken] or ["- keine"])
        stimmt = sum(1 for e in zeilen if e["antwort"] == "Stimmt so")
        md += ["", f"Bestätigt („Stimmt so“): {stimmt} von {len(zeilen)} Angeboten"]
        ergebnisse.append((pfad, True, md)); print("\n".join(md) + "\n")
    ok = [r for r in ergebnisse if r[1]]; schlecht = [r for r in ergebnisse if not r[1]]
    if a.nur_pruefen: sys.exit(2 if schlecht else 0)
    if not a.uebernehmen:
        print(f"VORSCHAU: {len(ok)} Datei(en) lesbar, {len(schlecht)} zurückgewiesen. Es wurde nichts gespeichert. Zum Übernehmen: --uebernehmen")
        for pfad, _, md in ergebnisse: pfad.with_name(pfad.stem + "_Auswertung.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        sys.exit(2 if schlecht else 0)
    # erst alles in Zwischendateien speichern und prüfen, dann gemeinsam ersetzen (nie halb übernommen)
    fertig = []
    try:
        for pfad, wb in offen_wb.items():
            if pfad not in soll: continue
            TMP.mkdir(exist_ok=True); tmp = TMP / pfad.name
            wb.save(tmp); nach = load_workbook(tmp)
            if pfad.exists() and ("neu", 0, 0) not in soll[pfad]:
                vorher = load_workbook(pfad)
                for blatt in vorher.sheetnames:
                    for row in vorher[blatt].iter_rows():
                        for c in row:
                            if (blatt, c.row, c.column) not in soll[pfad] and nach[blatt].cell(c.row, c.column).value != c.value:
                                raise RuntimeError(f"{pfad.name} {blatt}!{c.coordinate} unerwartet verändert")
            fertig.append((tmp, pfad))
    except Exception as ex:
        shutil.rmtree(TMP, ignore_errors=True)
        sys.exit(f"FEHLER beim Speichern ({ex}) – es wurde nichts übernommen.")
    for tmp, pfad in fertig:
        os.replace(tmp, pfad); print(f"gespeichert: {pfad.relative_to(ROOT)}")
    shutil.rmtree(TMP, ignore_errors=True)
    r = subprocess.run([sys.executable, str(ROOT / "scripts/build_data.py")], capture_output=True, text=True)
    if r.returncode: sys.exit("Build fehlgeschlagen – es wurde gespeichert, aber die App-Daten sind nicht neu gebaut:\n" + r.stderr[-2000:] + r.stdout[-2000:])
    build = (r.stdout or "").strip().splitlines()[-1]
    print("App-Daten neu gebaut:", build)
    # Dateien ablegen und Auswertung schreiben
    for pfad, gut, md in ergebnisse:
        ziel = pfad.parent
        if a.verschieben:
            ziel = pfad.parent.parent / ("erledigt" if gut else "fehler"); ziel.mkdir(exist_ok=True)
            neu = ziel / f"{datetime.date.today().isoformat()}_{pfad.name}"
            shutil.move(str(pfad), neu); pfad = neu
        pfad.with_name(pfad.stem + "_Auswertung.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    if a.issue:
        kopf = [f"{len(ok)} Rückmeldung(en) übernommen, {len(schlecht)} zurückgewiesen. App-Daten: {build}", ""]
        if schlecht: kopf += ["**Zurückgewiesene Dateien liegen in `arbeitsdateien/rueckmeldungen/fehler/` – bitte bei der Fachstelle das aktuelle Prüfblatt anfordern.**", ""]
        Path(a.issue).write_text("\n".join(kopf) + "\n\n---\n\n".join("\n".join(md) for _, _, md in ergebnisse) + "\n", encoding="utf-8")
    print(f"FERTIG: {len(ok)} übernommen, {len(schlecht)} zurückgewiesen.")

if __name__ == "__main__":
    main()
