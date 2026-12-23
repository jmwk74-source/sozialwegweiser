#!/usr/bin/env python3
"""Monatliche Quellenpruefung (nur Lesen, aendert keine Angebotsdaten; die Uebernahme macht scripts/auto_pflege.py).

Liest web/data/angebote.json, ruft alle Webadressen aus den Kontaktdaten ab und vergleicht mit dem letzten Lauf
(data/pruefstand.json). Ergebnis: pruefbericht/JJJJ-MM.md (Liste mit Auffaelligkeiten) und aktualisierter Pruefstand.
Meldet: Seite nicht erreichbar (erst ab dem 2. Fehlschlag in Folge), Weiterleitung auf andere Domain, Seiteninhalt
geaendert, Telefonnummer nicht mehr auf der Seite gefunden (nur Hinweis: die Nummer kann auch auf einer Unterseite stehen).
Nutzt nur die Standardbibliothek. Aufruf: python scripts/pruefung.py [--max N] [--json PFAD] [--stand PFAD] [--bericht-dir PFAD]"""
import argparse, concurrent.futures as cf, datetime, hashlib, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (compatible; WegweiserHilfe-Pruefung/1.0; +https://github.com/jmwk74-source)"
URL_RE = re.compile(r"(?<![@\w.-])((?:https?://|www\.)[^\s<>\"',;()]+|[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.(?:de|org|net|com|eu|info|online|app|ch|at)(?:/[^\s<>\"',;()]*)?)(?![\w@])", re.I)
TEL_RE = re.compile(r"(?<![\d])(?:\+?49|0)[\d\s/().-]{6,}\d")

def urls_aus(kontakt):
    out = []
    for m in URL_RE.finditer(kontakt or ""):
        u = m.group(1).rstrip(".")
        if "@" in u: continue
        if not u.lower().startswith("http"): u = "https://" + u
        if u not in out: out.append(u)
    return out

def nummern_aus(kontakt):
    out = []
    for m in TEL_RE.finditer(kontakt or ""):
        d = re.sub(r"\D", "", m.group(0))
        if d.startswith("0049"): d = "0" + d[4:]
        elif d.startswith("49") and len(d) > 9: d = "0" + d[2:]
        if len(d) >= 7 and d not in out: out.append(d)
    return out

def text_normal(raw):
    t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    t = html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()

class _Merker(urllib.request.HTTPRedirectHandler):
    """merkt sich die Statuscodes aller Weiterleitungen (301/308 = dauerhaft)"""
    def __init__(self): self.codes = []
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        self.codes.append(code)
        return super().redirect_request(req, fp, code, msg, hdrs, newurl)

def abrufen(url, timeout=25):
    """-> dict(status, final, hash, ziffern, fehler, dauerhaft)  dauerhaft = alle Weiterleitungen waren 301/308"""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*;q=0.5", "Accept-Language": "de"})
    for versuch in (1, 2):
        merker = _Merker()
        opener = urllib.request.build_opener(merker)
        try:
            with opener.open(req, timeout=timeout) as r:
                ctype = r.headers.get("Content-Type", "")
                body = r.read(1_500_000)
                final = r.geturl(); status = r.status
            if "html" in ctype.lower() or "text" in ctype.lower():
                t = text_normal(body.decode(r.headers.get_content_charset() or "utf-8", "replace"))
            else:
                t = ""   # PDF u. a.: nur Erreichbarkeit pruefen
            ziffern = re.sub(r"\D", "", t)
            return {"status": status, "final": final, "hash": hashlib.sha256(t.encode()).hexdigest()[:16] if t else "", "ziffern": ziffern, "fehler": "",
                    "dauerhaft": bool(merker.codes) and all(c in (301, 308) for c in merker.codes)}
        except urllib.error.HTTPError as e:
            return {"status": e.code, "final": url, "hash": "", "ziffern": "", "fehler": f"HTTP {e.code}"}
        except Exception as e:   # Zeitueberschreitung, DNS, TLS ...
            if versuch == 2: return {"status": 0, "final": url, "hash": "", "ziffern": "", "fehler": type(e).__name__}
            time.sleep(3)

def host(u): return urllib.parse.urlparse(u).netloc.lower().removeprefix("www.")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=0, help="nur die ersten N Adressen (Test)")
    ap.add_argument("--json", default=str(ROOT / "web/data/angebote.json"))
    ap.add_argument("--stand", default=str(ROOT / "data/pruefstand.json"))
    ap.add_argument("--bericht-dir", default=str(ROOT / "pruefbericht"))
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()
    heute = datetime.date.today().isoformat()
    D = json.load(open(a.json, encoding="utf-8"))
    regionen = D.get("regionen", {})
    stand_pfad = Path(a.stand)
    alt = json.load(open(stand_pfad, encoding="utf-8")) if stand_pfad.exists() else {"urls": {}}
    # Angebote -> Adressen
    an = {}; alle = {}
    for x in D["angebote"]:
        us = urls_aus(x.get("kontakt", "")); nums = nummern_aus(x.get("kontakt", ""))
        an[x["id"]] = (x, us, nums)
        for u in us: alle.setdefault(u, []).append(x["id"])
    urls = sorted(alle)[: a.max or None]
    print(f"{len(an)} Angebote, {len(urls)} Webadressen")
    # je Domain nur eine Anfrage gleichzeitig und kurze Pause
    nach_host = {}
    for u in urls: nach_host.setdefault(host(u), []).append(u)
    def lauf(h):
        res = {}
        for u in nach_host[h]:
            res[u] = abrufen(u); time.sleep(1.0)
        return res
    neu = {}
    with cf.ThreadPoolExecutor(a.threads) as ex:
        for res in ex.map(lauf, list(nach_host)): neu.update(res)
    # Schutz vor Fehlalarm: scheitern ungewoehnlich viele Abrufe (Netzproblem beim Pruefserver), zaehlt dieser Lauf nicht
    GESPERRT = (401, 403, 429, 999)
    fehl = [u for u in urls if not (200 <= neu[u]["status"] < 400) and neu[u]["status"] not in GESPERRT]
    unzuverlaessig = len(urls) >= 20 and len(fehl) > 0.3 * len(urls)
    if unzuverlaessig: print(f"WARNUNG: {len(fehl)} von {len(urls)} Abrufen gescheitert – Lauf gilt als unzuverlässig, Fehlerzähler bleiben unverändert")
    urls_stand = {}
    probleme = {"tot": [], "weiter": [], "geaendert": [], "gesperrt": []}
    for u in urls:
        n, o = neu[u], alt["urls"].get(u, {})
        ok = 200 <= n["status"] < 400
        if ok: fehlt = 0
        elif unzuverlaessig or n["status"] in GESPERRT: fehlt = o.get("fehlschlaege", 0)   # gesperrt = nicht pruefbar, zaehlt nicht als Ausfall
        else: fehlt = o.get("fehlschlaege", 0) + 1
        s = {"geprueft": heute if ok else o.get("geprueft", ""), "versucht": heute, "status": n["status"], "hash": n["hash"] or o.get("hash", ""),
             "hash_alt": o.get("hash_alt", ""), "geaendert": o.get("geaendert", ""), "fehlschlaege": fehlt, "final": n["final"],
             "umzug": n["final"] if ok and n.get("dauerhaft") and n["final"] != u else ""}
        if ok and n["hash"] and o.get("hash") and n["hash"] != o["hash"]:
            s["hash_alt"] = o["hash"]; s["geaendert"] = heute; probleme["geaendert"].append(u)
        if ok and host(n["final"]) != host(u): probleme["weiter"].append(u)
        if not ok:
            if n["status"] in GESPERRT: probleme["gesperrt"].append(u)
            elif fehlt >= 2: probleme["tot"].append(u)
        urls_stand[u] = s
    # Nummernpruefung
    nummern_fehlt = []
    for i, (x, us, nums) in an.items():
        if not us or not nums: continue
        seiten = [neu[u] for u in us if u in neu and 200 <= neu[u]["status"] < 400 and neu[u]["ziffern"]]
        if not seiten: continue
        gefehlt = [n for n in nums if not any(n in s["ziffern"] or n[1:] in s["ziffern"] for s in seiten)]
        if gefehlt: nummern_fehlt.append((i, gefehlt))
    # Angebotsstatus
    angebote_stand = {}
    for i, (x, us, nums) in an.items():
        daten = [urls_stand[u]["geprueft"] for u in us if u in urls_stand and urls_stand[u]["geprueft"]]
        angebote_stand[i] = {"geprueft": max(daten) if daten else ""}
    stand_pfad.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"stand": heute, "unzuverlaessig": unzuverlaessig, "urls": urls_stand, "angebote": angebote_stand, "nummern_fehlt": {i: g for i, g in nummern_fehlt}}, open(stand_pfad, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    # Bericht
    def zeile(u):
        s = urls_stand[u]
        return "- " + "; ".join(f"`{i}` {an[i][0]['name'][:70]}" for i in alle[u][:3]) + f"\n  {u} (HTTP {s['status'] or 'Fehler'}" + (f", weiter auf {s['final']}" if s["final"] != u else "") + ")"
    teile = [f"# Prüfbericht {heute[:7]}", "",
             f"{len(an)} Angebote, {len(urls)} Webadressen geprüft. Was davon automatisch übernommen wurde und was du prüfen solltest, steht ganz unten unter „Automatische Pflege“.", ""]
    if unzuverlaessig: teile += ["**Achtung: Ungewöhnlich viele Abrufe sind gescheitert. Dieser Lauf gilt als unzuverlässig; es wurde nichts automatisch geändert.**", ""]
    for key, titel, hilfe in [("tot", "Seite nicht erreichbar (mindestens zwei Läufe in Folge)", "Adresse prüfen, Angebot gibt es evtl. nicht mehr oder die Seite ist umgezogen."),
                              ("weiter", "Weiterleitung auf eine andere Domain", "Neue Adresse eintragen oder bestätigen."),
                              ("geaendert", "Seiteninhalt hat sich seit dem letzten Lauf geändert", "Kann harmlos sein (Aktualisierung, Banner). Kontaktdaten und Zeiten stichprobenartig vergleichen."),
                              ("gesperrt", "Seite blockiert automatische Abrufe (403/429)", "Nicht prüfbar, bitte von Hand ansehen, falls das Angebot wichtig ist.")]:
        teile += [f"## {titel} ({len(probleme[key])})", hilfe, ""] + [zeile(u) for u in probleme[key]] + [""]
    teile += [f"## Telefonnummer nicht auf der verlinkten Seite gefunden ({len(nummern_fehlt)})",
              "Nur ein Hinweis: Die Nummer kann auf einer Unterseite stehen. Prüfen bei Einträgen mit Notfall-/Krisenbezug zuerst.", ""]
    for i, g in nummern_fehlt: teile.append(f"- `{i}` {an[i][0]['name'][:70]}: " + ", ".join(g))
    bd = Path(a.bericht_dir); bd.mkdir(parents=True, exist_ok=True)
    (bd / f"{heute[:7]}.md").write_text("\n".join(teile) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in probleme.items()}, "Nummern:", len(nummern_fehlt))

if __name__ == "__main__":
    main()
