# BAG 3D Downloader (QGIS-plugin)

Vul een Nederlandse postcode en huisnummer in, kies een straal, en deze plugin haalt de
**LOD2-gebouwen uit de 3D BAG** op binnen die straal. Je krijgt ze als één laag in QGIS:
3D-polygonen (`Polygon Z`, EPSG:28992), één feature per vlak.

**Plugin link:**
https://plugins.qgis.org/plugins/bag3d_downloader

**Demo (in de browser):** https://romain974.github.io/qgis-bag3d/

De plugin **downloadt alleen**. Er wordt niets gemeten of berekend: de vlakken komen eruit
zoals ze in de 3D BAG staan.

## Wat je krijgt

Een GeoPackage met de laag `dakvlakken`:

| Veld | Betekenis |
| --- | --- |
| `pand_id` | het BAG-identificatienummer van het pand |
| `bouwjaar` | het oorspronkelijke bouwjaar uit de BAG (0 als het ontbreekt) |
| `soort` | `dak`, `gevel` of `grond`, afgeleid uit de richting van het vlak |

De geometrie is `Polygon Z` in **EPSG:28992** (RD New), het stelsel van de BAG. In QGIS kun
je de laag direct extruderen of in een 3D-kaart zetten.

## Installeren

1. Download de zip uit de laatste release.
2. QGIS → **Plugins → Plugins beheren en installeren → Installeren uit ZIP**.
3. Kies de zip. De plugin verschijnt in de werkbalk en onder *Plugins → BAG 3D Downloader*.

Handmatig kan ook: pak de map uit naar je QGIS-profielmap onder
`python/plugins/bag3d_downloader/`.

## Gebruiken

1. Klik op het werkbalkpictogram.
2. Vul postcode en huisnummer in (bijvoorbeeld `3813 KT` en `8`).
3. Kies de straal rond het adres (standaard 100 m).
4. Kies waar het GeoPackage opgeslagen moet worden.
5. De laag wordt direct aan je project toegevoegd.

Boven de 200 m splitst de plugin het gebied in vier kwadranten, omdat de 3D BAG per verzoek
maar een beperkt aantal panden teruggeeft. Zonder die splitsing krijg je bij een grote straal
ongeveer de helft van de gebouwen.

## Bestanden

| Bestand | Wat het is |
| --- | --- |
| `metadata.txt` | pluginmetadata die QGIS en plugins.qgis.org lezen |
| `__init__.py` | het aanspreekpunt voor QGIS (`classFactory`) |
| `bag3d_downloader.py` | het dialoogvenster en het toevoegen van de laag |
| `bag3d_kern.py` | alle logica: adres opzoeken, ophalen, vlakken, GeoPackage. Geen QGIS nodig |
| `test_kern.py` | controleert de logica tegen de echte API's, zonder QGIS |
| `index.html` | de demo in de browser |
| `maak_plugin_zip.py` | bouwt de zip voor de pluginrepository |

De splitsing tussen `bag3d_kern.py` en `bag3d_downloader.py` is bewust: de logica is te
testen met een gewone Python, zonder QGIS en zonder GDAL.

## Testen

```bash
python test_kern.py                       # tegen de echte API's
uv tool run --from bandit bandit -r .     # de scanner die plugins.qgis.org gebruikt
```

`plugins.qgis.org` weigert een upload zolang Bandit iets vindt. Deze plugin haalt gegevens
op via `urlopen`, wat normaal `B310` oplevert; daarom gaat elke oproep door één hulpfunctie
die het scheme en de host controleert, met `# nosec B310` op die ene regel.

## Publiceren naar plugins.qgis.org

```bash
python maak_plugin_zip.py          # maakt bag3d_downloader.zip
```

Upload die zip op https://plugins.qgis.org/plugins/ met je eigen account. De pluginmetadata
bevat de verwijzing naar de site hieronder; die verschijnt als link op de pluginpagina.
Verhoog `version=` in `metadata.txt` bij elke nieuwe upload: de repository weigert een
versienummer dat al bestaat.

## Bronnen en licentie

De gegevens komen uit openbare bronnen:

- **BAG** — Kadaster, Basisregistratie Adressen en Gebouwen.
- **3D BAG** — Kadaster en TU Delft, gebouwen in LoD 2.2, onder
  [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **PDOK Locatieserver** — adresopzoeking.

Bij hergebruik van de gegevens is naamsvermelding verplicht:
*Kadaster (BAG) & 3D BAG (TU Delft), CC-BY 4.0*.

De code staat onder de [GPL-2.0-or-later](LICENSE), zoals de pluginrepository van QGIS vraagt.

## Gemaakt door

Gebouwd door **[dakberekenen.nl](https://dakberekenen.nl/)** — de gratis 3D-dakscan voor
Nederland: oppervlakte, helling en oriëntatie per dakvlak, met de kostenraming voor 2026 en
de ISDE-subsidie erbij. Deze plugin is er voor wie de gegevens zelf in QGIS wil hebben.
