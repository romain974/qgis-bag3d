"""
bag3d_kern.py — adres opzoeken en 3D BAG-gegevens binnen een straal ophalen.

Dit bestand bevat alle logica en heeft GEEN QGIS nodig, zodat het los te testen
is (zie test_kern.py). De plugin zelf doet alleen de gebruikersinterface en het
maken van de kaartlagen.

Er wordt niets gemeten of berekend: het haalt de LOD2-vlakken op zoals ze in de
3D BAG staan en levert ze als polygonen met hoogte.
"""

import json
from urllib.parse import urlencode, urlparse
from urllib.request import urlopen

LOCATIESERVER = "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free"
BAG3D = "https://api.3dbag.nl/collections/pand/items"

# De twee API's die deze plugin mag bevragen. Alles daarbuiten wordt geweigerd,
# zodat een gewijzigd antwoord nooit een andere host kan laten ophalen.
TOEGESTANE_HOSTS = ("api.pdok.nl", "api.3dbag.nl")

TIMEOUT = 60


def _haal_json(url):
    """
    Haalt JSON op, met controle op scheme en host.

    Elke URL komt uit een serverantwoord, dus de controle is echt: zonder deze
    check zou een ``file://`` in een antwoord gelezen kunnen worden.
    """
    onderdelen = urlparse(url)
    if onderdelen.scheme not in ("http", "https"):
        raise ValueError("Alleen http en https zijn toegestaan: {0}".format(url))
    if onderdelen.hostname not in TOEGESTANE_HOSTS:
        raise ValueError("Onbekende host: {0}".format(onderdelen.hostname))
    # bandit B310 (urlopen): scheme en host zijn hierboven al gecontroleerd.
    with urlopen(url, timeout=TIMEOUT) as antwoord:  # nosec B310
        return json.loads(antwoord.read().decode("utf-8"))


def zoek_adres(postcode, huisnummer):
    """
    Postcode en huisnummer -> dict met naam, x en y (RD, EPSG:28992).
    Geeft None als het adres niet bestaat.
    """
    query = "postcode:{0} AND huisnummer:{1}".format(postcode.strip(), str(huisnummer).strip())
    url = "{0}?{1}".format(
        LOCATIESERVER,
        urlencode({"q": query, "fq": "type:adres", "rows": 1, "fl": "weergavenaam,centroide_rd"}),
    )
    document = _haal_json(url).get("response", {}).get("docs", [])
    if not document:
        return None
    eerste = document[0]
    coords = eerste["centroide_rd"].replace("POINT(", "").replace(")", "").split(" ")
    return {"naam": eerste["weergavenaam"], "x": float(coords[0]), "y": float(coords[1])}


def haal_panden(x, y, straal=100.0, maximum=500):
    """
    Alle panden in een vierkant van 2 x straal meter rond (x, y).

    De 3D BAG levert per verzoek een beperkt aantal panden; bij een grote straal
    wordt het gebied daarom in vier kwadranten opgehaald en ontdubbeld.
    """
    if straal <= 200:
        blokken = [(x - straal, y - straal, x + straal, y + straal)]
    else:
        halve = straal / 2.0
        blokken = [
            (x - straal, y - straal, x, y),
            (x, y - straal, x + straal, y),
            (x - straal, y, x, y + straal),
            (x, y, x + straal, y + straal),
        ]

    per_id = {}
    for x0, y0, x1, y1 in blokken:
        bbox = ",".join("{0:.1f}".format(v) for v in (x0, y0, x1, y1))
        url = "{0}?{1}".format(BAG3D, urlencode({"bbox": bbox, "limit": maximum}))
        antwoord = _haal_json(url)
        transform = antwoord.get("metadata", {}).get("transform")
        if not transform:
            continue
        for feature in antwoord.get("features", []):
            sleutel = _identificatie(feature) or feature.get("id")
            if sleutel and sleutel not in per_id:
                per_id[sleutel] = (feature, transform)
    return list(per_id.values())


def _identificatie(feature):
    for object_ in (feature.get("CityObjects") or {}).values():
        waarde = (object_.get("attributes") or {}).get("identificatie")
        if waarde:
            return waarde
    return None


def _bouwjaar(feature):
    for object_ in (feature.get("CityObjects") or {}).values():
        waarde = (object_.get("attributes") or {}).get("oorspronkelijkbouwjaar")
        if waarde:
            return waarde
    return None


def _ontleed_vertices(feature, transform):
    schaal = transform["scale"]
    verschuif = transform["translate"]
    return [
        (
            vertex[0] * schaal[0] + verschuif[0],
            vertex[1] * schaal[1] + verschuif[1],
            vertex[2] * schaal[2] + verschuif[2],
        )
        for vertex in feature.get("vertices", [])
    ]


