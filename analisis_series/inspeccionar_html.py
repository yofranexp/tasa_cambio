import re
from pathlib import Path

t = (Path(__file__).parent / "raw" / "usdtcomve_datos.html").read_text(encoding="utf-8")
links = sorted(set(re.findall(r'(?:href|src)="([^"]+)"', t)))
print("LINKS:")
for l in links:
    print("  ", l)
print("\nCSV/JSON mentions:")
for m in sorted(set(re.findall(r'[\w/\-\.:]+\.(?:csv|json|parquet|zip)[\w\?=&]*', t))):
    print("  ", m)
# texto visible aproximado
txt = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
txt = re.sub(r"<[^>]+>", " ", txt)
txt = re.sub(r"\s+", " ", txt)
print("\nTEXTO:", txt[:3000])
