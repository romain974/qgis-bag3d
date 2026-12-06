#!/usr/bin/env python3
"""Upload du plugin sur plugins.qgis.org via l'API XML-RPC (plugin.upload).

Auth = HTTP Basic Auth. Usage:
    QGIS_USER=monuser QGIS_PASS=monpass python3 scripts/upload_qgis_plugin.py [chemin.zip]

Sans argument, utilise bag3d_downloader.zip (produit par maak_plugin_zip.py).

Les identifiants ne sont jamais écrits sur le disque : ils viennent de
l'environnement, comme dans l'exemple fourni.
"""
import base64
import os
import sys
import xmlrpc.client

RPC_URL = "https://plugins.qgis.org/plugins/RPC2/"
DEFAULT_ZIP = "bag3d_downloader.zip"


class BasicAuthTransport(xmlrpc.client.SafeTransport):
    def __init__(self, username: str, password: str) -> None:
        super().__init__()
        token = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
        self._auth_header = f"Basic {token}"

    def send_headers(self, connection, headers):
        connection.putheader("Authorization", self._auth_header)
        super().send_headers(connection, headers)


def main() -> int:
    username = os.environ.get("QGIS_USER")
    password = os.environ.get("QGIS_PASS")
    if not username or not password:
        print("ERREUR: définir QGIS_USER et QGIS_PASS", file=sys.stderr)
        return 2

    zip_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ZIP
    if not os.path.exists(zip_path):
        print(f"ERREUR: fichier introuvable: {zip_path}", file=sys.stderr)
        return 2

    with open(zip_path, "rb") as fh:
        payload = base64.b64encode(fh.read()).decode("ascii")

    print(f"Upload de {zip_path} ({os.path.getsize(zip_path)} octets) comme {username}")

    transport = BasicAuthTransport(username, password)
    server = xmlrpc.client.ServerProxy(RPC_URL, transport=transport)
    try:
        result = server.plugin.upload(payload, False)
    except xmlrpc.client.Fault as fault:
        print(f"ECHEC: {fault.faultString}", file=sys.stderr)
        return 1

    print(f"OK: plugin_id={result[0]} version_id={result[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
