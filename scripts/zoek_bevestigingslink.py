"""Haalt het bevestigingsverzoek voor het plugin-e-mailadres uit de pagina."""
import os
import pathlib
import re

s = pathlib.Path(os.path.expandvars(r"$LOCALAPPDATA/Temp/qgis-page2.html")).read_text(
    encoding="utf-8", errors="replace"
)

print("=== links rond de mailbevestiging ===")
for href, tekst in re.findall(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>', s, flags=re.S | re.I):
    schoon = re.sub(r"<[^>]+>", "", tekst).strip()
    if any(w in schoon.lower() for w in ("confirm", "email", "resend", "verify")):
        print(f"  {href}")
        print(f"    tekst: {schoon[:70]}")

print()
print("=== formulieren op de pagina (voor een eventuele knop) ===")
for form in re.findall(r"<form\b[^>]*>", s, flags=re.I):
    print("  " + form[:160])

print()
print("=== de hele alinea over de bevestiging ===")
for m in re.findall(r"[^<>]{40,400}(?:confirmation email|no public version)[^<>]{0,300}", s, flags=re.I):
    print("  " + re.sub(r"\s+", " ", m).strip()[:420])
    print()
