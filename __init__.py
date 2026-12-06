"""QGIS-plugin-ingang. QGIS roept classFactory aan bij het laden."""


def classFactory(iface):  # noqa: N802 - QGIS verwacht deze naam
    """Levert de pluginklasse aan QGIS."""
    from .bag3d_downloader import Bag3dDownloader

    return Bag3dDownloader(iface)
