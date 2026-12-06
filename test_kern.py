"""
test_kern.py — controleert de logica tegen de echte API's.

Draait zonder QGIS:  python test_kern.py

Er wordt niets gemeten, dus er worden ook geen afmetingen gecontroleerd. Wel dat
elk vlak bruikbare geometrie oplevert.
"""

import sys

from bag3d_kern import naar_wkt, verzamel, zoek_adres

ADRESSEN = [
    ("3813KT", "8", 120.0),
    ("3524TR", "12", 80.0),
    ("2012EK", "18", 250.0),
]

gefaald = 0


def meld(ok, tekst):
    global gefaald
    print(("OK   " if ok else "FOUT ") + tekst)
    if not ok:
        gefaald += 1


for postcode, huisnummer, straal in ADRESSEN:
    adres = zoek_adres(postcode, huisnummer)
    if not adres:
        meld(False, "{0} {1}: adres niet gevonden".format(postcode, huisnummer))
        continue

    panden = verzamel(adres["x"], adres["y"], straal)
    vlakken = sum(len(p["vlakken"]) for p in panden)
    soorten = {}
    for pand in panden:
        for vlak in pand["vlakken"]:
            soorten[vlak["soort"]] = soorten.get(vlak["soort"], 0) + 1

    meld(bool(panden), "{0} {1} | straal {2:.0f} m -> {3} panden, {4} vlakken {5}".format(
        postcode, huisnummer, straal, len(panden), vlakken, soorten))

    if not panden:
        continue

    # Elk vlak moet minimaal 3 punten met 3 coordinaten hebben.
    kapot = 0
    zonder_hoogte = 0
    for pand in panden:
        for vlak in pand["vlakken"]:
            if len(vlak["ring"]) < 3:
                kapot += 1
                continue
            for punt in vlak["ring"]:
                if len(punt) != 3:
                    kapot += 1
                    break
                if punt[2] == 0:
                    zonder_hoogte += 1
    meld(kapot == 0, "    elk vlak heeft minstens 3 punten met x, y en z ({0} kapot)".format(kapot))
    meld(zonder_hoogte == 0, "    hoogte aanwezig op elk punt ({0} punten op 0)".format(zonder_hoogte))

    # WKT moet leesbaar zijn en dezelfde ring teruggeven.
    eerste = panden[0]["vlakken"][0]["ring"]
    wkt = naar_wkt(eerste)
    meld(wkt.startswith("POLYGON Z(("), "    WKT begint met POLYGON Z((")
    meld(wkt.count(",") == len(eerste), "    WKT heeft evenveel punten als de ring (ring gesloten)")

    # Soorten: er moet minstens een dak en een gevel tussen zitten.
    meld(soorten.get("dak", 0) > 0, "    minstens een dakvlak gevonden")
    meld(soorten.get("gevel", 0) > 0, "    minstens een gevelvlak gevonden")

print()
print("{0} controle(s) gefaald".format(gefaald) if gefaald else "Alle controles geslaagd")
sys.exit(1 if gefaald else 0)
