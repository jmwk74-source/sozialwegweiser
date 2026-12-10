#!/usr/bin/env python3
"""Erzeugt Suchschlagworte je Angebot und schreibt sie in data/zuordnung.xlsx (Spalte 'Schlagworte (für die Suche)').
Ein Begriffsfeld wird einem Angebot nur zugewiesen, wenn dessen eigener Text (Kategorie, Stichworte, Beschreibung,
Zielgruppe) einen Ausloeser enthaelt. Eigene Ergaenzungen gehoeren in die Spalte 'Zusatz-Schlagworte (manuell)':
sie wird nie ueberschrieben."""
import re
from copy import copy
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parent.parent
G = {  # Name: (Ausloeser-Regex, Suchbegriffe)
"queer": (r"queer|lsbt|lgbt|sexuelle identit|geschlechtliche identit|coming-?out|transgender|transident",
 "lesbisch schwul bisexuell bi trans transgender transident nichtbinär nonbinär inter intergeschlechtlich queer lsbtiq lgbtq homosexuell homophobie transphobie coming-out outing geschlechtsidentität sexuelle orientierung pansexuell asexuell divers regenbogen"),
"suizid": (r"suizid|selbstmord|lebensm",
 "suizid selbstmord lebensmüde nicht mehr leben sterben wollen todeswunsch selbsttötung verzweifelt hoffnungslos kein ausweg"),
"selbstverletzung": (r"selbstverletz|ritzen", "ritzen selbstverletzung sich verletzen schneiden svv"),
"psyche": (r"depress|psychisch|psychiat|psycholog|angst|ängst|trauma|seelisch|psychotherap",
 "depression depressiv traurig niedergeschlagen antriebslos ängste angst panik panikattacken angststörung burnout überfordert psychisch seelisch therapie psychotherapie psychiater psychologe trauma belastet einsam einsamkeit stress schlafprobleme grübeln zwänge"),
"essstörung": (r"essstör|magersucht|bulimie", "essstörung magersucht anorexie bulimie binge hungern abnehmen körperbild übergewicht"),
"sucht": (r"\bsucht|suchtbe|suchtkr|(?<!un)abhängig|alkohol|drogen|cannabis|glücksspiel|konsum",
 "sucht süchtig alkohol trinken saufen drogen cannabis kiffen gras joint koks speed crystal glücksspiel spielsucht wetten zocken handysucht mediensucht rauchen vapen abhängigkeit entzug rausch"),
"gewalt": (r"gewalt|misshandl|zwangsheirat",
 "gewalt schlagen geschlagen prügel misshandlung bedroht drohung bedrohung angst vor übergriff häusliche gewalt partnergewalt zwangsheirat ehre stalking"),
"missbrauch": (r"missbrauch|sexualisierte|cybergrooming|übergriff",
 "missbrauch sexueller missbrauch vergewaltigung belästigung übergriff grenzverletzung sexualisierte gewalt grooming cybergrooming nacktbilder sextortion"),
"mobbing": (r"mobb|ausgrenz|cyber",
 "mobbing gemobbt cybermobbing ausgegrenzt ausgrenzung hänseln beleidigung beleidigt shitstorm hassnachrichten schikane gehänselt"),
"diskriminierung": (r"diskriminier|rassis|antisemit|rechtsextrem|extremis|hass",
 "diskriminierung rassismus rassistisch antisemitismus rechtsextrem nazi islamfeindlich muslimfeindlich sexismus benachteiligung hass hetze ausstieg radikalisierung extremismus"),
"familie": (r"famil|eltern|erziehung|geschwister",
 "familie eltern streit zuhause scheidung trennung mama papa stiefeltern patchwork pubertät erziehung geschwister hausregeln rausgeschmissen konflikt"),
"trauer": (r"trauer|todesfall|sterbe|verstorben", "trauer tod gestorben verlust beerdigung todesfall schwer krank"),
"schulden": (r"schulden|insolvenz|pfänd", "schulden handyvertrag inkasso mahnung schufa pfändung insolvenz kredit pleite"),
"geld": (r"finanz|geld|armut|bürgergeld", "geld finanzen bürgergeld bafög miete kosten taschengeld armut geldsorgen"),
"wohnen": (r"wohnungslos|obdach|wohnungsnot|wohnraum|wohnen",
 "wohnung wohnen obdachlos wohnungslos rausgeworfen kein zuhause übernachten schlafplatz auszug ausziehen wohnungssuche wg"),
"schule": (r"schule|schüler|ausbildung|berufs|berufl|arbeitslos|arbeitsmarkt|job",
 "schule schulstress lehrer schulabbruch schwänzen schulverweigerung noten prüfung abschluss ausbildung lehre praktikum job arbeit arbeitslos bewerbung berufswahl jobcenter nachhilfe abitur ausbildungsplatz"),
"sexualität": (r"sexualität|sexuelle gesundheit|sexualpäd|verhütung|schwanger|\bsti\b|\bhiv\b|pille",
 "sex sexualität verhütung pille kondom schwanger schwangerschaft schwangerschaftsabbruch abtreibung periode pille danach geschlechtskrankheit hiv aids körper erstes mal aufklärung"),
"liebe": (r"liebe|beziehung|freundschaft",
 "liebe liebeskummer beziehung beziehungsprobleme verliebt freund freundin eifersucht trennung freundschaft toxische beziehung"),
"migration": (r"migra|flucht|geflüchtet|asyl|integration|ausländ",
 "migration flucht flüchtling geflüchtet asyl ausländer aufenthalt aufenthaltstitel duldung deutschkurs sprache integration einbürgerung herkunft ukraine syrien dolmetscher übersetzung familiennachzug"),
"autismus": (r"autis|adhs|neurodiv|asperger", "autismus autist asperger adhs ads neurodivers neurodivergent"),
"behinderung": (r"behinder|inklusion|teilhabe|beeinträchtig", "behinderung beeinträchtigung inklusion schwerbehindert nachteilsausgleich rollstuhl legasthenie teilhabe eingliederungshilfe"),
"careleaver": (r"care.?leaver|wohngruppe|pflegefamilie|heimerziehung",
 "heim wohngruppe pflegefamilie pflegekind care leaver volljährig nachbetreuung verselbständigung jugendhilfe betreuung"),
"recht": (r"jugendamt|jugendhilfe|ombud|jugendschutz|strafverfahren|polizei|gericht|anwalt|rechtliche",
 "jugendamt recht rechte polizei anzeige gericht strafe straftat jugendgericht anwalt beschwerde ombudsstelle widerspruch sorgerecht inobhutnahme jugendschutz"),
"medien": (r"medien|internet|social media|gaming|handy",
 "internet social media instagram tiktok snapchat whatsapp handy gaming zocken nacktfotos fake datenschutz online"),
"krise": (r"krise|notlage|notfall|akut",
 "krise notfall sofort dringend verzweifelt kummer sorgen reden zuhören nachts rund um die uhr")}

