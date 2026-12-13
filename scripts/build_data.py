#!/usr/bin/env python3
"""Liest data/angebote.xlsx (Blatt 'Übersicht') + data/zuordnung.xlsx und schreibt web/data/angebote.json."""
import json, re, sys, datetime
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regionen import REGIONEN, BUNDESWEIT, STANDARD
KACHELN = [("SOFORT","Ich brauche sofort Hilfe"),("PSYCHE","Mir geht es psychisch schlecht"),
 ("FAMILIE","Stress zu Hause / in der Familie"),("GEWALT","Gewalt, Missbrauch, Bedrohung"),
 ("MOBBING","Mobbing, Hass, Diskriminierung"),("LIEBE","Liebe, Sexualität, Schwangerschaft"),
 ("GELD","Geld, Schulden, Wohnen"),("SCHULE","Schule, Ausbildung, Arbeit"),("SUCHT","Sucht & Konsum"),
 ("RECHT","Jugendamt, Recht, Strafverfahren"),("LEBENSLAGE","Besondere Lebenslage")]
TYP = {"persönlich":"pers","online/telefonisch":"online","beides":"beides"}
codes = [c for c,_ in KACHELN]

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

zws = load_workbook(ROOT/"data/zuordnung.xlsx")["Zuordnung"]
head = [c.value for c in zws[1]]
gi = head.index("Gebiet (Kreisschlüssel)") if "Gebiet (Kreisschlüssel)" in head else None   # optional, von Hand gepflegt, hat Vorrang
ks = [head.index(h) for h in ("Schlagworte (für die Suche)","Zusatz-Schlagworte (manuell)") if h in head]
zmap = {}
for r in zws.iter_rows(min_row=2, values_only=True):
    if r[0] is None: continue
    zmap[int(r[0])] = {"name":r[1], "typ":r[3], "g":[x for x in re.split(r"[,; ]+", str(r[gi] or "").strip()) if x] if gi is not None else [], "s":" ".join(str(r[j] or "") for j in ks), "k":[c for c in codes if str(r[head.index(c)] or "").strip().lower()=="x"]}

ws = load_workbook(ROOT/"data/angebote.xlsx")["Übersicht"]
out, errors, ids = [], [], set()
for i, r in enumerate(ws.iter_rows(min_row=3, values_only=True), 3):
    if not r[2]: continue
    c, name = str(r[2]).strip(), short(str(r[2]))
    z = zmap.get(i)
    if not z: errors.append(f"Zeile {i}: keine Zuordnung"); continue
    if z["name"] != name: errors.append(f"Zeile {i}: Name passt nicht ('{name}' vs. '{z['name']}')")
    if z["typ"] not in TYP: errors.append(f"Zeile {i}: Kontakt-Typ '{z['typ']}' unbekannt")
    if not z["k"]: errors.append(f"Zeile {i}: keine Kachel")
    i_d = slug(name); n = 2
    while i_d in ids: i_d = f"{slug(name)}-{n}"; n += 1
    ids.add(i_d)
    g = lambda x: str(x).strip() if x else ""
    regional = bool(re.search(r"Tübingen|Rottenburg|Mössingen|Landkreis", g(r[5])))
    # Gebiet: von Hand (Spalte "Gebiet (Kreisschlüssel)") hat Vorrang; sonst aus Spalte F abgeleitet
    kreise = z["g"] or ([STANDARD] + ([BUNDESWEIT] if re.search(r"bundesweit", g(r[5]), re.I) else []) if regional else [BUNDESWEIT])
    for k in kreise:
        if k != BUNDESWEIT and k not in REGIONEN: errors.append(f"Zeile {i}: unbekannter Kreisschlüssel '{k}'")
    cc = c.replace("\n", " "); full = voll(c)
    kurz = anonym(cc[len(full):].lstrip(" –:-")) if cc.startswith(full) else anonym(c)
    out.append({"id":i_d, "name":full, "kurz":kurz, "stichworte":g(r[1]), "traeger":g(r[3]),
      "typ":TYP.get(z["typ"],"beides"), "gebiet":g(r[5]), "zeiten":g(r[6]), "kontakt":anonym(g(r[7])),
      "zielgruppe":g(r[8]), "text":anonym(g(r[9])), "schlag":z["s"], "kacheln":z["k"],
      "h24": h24(g(r[6])),
      "regional": regional, "kreise": kreise})
for a in out:
    if not a["kontakt"] and not a["zeiten"]: print(f"WARNUNG: '{a['name']}' hat weder Kontakt noch Zeiten (Spalte G/H leer)")
if errors:
    print("FEHLER:\n  " + "\n  ".join(errors)); sys.exit(1)
# Reihenfolge: 24/7 zuerst, dann regional, dann alphabetisch
out.sort(key=lambda a: (not a["h24"], not a["regional"], a["name"].lower()))
data = {"erzeugt": datetime.date.today().strftime("%d.%m.%Y"),
        "kacheln":[{"code":c,"name":n} for c,n in KACHELN], "regionen":REGIONEN, "angebote":out}
(ROOT/"web/data").mkdir(parents=True, exist_ok=True)
(ROOT/"web/data/angebote.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(out)} Angebote, {sum(a['h24'] for a in out)} mit 24/7, {sum(a['regional'] for a in out)} regional -> web/data/angebote.json")
