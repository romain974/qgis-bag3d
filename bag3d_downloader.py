"""
bag3d_downloader.py — de QGIS-plugin zelf.

Alleen de gebruikersinterface en het wegschrijven naar GeoPackage. Alle logica
zit in bag3d_kern.py, zodat die los te testen is zonder QGIS.
"""

import os

from qgis.core import QgsProject, QgsVectorLayer
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QAction,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)
from qgis.gui import QgsFileWidget

from . import bag3d_kern as kern

MENU = "&BAG 3D Downloader"
CREDIT = (
    'Gegevens: Kadaster (BAG) en 3D BAG (TU Delft), CC-BY 4.0. '
    'Gemaakt door <a href="https://dakberekenen.nl/">dakberekenen.nl</a>.'
)


class Bag3dDownloader:
    """Hoofdklasse van de plugin."""

    def __init__(self, iface):
        self.iface = iface
        self.actie = None

    # ── QGIS-levenscyclus ──────────────────────────────────────────────────
    def initGui(self):  # noqa: N802 - QGIS verwacht deze naam
        self.actie = QAction("Download 3D BAG in straal...", self.iface.mainWindow())
        self.actie.triggered.connect(self.open_dialoog)
        self.iface.addToolBarIcon(self.actie)
        self.iface.addPluginToMenu(MENU, self.actie)

    def unload(self):
        if self.actie:
            self.iface.removePluginMenu(MENU, self.actie)
            self.iface.removeToolBarIcon(self.actie)
            self.actie = None

    # ── Het dialoogvenster ─────────────────────────────────────────────────
    def open_dialoog(self):
        venster = Dialoog(self.iface.mainWindow())
        if venster.exec_() != QDialog.Accepted:
            return

        postcode = venster.postcode.text().strip()
        huisnummer = venster.huisnummer.text().strip()
        straal = venster.straal.value()
        uitvoer = venster.uitvoer.filePath()

        if not postcode or not huisnummer:
            self._fout("Vul een postcode en een huisnummer in.")
            return
        if not uitvoer:
            self._fout("Kies waar het GeoPackage opgeslagen moet worden.")
            return

        try:
            adres = kern.zoek_adres(postcode, huisnummer)
            if not adres:
                self._fout(
                    "Dit adres is niet gevonden.\n\n"
                    "Controleer de postcode en het huisnummer."
                )
                return

            panden = kern.verzamel(adres["x"], adres["y"], straal)
            if not panden:
                self._fout("In deze straal zit geen 3D BAG-geometrie.")
                return

            aantal = kern.schrijf_gpkg(uitvoer, panden)
        except Exception as fout:  # noqa: BLE001 - de gebruiker moet altijd iets zien
            self._fout("Er ging iets mis:\n\n{0}".format(fout))
            return

        laag = QgsVectorLayer(uitvoer, "BAG 3D dakvlakken", "ogr")
        if not laag.isValid():
            self._fout("Het GeoPackage is geschreven, maar QGIS kan het niet openen.")
            return
        QgsProject.instance().addMapLayer(laag)

        self.iface.messageBar().pushSuccess(
            "BAG 3D Downloader",
            "{0} vlakken van {1} panden in {2}".format(aantal, len(panden), adres["naam"]),
        )

    def _fout(self, tekst):
        QMessageBox.warning(self.iface.mainWindow(), "BAG 3D Downloader", tekst)


class Dialoog(QDialog):
    """Invoer: adres, straal en waar het GeoPackage heen moet."""

    def __init__(self, ouder=None):
        super().__init__(ouder)
        self.setWindowTitle("3D BAG downloaden")
        self.setMinimumWidth(420)

        self.postcode = QLineEdit()
        self.postcode.setPlaceholderText("3813 KT")
        self.postcode.setMaxLength(7)

        self.huisnummer = QLineEdit()
        self.huisnummer.setPlaceholderText("8")
        self.huisnummer.setMaxLength(6)

        self.straal = QDoubleSpinBox()
        self.straal.setRange(25.0, 1000.0)
        self.straal.setValue(100.0)
        self.straal.setSingleStep(25.0)
        self.straal.setSuffix(" m")
        self.straal.setDecimals(0)

        self.uitvoer = QgsFileWidget()
        self.uitvoer.setStorageMode(QgsFileWidget.SaveFile)
        self.uitvoer.setFilter("GeoPackage (*.gpkg)")
        self.uitvoer.setDefaultRoot(os.path.expanduser("~"))

        vorm = QFormLayout()
        vorm.addRow("Postcode", self.postcode)
        vorm.addRow("Huisnummer", self.huisnummer)
        vorm.addRow("Straal rond het adres", self.straal)
        vorm.addRow("Opslaan als", self.uitvoer)

        uitleg = QLabel(
            "Haalt de LOD2-vlakken van alle panden binnen de straal op en schrijft ze "
            "als Polygon Z (EPSG:28992) weg. Er wordt niets gemeten of berekend."
        )
        uitleg.setWordWrap(True)

        bron = QLabel(CREDIT)
        bron.setWordWrap(True)
        bron.setOpenExternalLinks(True)
        bron.setTextFormat(Qt.RichText)

        knoppen = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        knoppen.button(QDialogButtonBox.Ok).setText("Downloaden")
        knoppen.accepted.connect(self.accept)
        knoppen.rejected.connect(self.reject)

        liggend = QVBoxLayout(self)
        liggend.addWidget(uitleg)
        liggend.addLayout(vorm)
        liggend.addWidget(bron)
        liggend.addWidget(knoppen)
