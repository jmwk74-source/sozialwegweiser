#!/usr/bin/env python3
"""Erzeugt web/data/plz.json (Postleitzahl -> Ort + Kreisschluessel) fuer Baden-Wuerttemberg aus den GeoNames-Postleitzahlen (CC BY 4.0).
Aufruf:  python scripts/plz_laden.py            (laedt DE.zip von download.geonames.org)
         python scripts/plz_laden.py DE.zip     (oder eine bereits heruntergeladene DE.zip / DE.txt)"""
import io, json, sys, zipfile, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regionen import REGIONEN

URL = "https://download.geonames.org/export/zip/DE.zip"
ZIEL = Path(__file__).resolve().parent.parent / "web/data/plz.json"

def lesen(quelle):
    if quelle:
        p = Path(quelle); roh = p.read_bytes()
    else:
        print("Lade", URL); roh = urllib.request.urlopen(URL, timeout=60).read()
    if roh[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(roh)) as z: roh = z.read("DE.txt")
    return roh.decode("utf-8").splitlines()

zeilen = lesen(sys.argv[1] if len(sys.argv) > 1 else None)
plz, unbekannt, ohne = {}, {}, 0
for z in zeilen:
    f = z.split("\t")
    if len(f) < 9: continue
    if "Baden" not in f[3] and f[4] != "BW": continue
    code = f[8].strip().zfill(5)
    if not f[8].strip(): ohne += 1; continue
    if code not in REGIONEN: unbekannt[code] = f[7]; continue
    eintraege = plz.setdefault(f[1].strip(), [])
    if [f[2].strip(), code] not in eintraege: eintraege.append([f[2].strip(), code])
if not plz: sys.exit("ABBRUCH: keine Postleitzahlen fuer Baden-Wuerttemberg gefunden (Dateiformat geaendert?).")
ZIEL.parent.mkdir(parents=True, exist_ok=True)
ZIEL.write_text(json.dumps(plz, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{len(plz)} Postleitzahlen, {sum(len(v) for v in plz.values())} Orte -> {ZIEL}")
print("Kreise abgedeckt:", len({c for v in plz.values() for _, c in v}), "von", len(REGIONEN))
if unbekannt: print("WARNUNG: unbekannte Kreisschluessel:", unbekannt)
if ohne: print("WARNUNG: Zeilen ohne Kreisschluessel uebersprungen:", ohne)
for t in ("72074", "89073"):
    print(t, plz.get(t))