def vlakken_uit_feature(feature, transform):
    """
    De LOD2.2-vlakken van één pand als lijst ringen met (x, y, z).

    Levert een lijst van dicts: {"ring": [(x, y, z), ...], "soort": "dak"|"gevel"|"grond"}.
    De soort volgt uit de richting van het vlak (omhoog, omlaag of rechtop); er
    wordt niets gemeten.
    """
    vertices = _ontleed_vertices(feature, transform)
    uitkomst = []

    for object_ in (feature.get("CityObjects") or {}).values():
        if object_.get("type") not in ("Building", "BuildingPart"):
            continue
        for geometrie in object_.get("geometry") or []:
            if str(geometrie.get("lod")) != "2.2":
                continue
            if geometrie.get("type") == "Solid":
                vlakken = (geometrie.get("boundaries") or [[]])[0]
            else:
                vlakken = geometrie.get("boundaries") or []
            for vlak in vlakken:
                ring = vlak[0] if vlak else None
                if not ring or len(ring) < 3:
                    continue
                punten = [vertices[i] for i in ring]
                uitkomst.append({"ring": punten, "soort": _soort(punten)})
    return uitkomst


def _soort(punten):
    """Horizontaal omhoog is een dak, horizontaal omlaag de grond, de rest gevel."""
    nx = ny = nz = 0.0
    aantal = len(punten)
    for i in range(aantal):
        x1, y1, z1 = punten[i]
        x2, y2, z2 = punten[(i + 1) % aantal]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    if abs(nz) > abs(nx) + abs(ny):
        return "dak" if nz > 0 else "grond"
    return "gevel"


def naar_wkt(ring):
    """Een ring als WKT POLYGON Z, zodat QGIS en OGR hem direct lezen."""
    punten = ", ".join(
        "{0:.3f} {1:.3f} {2:.3f}".format(x, y, z) for x, y, z in ring
    )
    eerste = "{0:.3f} {1:.3f} {2:.3f}".format(*ring[0])
    return "POLYGON Z(({0}, {1}))".format(punten, eerste)


def verzamel(x, y, straal=100.0):
    """
    Alles in één keer: panden binnen de straal, met hun LOD2-vlakken.

    Levert {"adres": ..., "panden": [{"identificatie", "bouwjaar", "vlakken"}]}.
    """
    uitkomst = []
    for feature, transform in haal_panden(x, y, straal):
        vlakken = vlakken_uit_feature(feature, transform)
        if not vlakken:
            continue
        uitkomst.append(
            {
                "identificatie": _identificatie(feature),
                "bouwjaar": _bouwjaar(feature),
                "vlakken": vlakken,
            }
        )
    return uitkomst


def schrijf_gpkg(pad, panden):
    """
    Schrijft de vlakken als Polygon Z naar een GeoPackage in EPSG:28992 en geeft
    het aantal weggeschreven vlakken terug.

    OGR wordt binnen de functie geimporteerd, zodat dit bestand ook zonder GDAL
    te importeren en te testen is (GDAL zit in QGIS, niet in een gewone Python).
    """
    import os

    from osgeo import ogr, osr

    if os.path.exists(pad):
        os.remove(pad)

    stelsel = osr.SpatialReference()
    stelsel.ImportFromEPSG(28992)

    bestand = ogr.GetDriverByName("GPKG").CreateDataSource(pad)
    laag = bestand.CreateLayer("dakvlakken", stelsel, ogr.wkbPolygon25D)
    for naam, soort in (("pand_id", ogr.OFTString), ("bouwjaar", ogr.OFTInteger), ("soort", ogr.OFTString)):
        laag.CreateField(ogr.FieldDefn(naam, soort))

    aantal = 0
    for pand in panden:
        for vlak in pand["vlakken"]:
            ring = ogr.Geometry(ogr.wkbLinearRing)
            for x, y, z in vlak["ring"]:
                ring.AddPoint(x, y, z)
            ring.AddPoint(*vlak["ring"][0])

            vlak_geometrie = ogr.Geometry(ogr.wkbPolygon25D)
            vlak_geometrie.AddGeometry(ring)

            element = ogr.Feature(laag.GetLayerDefn())
            element.SetField("pand_id", pand.get("identificatie") or "")
            element.SetField("bouwjaar", int(pand["bouwjaar"]) if pand.get("bouwjaar") else 0)
            element.SetField("soort", vlak["soort"])
            element.SetGeometry(vlak_geometrie)
            laag.CreateFeature(element)
            element = None
            aantal += 1

    bestand = None
    return aantal
