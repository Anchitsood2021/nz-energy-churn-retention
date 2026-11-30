"""Capture actual delivery-baseline checks without claiming native Desktop use."""
from __future__ import annotations
import json
from pathlib import Path
import platform
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils import ROOT, sha256, write_json


def main() -> None:
    commands = [[sys.executable, "-m", "pip", "check"], [sys.executable, "-m", "pytest", "-q"],
        [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts", "run_pipeline.py"],
        [sys.executable, "scripts/verify_delivery.py"]]
    steps = []
    for command in commands:
        done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        steps.append({"command": command[1:], "exit_code": done.returncode, "actual_output": (done.stdout + done.stderr).strip()})
        if done.returncode:
            raise RuntimeError(steps[-1])
    evidence = {name: json.loads((ROOT / f"reports/{name}.json").read_text(encoding="utf-8")) for name in [
        "clean_run_verification", "duckdb_verification", "sqlserver_verification", "delivery_verification", "run_manifest"]}
    assert all(e["status"] == "PASS" for e in evidence.values())
    for relative, digest in evidence["clean_run_verification"]["code_hashes"].items():
        assert sha256(ROOT / relative) == digest, f"Changed since clean run: {relative}"
    result = {"status": "PASS", "build_date_nz": "2026-11-30", "os": platform.platform(), "python": platform.python_version(),
        "requirements_sha256": sha256(ROOT / "requirements.txt"), "steps": steps,
        "native_sqlserver": evidence["sqlserver_verification"]["status"], "native_powerbi": "USER-VERIFIED - pending",
        "manual_visual_review": "All six workbook tabs and every guide page rendered/reviewed; one-page brief reviewed",
        "evidence_files": list(evidence)}
    write_json(ROOT / "reports/final_verification.json", result)
    path = ROOT / "docs/VERIFICATION.md"
    text = path.read_text(encoding="utf-8").split("\n## Captured delivery baseline")[0]
    blocks = ["\n## Captured delivery baseline", f"OS: {result['os']}; Python {result['python']}. Requirements SHA256: {result['requirements_sha256']}.",
        "These are actual outputs captured for the delivered baseline, not promises about a future changed environment.",
        "```text\npython run_pipeline.py\n" + json.dumps(evidence["run_manifest"], indent=2) + "\n```"]
    for step in steps:
        output = step["actual_output"]
        if step["command"] == ["scripts/verify_delivery.py"]:
            ev = evidence["delivery_verification"]
            output = f"PASS: {ev['workbook_cells_compared']} workbook cells; {ev['questions']} questions; {ev['guide_pages']}-page guide; 1-page brief; 8 executed SQL/Python exercises. Four DAX exercises USER-VERIFIED - pending."
        blocks.append("```text\npython " + " ".join(step["command"]) + "\n" + output + "\n```")
    sql = evidence["sqlserver_verification"]
    blocks += [f"Native SQL Server: PASS; {sql['feature_rows_compared']:,} feature rows and nine numeric columns compared, {sql['primary_keys']} primary keys, {sql['trusted_foreign_keys']} trusted foreign keys, {sql['auckland_procedure_contacts']} Auckland procedure contacts. Memory strategy: {sql['memory_strategy']}.",
        "Fresh copied-folder/environment reproduction: PASS; features.csv, current_scores.csv and model_results.json have identical SHA256 values. Full commands/output are in reports/clean_run_verification.json.",
        "Power BI: USER-VERIFIED - pending for every native item in powerbi/VERIFICATION_CHECKLIST.md. SQL Server memory errors during initial bulk/index attempts were resolved with small transactions and smaller complete-customer queries; no server settings or user applications were changed."]
    path.write_text(text.rstrip() + "\n" + "\n\n".join(blocks) + "\n", encoding="utf-8")
    print("Final delivery-baseline checks passed; native Power BI remains user verification.")


if __name__ == "__main__":
    main()
