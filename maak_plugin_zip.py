"""
maak_plugin_zip.py — bouwt de zip voor plugins.qgis.org.

De repository bevat ook de demo, de test en de documentatie. Die horen niet in de
zip: de pluginrepository scant alles wat erin zit en toont het aan gebruikers.
Dit script neemt daarom alleen de bestanden van de plugin zelf mee.

Gebruik:  python maak_plugin_zip.py
Resultaat: bag3d_downloader.zip
"""

import os
import zipfile

# De mapnaam in de zip wordt de mapnaam in het QGIS-profiel van de gebruiker.
PLUGIN_MAP = "bag3d_downloader"
ZIP_NAAM = "bag3d_downloader.zip"

# Alleen wat de plugin nodig heeft.
BESTANDEN = [
    "metadata.txt",
    "__init__.py",
    "bag3d_downloader.py",
    "bag3d_kern.py",
    "icon.png",
    "LICENSE",
]

hier = os.path.dirname(os.path.abspath(__file__))
uitvoer = os.path.join(hier, ZIP_NAAM)

ontbreekt = [naam for naam in BESTANDEN if not os.path.exists(os.path.join(hier, naam))]
if ontbreekt:
    raise SystemExit("Deze bestanden ontbreken: {0}".format(", ".join(ontbreekt)))

with zipfile.ZipFile(uitvoer, "w", zipfile.ZIP_DEFLATED) as zak:
    for naam in BESTANDEN:
        zak.write(os.path.join(hier, naam), "{0}/{1}".format(PLUGIN_MAP, naam))

with zipfile.ZipFile(uitvoer) as zak:
    print("{0} geschreven, {1} kB".format(ZIP_NAAM, os.path.getsize(uitvoer) // 1024))
    for info in zak.infolist():
        print("   {0:44} {1:>7} bytes".format(info.filename, info.file_size))

print()
print("Upload deze zip op https://plugins.qgis.org/plugins/ met je eigen account.")
print("Verhoog eerst version= in metadata.txt als dit niet de eerste upload is.")