EXTRA = {
"queer": "gay gleichgeschlechtlich transfrau transmann pronomen geschlechtsangleichung outen geoutet regenbogenfamilie csd lsbti homo transsexuell",
"suizid": "suizidgedanken umbringen leben beenden aufgeben ende krisendienst",
"psyche": "psychose stimmen borderline ptbs posttraumatisch phobie soziale ängste schüchtern schlafstörung albträume flashbacks mental health lustlos leer innere leere überlastet ausgebrannt panik traurigkeit",
"sucht": "bier wodka komasaufen shisha e-zigarette zigaretten nikotin tabak ecstasy mdma lsd pilze medikamente tabletten ketamin pornosucht onlinesucht internetsucht kaufsucht drogenberatung clean gamen",
"gewalt": "schlägt wird geschlagen verfolgt gewalt in der beziehung prügelei körperverletzung schutz frauenhaus schutzraum gewaltschutz kontaktverbot stalker",
"missbrauch": "belästigt angefasst sexting pornos dickpic vergewaltigt nötigung grenzüberschreitung kindesmissbrauch nacktbild",
"mobbing": "fertig gemacht gedisst ghosting ausgeschlossen lästern gerüchte hater cyberstalking fake profil keiner redet mit mir",
"diskriminierung": "ausländerfeindlich fremdenfeindlich queerfeindlich transfeindlich homofeindlich ableismus klassismus neonazi rechte szene aussteiger reichsbürger verschwörungstheorien salafismus islamismus linksextrem hasskommentare volksverhetzung",
"familie": "elternstreit scheidungskind umgangsrecht stiefvater stiefmutter ärger zuhause hausarrest handyverbot ausgangszeiten bevormundung leistungsdruck geschwisterstreit schwierige eltern",
"trauer": "verstorben abschied trauerarbeit verwaist oma opa",
"schulden": "schuldnerberatung mahnbescheid gerichtsvollzieher handyrechnung abofalle ratenzahlung privatinsolvenz ebay klarna",
"geld": "wohngeld ausbildungsvergütung minijob",
"wohnen": "obdachlosigkeit straße notunterkunft notschlafstelle kündigung räumungsklage mietschulden zwangsräumung eigene wohnung mitbewohner rausgeflogen abgehauen weggelaufen ausreißen",
"schule": "schulangst schulphobie schulmüde sitzenbleiben durchgefallen abschlussprüfung hauptschulabschluss realschulabschluss mittlere reife studium uni berufsorientierung berufsberatung ausbildungsabbruch azubi lehrstelle berufsschule nachprüfung lernschwierigkeiten konzentration hausaufgaben prüfungsangst",
"sexualität": "frauenarzt gynäkologe verhütungsmittel spirale kondom geplatzt pille vergessen schwangerschaftstest ungewollt schwanger sexuell übertragbare krankheiten hpv chlamydien hiv test masturbation pornografie porno jungfrau gefühle pubertät körperveränderungen scham regelschmerzen",
"liebe": "schluss gemacht verlassen herzschmerz betrogen fremdgehen besitzergreifend kontrollierend eifersüchtig beziehungsstress dating flirten verknallt crush clique",
"migration": "geflüchtete aufenthaltsstatus abschiebung bleiberecht sprachkurs deutsch lernen sprachbarriere arabisch ukrainisch russisch türkisch persisch farsi dari unbegleitet krieg heimweh ausländerbehörde jugendmigrationsdienst",
"autismus": "autistisch reizüberflutung sensorisch anders sein hochsensibel konzentrationsprobleme",
"behinderung": "schwerbehindertenausweis förderschule hilfsmittel assistenz schulbegleitung schulbegleiter inklusionsassistenz teilhabeplan",
"careleaver": "heimkind ehemaliges heimkind hilfe für junge volljährige übergang selbstständig werden ehemalige pflegekinder",
"recht": "rechtsberatung rechtsanwalt vorladung vernehmung jugendstrafe bewährung sozialstunden täter-opfer-ausgleich zeuge zeugenaussage opferhilfe opferschutz anzeige erstatten kinderrechte jugendrechte hilfeplan hilfeplangespräch vormund vormundschaft",
"medien": "bildschirmzeit gamen fortnite roblox minecraft discord youtube account gehackt hacker fake account bild im netz deepfake onlinebetrug abzocke",
"krise": "ich kann nicht mehr weiß nicht weiter am ende panik notruf krisentelefon sorgentelefon kummertelefon chat sms anrufen"}
for k, v in EXTRA.items(): G[k] = (G[k][0], G[k][1] + " " + v)
G["einsamkeit"] = (r"einsam|isolation|keine freunde", "einsam einsamkeit allein keine freunde freunde finden isoliert langeweile")
G["wut"] = (r"wut|aggress|ausraster", "wut aggression ausrasten jähzorn zorn aggressiv")
G["schutzkonzept"] = (r"schutzkonzept|schulsozialarbeit|kinderschutz", "schutzkonzept schutzkonzepte schule schulen kinderschutz prävention vertrauensperson ansprechperson schulsozialarbeit lehrkräfte")
BASIS = "hilfe beratung unterstützung anlaufstelle gespräch"
NACH_TYP = {"persönlich": "vor ort persönlich termin", "online/telefonisch": "online chat mail telefon anonym", "beides": "vor ort persönlich termin online chat mail telefon"}
STOP = set("nicht mehr ich kann mit der die das zu von bei kein keine wie und im an auf dem den ein eine aus ab bis weiß will wird mein meine ist für über nach in am".split())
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
def zeile_finden(i, r):
    for x in range(2, zws.max_row + 1):
        if zws.cell(x, 1).value == i: return x
    x = zws.max_row + 1   # neues Angebot in Blatt 2: Zuordnungszeile automatisch anlegen
    for c in range(1, len(head) + 1): zws.cell(x, c)._style = copy(zws.cell(x - 1, c)._style)
    name = re.split(r"\s[–-]\s|:\s", str(r[2]).replace("\n", " ").strip())[0][:80]
    ks = {k for alt, k in ALT2K if alt.lower() in str(r[0]).lower()}
    vals = {1: i, 2: name, 3: r[0], 4: typ_von(r[4]), 5: r[4], 6: "NEU: Kacheln und Kontakt-Typ bitte prüfen"}
    for c, v in vals.items(): zws.cell(x, c, v)
    for k in KODES: zws.cell(x, head.index(k) + 1, "x" if k in ks else "")
    print(f"  -> NEU angelegt (Zeile {x}): Kacheln {sorted(ks) or 'KEINE'}, Kontakt-Typ {vals[4]}")
    return x
