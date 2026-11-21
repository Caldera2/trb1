from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent / "sources"
for name in ("jp_labour", "jp_cpi", "jp_family", "jp_savings", "jp_household", "jp_retail", "jp_population", "jp_annual_business", "boj_mpm"):
    soup = BeautifulSoup((ROOT / (name+".body")).read_bytes(), "html.parser")
    print("SOURCE", name)
    tables = soup.find_all("table")
    for table in tables:
        rows = [[c.get_text(" ", strip=True) for c in row.find_all(["td", "th"], recursive=False)] for row in table.find_all("tr")]
        print(repr(rows[:10]))
for name in ("jp_migration_index", "jp_services_index", "jp_consumption_index", "ecb_weekly"):
    soup = BeautifulSoup((ROOT / (name+".body")).read_bytes(), "html.parser")
    print("LINKS", name)
    for anchor in soup.find_all("a", href=True):
        if any(word in anchor.get_text(" ", strip=True).lower() for word in ("schedule", "release", "calendar", "archive")):
            print(anchor.get_text(" ", strip=True), anchor["href"])
