"""Controleert of de backlink op de pluginpagina staat, en of er een rel op zit."""
import html
import pathlib
import re
import sys

pad = pathlib.Path(sys.argv[1])
s = pad.read_text(encoding="utf-8", errors="replace")

print("=== komt 'dakberekenen' voor in de HTML? ===")
treffers = re.findall(r".{0,80}dakberekenen.{0,60}", s)
print(f"  {len(treffers)} treffer(s)")
for t in treffers[:8]:
    print("   ...", html.unescape(t).replace("\n", " "))

print()
print("=== mailbevestiging ===")
for zin in ("Send Confirmation Email", "confirmation email", "email is confirmed", "no public version"):
    print(f"  {zin!r}: {s.count(zin)}")

print()
print("=== alle <a> met een href naar buiten de site ===")
for href, tekst in re.findall(r'<a\s[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', s, flags=re.S | re.I):
    if "plugins.qgis.org" in href:
        continue
    schoon = re.sub(r"<[^>]+>", "", tekst).strip()[:44]
    print(f"  {href[:66]}  |  {schoon}")