for i, r in enumerate(src.iter_rows(min_row=3, values_only=True), 3):
    if not r[2]: continue
    kurzname = re.split(r"\s[–-]\s|:\s", str(r[2]).replace("\n", " ").strip())[0]
    # Ausloeser nur aus Kategorie, Problemlagen-Stichworten und Namen (nicht aus Freitext-Beschreibung/Zielgruppe): praeziser
    text = " ".join(str(x) for x in (r[0], r[1], kurzname) if x).lower().replace("jugendsozialarbeit & care leaver", "jugendsozialarbeit")
    hit = [g for g, (rx, _) in G.items() if re.search(rx, text)]
    if "schutzkonzept" in hit and "schule" in hit and "schule, ausbildung" not in str(r[0]).lower(): hit.remove("schule")
    words = {w for g in hit for w in G[g][1].split()}
    row = zeile_finden(i, r)
    words = sorted({w for w in words | set(BASIS.split()) | set(NACH_TYP.get(zws.cell(row, 4).value, "").split()) if w not in STOP})
    c = zws.cell(row, cols["Schlagworte (für die Suche)"], " ".join(words)); c.alignment = Alignment(wrap_text=True, vertical="top")
    print(f"Zeile {i}: {', '.join(hit) or '(keine Gruppe)'} -> {len(words)} Schlagworte"); n += 1
zwb.save(ROOT/"data/zuordnung.xlsx"); print(f"{n} Angebote aktualisiert")
