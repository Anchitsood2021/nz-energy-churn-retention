"""Explicitly acquire and pin the public EA national switching context."""
import csv
import hashlib
import io
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
URL = "https://www.emi.ea.govt.nz/Retail/Download/DataReport/CSV/R_SwT_C?_rsdr=ALL&_si=v%7C4"


def main() -> None:
    """Download an ordinary public aggregate; never silently refresh it in the pipeline."""
    request = urllib.request.Request(URL, headers={"User-Agent": "NZ-educational-portfolio/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
        resolved_url = response.url
    text = payload.decode("utf-8-sig")
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if "Month start" in line and "Average ICPs" in line)
    records = list(csv.DictReader(io.StringIO("\n".join(lines[start:]))))
    assert records and "Switches" in records[0], "Source schema changed"
    target = ROOT / "data/source_switching.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    record = {"name": "EA monthly national switching context", "url": URL, "resolved_url": resolved_url,
              "retrieved_date_nz": "2026-11-30", "file": "data/source_switching.csv", "bytes": len(payload),
              "sha256": hashlib.sha256(payload).hexdigest(), "rows": len(records), "metadata": lines[:start],
              "columns": list(records[0]), "licence": "CC BY 4.0 unless an item-specific exception applies",
              "licence_url": "https://www.emi.ea.govt.nz/LegalInformation",
              "attribution": "www.emi.ea.govt.nz provided by the Electricity Authority (New Zealand)",
              "use": "Separate public market context only; not individual churn labels or a campaign response estimate"}
    (ROOT / "config/sources.json").write_text(json.dumps([record], indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: record[k] for k in ["bytes", "rows", "sha256", "metadata", "columns"]}))


if __name__ == "__main__":
    main()
