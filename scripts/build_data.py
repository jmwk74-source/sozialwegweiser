#!/usr/bin/env python3
"""Liest data/angebote.xlsx (Blatt 'Übersicht') + data/zuordnung.xlsx und schreibt web/data/angebote.json.
Tuebingen: Uebersicht Spalte K = ID, Zuordnung Spalte A = dieselbe ID (nicht mehr die Zeilennummer)."""
import json, re, sys, datetime, os
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regionen import REGIONEN, BUNDESWEIT, STANDARD
from schlagwortlogik import erzeuge
KACHELN = [("SOFORT","Ich brauche sofort Hilfe"),("PSYCHE","Mir geht es psychisch schlecht"),
 ("FAMILIE","Stress zu Hause / in der Familie"),("GEWALT","Gewalt, Missbrauch, Bedrohung"),
 ("MOBBING","Mobbing, Hass, Diskriminierung"),("LIEBE","Liebe, Sexualität, Schwangerschaft"),
 ("GELD","Geld, Schulden, Wohnen"),("SCHULE","Schule, Ausbildung, Arbeit"),("SUCHT","Sucht & Konsum"),
 ("RECHT","Jugendamt, Recht, Strafverfahren"),("LEBENSLAGE","Besondere Lebenslage")]
TYP = {"persönlich":"pers","online/telefonisch":"online","beides":"beides"}
codes = [c for c,_ in KACHELN]
TYP_KEY = {"persönlich":"persönlich","online/telefonisch":"online/telefonisch","beides":"beides"}

def short(c):
    return re.split(r"\s[–-]\s|:\s", c.replace("\n"," ").strip())[0][:80]
def voll(c):
    """Voller Angebotsname fuer die Anzeige (short() kuerzt auf 80 Zeichen und dient nur dem Abgleich mit zuordnung.xlsx)."""
    return re.split(r"\s[–-]\s|:\s", c.replace("\n"," ").strip())[0]
def anonym(t):
    """Klarnamen der Ombudschaft durch Funktionsbeschreibung ersetzen."""
    t = re.sub(r"Ansprechpartnerin LK TÜ:[^\n]*", "Regionale Ansprechperson Landkreis Tübingen", t)
    return re.sub(r"\n?Mail:\s*silcher@\S+", "", t)
def slug(s):
    s = s.lower().replace("ä","ae").replace("ö","oe").replace("ü","ue").replace("ß","ss")
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")[:50]

def h24(g_text):
    """24/7-Kennzeichen nur, wenn Spalte G 24/7 nennt UND keine Antwortfrist/Teilbereich erwaehnt (Mail-Angebote mit 48-Std.-Antwort zaehlen nicht)."""
    return bool(re.search(r"24/7|rund um die Uhr", g_text, re.I)) and not re.search(r"Antwort|Std\.|Notfallnummer|Mail|Mo|Di", g_text)

def lade_zuordnung(zws):
    """Schluessel der Zuordnung: Spalte A. Kopf 'ID' = stabile ID (Tuebingen, passt zu Spalte K der Uebersicht);
    sonst Zeilennummer der Uebersicht (Regionsdateien)."""
    head = [c.value for c in zws[1]]
    nach_id = str(head[0] or "").strip() == "ID"
    gi = head.index("Gebiet (Kreisschlüssel)") if "Gebiet (Kreisschlüssel)" in head else None   # optional, von Hand gepflegt, hat Vorrang
    ks = [head.index(h) for h in ("Schlagworte (für die Suche)","Zusatz-Schlagworte (manuell)") if h in head]
    zmap = {}
    for r in zws.iter_rows(min_row=2, values_only=True):
        if r[0] is None or not str(r[0]).strip(): continue
        key = str(r[0]).strip() if nach_id else int(r[0])
        if key in zmap: errors.append(f"Zuordnung: Schlüssel '{key}' doppelt")
        zmap[key] = {"name":r[1], "typ":r[3], "g":[x for x in re.split(r"[,; ]+", str(r[gi] or "").strip()) if x] if gi is not None else [], "s":" ".join(str(r[j] or "") for j in ks), "k":[c for c in codes if str(r[head.index(c)] or "").strip().lower()=="x"]}
    return zmap

