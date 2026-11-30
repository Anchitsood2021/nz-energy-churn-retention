"""Build in a fresh copied folder and fresh venv; compare independently saved outputs."""
from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils import ROOT, sha256, write_json


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume-folder", help="Resume a previously created isolated check folder under this project's tmp")
    args = parser.parse_args()
    (ROOT / "tmp").mkdir(exist_ok=True)
    if args.resume_folder:
        target = Path(args.resume_folder).resolve()
        target.relative_to((ROOT / "tmp").resolve())
        if not target.name.startswith("cleanroom-") or not (target / ".venv").is_dir():
            raise ValueError("Resume requires an existing isolated check environment")
    else:
        target = Path(tempfile.mkdtemp(prefix="cleanroom-", dir=ROOT / "tmp"))
    expected = {str(p.relative_to(ROOT)): sha256(p) for p in [ROOT / "data/processed/features.csv", ROOT / "data/processed/current_scores.csv", ROOT / "reports/model_results.json"]}
    code_hashes = {str(p.relative_to(ROOT)): sha256(p) for folder in ["src", "tests", "scripts"] for p in (ROOT / folder).glob("*.py")}
    for name in ["src", "tests", "scripts", "config", "sql", "docs", ".github"]:
        shutil.copytree(ROOT / name, target / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ["run_pipeline.py", "requirements.txt", "pyproject.toml", "LICENSE", ".gitignore", ".env.example"]:
        shutil.copy2(ROOT / name, target / name)
    (target / "data").mkdir(exist_ok=True)
    shutil.copy2(ROOT / "data/source_switching.csv", target / "data/source_switching.csv")
    (target / "outputs/project3").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "outputs/project3/Project_3_Interview_Bank.xlsx", target / "outputs/project3/Project_3_Interview_Bank.xlsx")
    env = target / ".venv"
    if not env.exists():
        subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
    python = env / "Scripts/python.exe" if sys.platform == "win32" else env / "bin/python"
    steps = [[str(python), "-m", "pip", "install", "-r", "requirements.txt"],
        [str(python), "-m", "pip", "check"], [str(python), "run_pipeline.py"],
        [str(python), "-m", "pytest", "-q"], [str(python), "-m", "ruff", "check", "src", "tests", "scripts", "run_pipeline.py"],
        [str(python), "scripts/verify_delivery.py"]]
    started = time.perf_counter()
    results = []
    for command in steps:
        print("Running:", " ".join(command[1:]), flush=True)
        done = subprocess.run(command, cwd=target, text=True, capture_output=True, timeout=600, encoding="utf-8", errors="replace")
        results.append({"command": command[1:], "exit_code": done.returncode, "output": (done.stdout + done.stderr)[-9000:]})
        write_json(ROOT / "reports/clean_run_verification.json", {"status": "RUNNING" if done.returncode == 0 else "FAIL", "steps": results})
        if done.returncode:
            print(done.stdout + done.stderr)
            raise RuntimeError("Clean-environment check failed")
    compared = {name: {"expected": digest, "actual": sha256(target / name)} for name, digest in expected.items()}
    assert all(v["expected"] == v["actual"] for v in compared.values()), compared
    write_json(ROOT / "reports/clean_run_verification.json", {"status": "PASS", "fresh_environment": str(env), "generated_data_copied": False,
        "resumed_existing_isolated_environment": bool(args.resume_folder),
        "elapsed_seconds": round(time.perf_counter() - started, 2), "steps": results, "deterministic_hashes": compared, "code_hashes": code_hashes,
        "native_sqlserver": "Separate local native verification", "native_powerbi": "USER-VERIFIED - pending"})
    print("Fresh-environment reproduction, tests and delivery verification passed.", flush=True)


if __name__ == "__main__":
    main()
