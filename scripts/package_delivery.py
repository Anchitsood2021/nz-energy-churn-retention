"""Package source and generated deliverables, excluding caches and environments."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils import ROOT, sha256, write_json


def package() -> dict:
    excluded = {".venv", "node_modules", ".git", ".pbi", "__pycache__", ".pytest_cache", ".ruff_cache", "tmp", "logs"}
    files = []
    for directory, dirs, names in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in excluded)
        for name in sorted(names):
            path = Path(directory) / name
            if path.suffix in [".zip", ".sha256", ".pyc"] or name.endswith(".inspect.ndjson") or name in ["delivery_manifest.json", "package_verification.json"]:
                continue
            if name.startswith(".env") and name != ".env.example":
                raise ValueError("Unexpected environment secret file in release tree")
            if path.suffix == ".wal" or name in ["cache.abf", "localSettings.json"]:
                continue
            files.append(path)
    records = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path)} for path in files]
    manifest_path = ROOT / "outputs/project3/delivery_manifest.json"
    write_json(manifest_path, {"project": ROOT.name, "build_date_nz": "2026-11-30", "files": records,
        "excluded": sorted(excluded), "includes_generated_data_and_model": True, "no_credentials_or_desktop_cache": True})
    target = ROOT / "outputs/project3/Project_3_Full_Delivery.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=7) as archive:
        for path in files + [manifest_path]:
            info = ZipInfo(ROOT.name + "/" + path.relative_to(ROOT).as_posix(), date_time=(2026, 11, 30, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=7)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        for row in records:
            assert hashlib.sha256(archive.read(ROOT.name + "/" + row["path"])).hexdigest() == row["sha256"]
    digest = sha256(target)
    (target.with_suffix(".zip.sha256")).write_text(digest + "  " + target.name + "\n", encoding="utf-8")
    result = {"status": "PASS", "files": len(records) + 1, "zip_bytes": target.stat().st_size, "sha256": digest,
        "manifest_entries_verified": len(records), "archive_crc_verified": True}
    write_json(ROOT / "reports/package_verification.json", result)
    return result


if __name__ == "__main__":
    print(json.dumps(package(), indent=2))