out, errors, ids = [], [], set()
LANDESWEIT_IDS = {"leuchtlinie"}   # Tuebinger Eintraege, die in ganz Baden-Wuerttemberg gelten
def einlesen(ws, zmap, quelle, region=False):
    """region=True: Regionsdatei; nur Zeilen mit Pruefstatus 'freigegeben...', stabile ID aus Spalte K."""
    for i, r in enumerate(ws.iter_rows(min_row=3, values_only=True), 3):
        if not r[2]: continue
        if region:
            st = str(r[13] or "").strip().lower()
            # Entwuerfe nur lokal zum Testen: ENTWUERFE=1 python scripts/build_data.py (nie fuer die veroeffentlichte Version)
            if not (st.startswith("freigegeben") or (os.environ.get("ENTWUERFE") == "1" and st.startswith("entwurf"))): continue
        c, name = str(r[2]).strip(), short(str(r[2]))
        # Tuebingen: Zuordnung ueber die stabile ID in Spalte K; Regionsdateien: ueber die Zeilennummer
        i_k = str(r[10] or "").strip() if len(r) > 10 else ""
        if not region and not i_k: errors.append(f"{quelle} Zeile {i}: keine ID (Spalte K)"); continue
        z = zmap.get(i if region else i_k)
        if not z: errors.append(f"{quelle} Zeile {i}: keine Zuordnung" + ("" if region else f" für ID '{i_k}'")); continue
        if z["name"] != name: errors.append(f"{quelle} Zeile {i}: Name passt nicht ('{name}' vs. '{z['name']}')")
        if z["typ"] not in TYP: errors.append(f"{quelle} Zeile {i}: Kontakt-Typ '{z['typ']}' unbekannt")
        if not z["k"]: errors.append(f"{quelle} Zeile {i}: keine Kachel")
        if region:
            i_d = str(r[10] or "").strip()
            if not i_d: errors.append(f"{quelle} Zeile {i}: keine ID (Spalte K)"); continue
            if i_d in ids: errors.append(f"{quelle} Zeile {i}: ID '{i_d}' doppelt"); continue
        else:
            i_d = i_k
            if i_d in ids: errors.append(f"{quelle} Zeile {i}: ID '{i_d}' doppelt"); continue
        ids.add(i_d)
        g = lambda x: str(x).strip() if x else ""
        regional = bool(re.search(r"Tübingen|Rottenburg|Mössingen|Landkreis", g(r[5])))
        # Gebiet: von Hand (Spalte "Gebiet (Kreisschlüssel)") hat Vorrang; sonst aus Spalte F abgeleitet
        kreise = z["g"] or ([STANDARD] + ([BUNDESWEIT] if re.search(r"bundesweit", g(r[5]), re.I) else []) if regional else [BUNDESWEIT])
        # "BW" = landesweit: gilt in allen 44 Kreisen; bestimmte Tuebinger Angebote (LANDESWEIT_IDS) ebenfalls
        if "BW" in kreise or i_d in LANDESWEIT_IDS: kreise = sorted(REGIONEN)
        if region:
            if not z["g"]: errors.append(f"{quelle} Zeile {i}: Gebiet (Kreisschlüssel) fehlt")
            regional = kreise != [BUNDESWEIT]
        for k in kreise:
            if k != BUNDESWEIT and k not in REGIONEN: errors.append(f"{quelle} Zeile {i}: unbekannter Kreisschlüssel '{k}'")
        cc = c.replace("\n", " "); full = voll(c)
        kurz = anonym(cc[len(full):].lstrip(" –:-")) if cc.startswith(full) else anonym(c)
        out.append({"id":i_d, "name":full, "kurz":kurz, "stichworte":g(r[1]), "traeger":g(r[3]),
          "typ":TYP.get(z["typ"],"beides"), "gebiet":g(r[5]), "zeiten":g(r[6]), "kontakt":anonym(g(r[7])),
          "zielgruppe":g(r[8]), "text":anonym(g(r[9])), "schlag": z["s"] if (z["s"].strip() or not region) else erzeuge(r[0], r[1], short(c), TYP_KEY.get(z["typ"]) or z["typ"], z["k"]), "kacheln":z["k"],
          "h24": h24(g(r[6])),
          "auto": g(r[16]) if region and len(r) > 16 else "",   # Spalte Q: Hinweis der automatischen Pruefung (scripts/auto_pflege.py)
          "regional": regional, "kreise": kreise})

wbt = load_workbook(ROOT/"data/angebote.xlsx")
einlesen(wbt["Übersicht"], lade_zuordnung(load_workbook(ROOT/"data/zuordnung.xlsx")["Zuordnung"]), "Tübingen")
for f in sorted((ROOT/"data/regionen").glob("*.xlsx")) if (ROOT/"data/regionen").is_dir() else []:
    wr = load_workbook(f)
    before = len(out)
    einlesen(wr["Übersicht"], lade_zuordnung(wr["Zuordnung"]), f.name, region=True)
    print(f"{f.name}: {len(out)-before} freigegebene Angebote übernommen")
for a in out:
    if not a["kontakt"] and not a["zeiten"]: print(f"WARNUNG: '{a['name']}' hat weder Kontakt noch Zeiten (Spalte G/H leer)")
if errors:
    print("FEHLER:\n  " + "\n  ".join(errors)); sys.exit(1)
# letzter erfolgreicher Abruf der Quellseiten (monatliche Pruefung, scripts/pruefung.py)
_ps = ROOT/"data/pruefstand.json"
_stand = json.load(open(_ps, encoding="utf-8")).get("angebote", {}) if _ps.exists() else {}
for a in out:
    d = _stand.get(a["id"], {}).get("geprueft", "")
    a["geprueft"] = f"{d[5:7]}/{d[:4]}" if len(d) >= 7 else ""
# Reihenfolge: 24/7 zuerst, dann regional, dann alphabetisch
out.sort(key=lambda a: (not a["h24"], not a["regional"], a["name"].lower()))
data = {"erzeugt": datetime.date.today().strftime("%d.%m.%Y"),
        "kacheln":[{"code":c,"name":n} for c,n in KACHELN], "regionen":REGIONEN, "angebote":out}
(ROOT/"web/data").mkdir(parents=True, exist_ok=True)
(ROOT/"web/data/angebote.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(out)} Angebote, {sum(a['h24'] for a in out)} mit 24/7, {sum(a['regional'] for a in out)} regional -> web/data/angebote.json")
