#!/usr/bin/env python3
"""Automatische Pflege nach der monatlichen Quellenpruefung (laeuft nach scripts/pruefung.py).

Grundsatz: Eintraege mit Herkunft "manuell" werden NIE geaendert, nur geprueft und gemeldet.
  - manuell = alle Eintraege aus data/angebote.xlsx (Tuebingen) und Zeilen in data/regionen/*.xlsx,
    bei denen in Spalte P ("Herkunft") "manuell" steht.
  - alle anderen freigegebenen Zeilen der Regionsdateien gelten als recherchiert.

Bei recherchierten Eintraegen wird automatisch uebernommen:
  1. Dauerhafter Umzug der Webadresse (nur 301/308) innerhalb derselben Domain -> Adresse in Spalte H ersetzen.
     Umzug auf eine fremde Domain wird nur vorgeschlagen (abgelaufene Domains leiten oft auf fremde Seiten weiter).
  2. Webseite drei Laeufe in Folge nicht erreichbar -> Hinweis in Spalte Q (erscheint in der App),
     das Angebot bleibt sichtbar. Ist die Seite wieder erreichbar, wird der Hinweis entfernt.
Sonst wird nichts geaendert (keine Telefonnummern, keine Zeiten, kein Pruefstatus).

War der Pruefungslauf unzuverlaessig (viele Abrufe gescheitert), wird nichts geaendert.
Ergebnis: geaenderte Excel-Dateien, Abschnitt "Automatische Pflege" im Pruefbericht, Text fuer das GitHub-Issue.
Aufruf: python scripts/auto_pflege.py [--issue PFAD] [--trocken]"""
import argparse, json, re, sys, urllib.parse
from copy import copy
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from pruefung import URL_RE, urls_aus, host   # dieselbe Adresserkennung wie die Pruefung

SPALTE_H, SPALTE_P, SPALTE_Q = 8, 16, 17          # Kontaktdaten, Herkunft, Automatische Pruefung
KOPF_P, KOPF_Q = "Herkunft", "Automatische Prüfung (wird vom System gepflegt)"
TOT_AB = 3                                        # so viele Laeufe in Folge nicht erreichbar -> Hinweis
GESPERRT = (401, 403, 429, 999)

def basis(u):
    """registrierbare Domain, vereinfacht: die letzten zwei Teile (reicht fuer .de/.org/.com usw.)"""
    return ".".join(host(u).split(".")[-2:])

def ohne_schema(u):
    return re.sub(r"^https?://", "", u)

