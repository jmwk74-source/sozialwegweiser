"""Stadt- und Landkreise in Baden-Wuerttemberg (Kreisschluessel nach amtlichem Gemeindeschluessel) und Kennung fuer bundesweite Angebote."""
REGIONEN = {
 "08111":"Stadt Stuttgart","08115":"Landkreis Böblingen","08116":"Landkreis Esslingen","08117":"Landkreis Göppingen",
 "08118":"Landkreis Ludwigsburg","08119":"Rems-Murr-Kreis","08121":"Stadt Heilbronn","08125":"Landkreis Heilbronn",
 "08126":"Hohenlohekreis","08127":"Landkreis Schwäbisch Hall","08128":"Main-Tauber-Kreis","08135":"Landkreis Heidenheim",
 "08136":"Ostalbkreis","08211":"Stadt Baden-Baden","08212":"Stadt Karlsruhe","08215":"Landkreis Karlsruhe",
 "08216":"Landkreis Rastatt","08221":"Stadt Heidelberg","08222":"Stadt Mannheim","08225":"Neckar-Odenwald-Kreis",
 "08226":"Rhein-Neckar-Kreis","08231":"Stadt Pforzheim","08235":"Landkreis Calw","08236":"Enzkreis",
 "08237":"Landkreis Freudenstadt","08311":"Stadt Freiburg im Breisgau","08315":"Landkreis Breisgau-Hochschwarzwald",
 "08316":"Landkreis Emmendingen","08317":"Ortenaukreis","08325":"Landkreis Rottweil","08326":"Schwarzwald-Baar-Kreis",
 "08327":"Landkreis Tuttlingen","08335":"Landkreis Konstanz","08336":"Landkreis Lörrach","08337":"Landkreis Waldshut",
 "08415":"Landkreis Reutlingen","08416":"Landkreis Tübingen","08417":"Zollernalbkreis","08421":"Stadt Ulm",
 "08425":"Alb-Donau-Kreis","08426":"Landkreis Biberach","08435":"Bodenseekreis","08436":"Landkreis Ravensburg",
 "08437":"Landkreis Sigmaringen"}
BUNDESWEIT = "DE"
STANDARD = "08416"   # Region der bisherigen Daten (Landkreis Tuebingen)
assert len(REGIONEN) == 44
