"""Toont de exacte <a>-tags naar dakberekenen.nl en de indexeerbaarheid van de pagina."""
import pathlib
import re
import sys

s = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")

print("=== de exacte <a>-tags naar dakberekenen.nl ===")
for tag in re.findall(r"<a\b[^>]*dakberekenen\.nl[^>]*>", s):
    print("  " + tag)
    print("    -> rel-attribuut:", "JA" if re.search(r"\brel\s*=", tag) else "NEE (gewone doorgeeflink)")
    print("    -> nofollow:", "JA" if "nofollow" in tag.lower() else "NEE")
    print()

print("=== indexeerbaarheid van de pluginpagina ===")
for m in re.findall(r'<meta[^>]*name="robots"[^>]*>', s, flags=re.I):
    print("  " + m)
if not re.search(r'name="robots"', s, flags=re.I):
    print("  geen meta robots: pagina is indexeerbaar")
print()
print("=== canonical ===")
for m in re.findall(r'<link[^>]*rel="canonical"[^>]*>', s, flags=re.I):
    print("  " + m)