def ersetze_url(text, alt, neu):
    """ersetzt in den Kontaktdaten die Schreibweise, die urls_aus() zu `alt` normalisiert; -> (neuer Text, alt_token, neu_token) oder None"""
    for m in URL_RE.finditer(text or ""):
        tok = m.group(1).rstrip(".")
        if "@" in tok: continue
        norm = tok if tok.lower().startswith("http") else "https://" + tok
        if norm != alt: continue
        ziel = neu if tok.lower().startswith("http") else ohne_schema(neu)
        p = urllib.parse.urlparse(neu)
        if not tok.endswith("/") and p.path == "/" and not p.query and not p.fragment:
            ziel = ziel.rstrip("/")                # nur "/" nach der Domain -> weglassen wie bisher
        if ziel == tok: return None
        start, ende = m.start(1), m.start(1) + len(tok)
        return text[:start] + ziel + text[ende:], tok, ziel
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue", default="", help="Datei fuer den Text des GitHub-Issues")
    ap.add_argument("--trocken", action="store_true", help="nur berichten, nichts speichern")
    a = ap.parse_args()
    if not (ROOT / "data/pruefstand.json").exists(): sys.exit("data/pruefstand.json fehlt – zuerst scripts/pruefung.py laufen lassen")
    stand = json.load(open(ROOT / "data/pruefstand.json", encoding="utf-8"))
    S, heute = stand["urls"], stand["stand"]
    D = json.load(open(ROOT / "web/data/angebote.json", encoding="utf-8"))
    name = {x["id"]: x["name"] for x in D["angebote"]}
    kontakt = {x["id"]: x.get("kontakt", "") for x in D["angebote"]}
    nummern_fehlt = stand.get("nummern_fehlt", {})
    uebernommen, hinweis_neu, hinweis_weg, vorschlaege, manuell_melden = [], [], [], [], []
    region_ids, manuell_ids = set(), set()
    unzuverlaessig = stand.get("unzuverlaessig", False)

    def befunde_manuell(i, urls):
        out = []
        for u in urls:
            s = S.get(u)
            if not s: continue
            if s.get("umzug"): out.append(f"Webadresse dauerhaft umgezogen: {u} → {s['umzug']}")
            elif s.get("final") and host(s["final"]) != host(u) and 200 <= s.get("status", 0) < 400: out.append(f"Weiterleitung auf andere Domain: {u} → {s['final']}")
            if s.get("fehlschlaege", 0) >= 2 and s.get("status") not in GESPERRT: out.append(f"Webseite {s['fehlschlaege']} Läufe in Folge nicht erreichbar: {u}")
        if i in nummern_fehlt: out.append("Telefonnummer nicht auf der Webseite gefunden: " + ", ".join(nummern_fehlt[i]))
        return out

    for f in sorted((ROOT / "data/regionen").glob("*.xlsx")):
        wb = load_workbook(f); ws = wb["Übersicht"]
        geaendert = []                               # (zeile, spalte)
        if ws.cell(2, SPALTE_P).value != KOPF_P or ws.cell(2, SPALTE_Q).value != KOPF_Q:
            for sp, kopf in ((SPALTE_P, KOPF_P), (SPALTE_Q, KOPF_Q)):
                if ws.cell(2, sp).value != kopf:
                    c = ws.cell(2, sp); c.value = kopf; c._style = copy(ws.cell(2, 15)._style); geaendert.append((2, sp))
        for z in range(3, ws.max_row + 1):
            i = str(ws.cell(z, 11).value or "").strip()
            if not i or not ws.cell(z, 3).value: continue
            region_ids.add(i)
            if not str(ws.cell(z, 14).value or "").strip().lower().startswith("freigegeben"): continue
            text = str(ws.cell(z, SPALTE_H).value or "")
            urls = urls_aus(text)
            if str(ws.cell(z, SPALTE_P).value or "").strip().lower().startswith("manuell"):
                manuell_ids.add(i)
                b = befunde_manuell(i, urls)
                if b: manuell_melden.append((i, f.name, b))
                continue
            if unzuverlaessig: continue
            # 1. Umzug
            for u in urls:
                s = S.get(u, {})
                ziel = s.get("umzug", "")
                if not ziel: continue
                if basis(ziel) == basis(u):
                    r = ersetze_url(text, u, ziel)
                    if r:
                        text, alt_t, neu_t = r
                        ws.cell(z, SPALTE_H).value = text; geaendert.append((z, SPALTE_H))
                        uebernommen.append((i, f"Webadresse {alt_t} → {neu_t}"))
                else:
                    vorschlaege.append((i, f"Webadresse leitet dauerhaft auf eine andere Domain weiter: {u} → {ziel}. Bitte prüfen und ggf. in Spalte H übernehmen."))
            # 2. Erreichbarkeit -> Hinweis in Spalte Q
            tot = [u for u in urls if S.get(u, {}).get("fehlschlaege", 0) >= TOT_AB and S[u].get("status") not in GESPERRT]
            alt_q = str(ws.cell(z, SPALTE_Q).value or "").strip()
            if tot:
                zuletzt = max((S[u].get("geprueft", "") for u in tot), default="")
                seit = f" (zuletzt erreichbar {zuletzt[5:7]}/{zuletzt[:4]})" if len(zuletzt) >= 7 else ""
                neu_q = (f"Die Webseite {ohne_schema(tot[0])} war bei den letzten automatischen Prüfungen nicht erreichbar{seit}. "
                         "Telefon und Mail können trotzdem funktionieren.")
                if neu_q != alt_q:
                    ws.cell(z, SPALTE_Q).value = neu_q; geaendert.append((z, SPALTE_Q))
                    if not alt_q: hinweis_neu.append((i, f"Hinweis gesetzt: {ohne_schema(tot[0])} nicht erreichbar"))
            elif alt_q and urls and all(S.get(u, {}).get("fehlschlaege", 1) == 0 for u in urls):
                ws.cell(z, SPALTE_Q).value = None; geaendert.append((z, SPALTE_Q))
                hinweis_weg.append((i, "Webseite wieder erreichbar, Hinweis entfernt"))
        if geaendert and not a.trocken:
            wb.save(f)
            # Kontrolle: nur die gewollten Zellen haben sich geaendert
            nach = load_workbook(f)["Übersicht"]
            erlaubt = set(geaendert)
            for z in range(1, max(ws.max_row, nach.max_row) + 1):
                for sp in range(1, max(ws.max_column, nach.max_column) + 1):
                    if (z, sp) in erlaubt: continue
                    if nach.cell(z, sp).value != ws.cell(z, sp).value: sys.exit(f"FEHLER: {f.name} Zelle {z}/{sp} unerwartet verändert")
            print(f"{f.name}: {len(geaendert)} Zellen geändert")

    # Tuebinger Eintraege (data/angebote.xlsx) sind immer manuell
    for i in name:
        if i in region_ids: continue
        manuell_ids.add(i)
        b = befunde_manuell(i, urls_aus(kontakt[i]))
        if b: manuell_melden.append((i, "angebote.xlsx (Tübingen)", b))

    nm = lambda i: f"`{i}` {name.get(i, '')[:70]}"
    teile = ["## Automatische Pflege", ""]
    if unzuverlaessig:
        teile += ["Der Prüfungslauf war unzuverlässig (sehr viele Abrufe gescheitert). **Es wurde nichts automatisch geändert.**", ""]
    teile += [f"### Automatisch übernommen ({len(uebernommen) + len(hinweis_neu) + len(hinweis_weg)})",
              "Nur bei recherchierten Einträgen. Die App zeigt die Änderungen nach dem nächsten Deploy.", ""]
    teile += [f"- {nm(i)}: {t}" for i, t in uebernommen + hinweis_neu + hinweis_weg] or ["- nichts"]
    teile += ["", f"### Vorschläge, die du prüfen solltest ({len(vorschlaege)})", "Recherchierte Einträge, bei denen eine Änderung nicht automatisch übernommen wurde.", ""]
    teile += [f"- {nm(i)}: {t}" for i, t in vorschlaege] or ["- keine"]
    teile += ["", f"### Deine manuellen Einträge – nur geprüft, nichts geändert ({len(manuell_melden)} von {len(manuell_ids)} mit Befund)",
              "Diese Einträge werden nie automatisch geändert. Bitte selbst prüfen und bei Bedarf in der genannten Datei korrigieren.", ""]
    for i, datei, b in manuell_melden:
        teile.append(f"- {nm(i)} ({datei})")
        teile += [f"  - {x}" for x in b]
    if not manuell_melden: teile.append("- keine Auffälligkeiten")
    abschnitt = "\n".join(teile) + "\n"
    bericht = ROOT / "pruefbericht" / f"{heute[:7]}.md"
    if bericht.exists() and not a.trocken:
        alt = bericht.read_text(encoding="utf-8").split("## Automatische Pflege")[0].rstrip() + "\n\n"
        bericht.write_text(alt + abschnitt, encoding="utf-8")
    if a.issue:
        kopf = [f"Automatische Quellenprüfung vom {heute[8:10]}.{heute[5:7]}.{heute[:4]}.", "",
                f"- Automatisch übernommen: **{len(uebernommen) + len(hinweis_neu) + len(hinweis_weg)}**",
                f"- Vorschläge zum Prüfen: **{len(vorschlaege)}**",
                f"- Manuelle Einträge mit Befund (nicht geändert): **{len(manuell_melden)}**", "",
                f"Vollständiger Bericht (inklusive geänderter Seiteninhalte und fehlender Telefonnummern bei recherchierten Einträgen): `pruefbericht/{heute[:7]}.md`", ""]
        Path(a.issue).write_text("\n".join(kopf) + abschnitt, encoding="utf-8")
    print(f"übernommen {len(uebernommen)}, Hinweise +{len(hinweis_neu)}/-{len(hinweis_weg)}, Vorschläge {len(vorschlaege)}, manuell gemeldet {len(manuell_melden)} von {len(manuell_ids)}")

if __name__ == "__main__":
    main()
