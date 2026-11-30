"""Reproduce Project 3 from pinned public context and deterministic synthetic data."""
from __future__ import annotations
import os
for _name in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"]:
    os.environ.setdefault(_name, "2")
import argparse
import logging
import time
from src.utils import ROOT, setup, write_json


def main() -> None:
    """Run generation, features, SQL, models, native report and documentation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-only", action="store_true", help="Generate data and models, without delivery assets")
    parser.add_argument("--reuse-model", action="store_true", help="Refresh delivery assets using existing verified model outputs")
    parser.add_argument("--sqlserver", action="store_true", help="Load and verify the dedicated local SQL Server database")
    parser.add_argument("--rebuild-powerbi", action="store_true", help="Replace the generated report; back up your edits first")
    parser.add_argument("--score-input")
    parser.add_argument("--score-output", default=str(ROOT / "outputs/project3/batch_scores.csv"))
    args = parser.parse_args()
    setup()
    started = time.perf_counter()
    if args.score_input:
        from src.modelling import batch_score
        batch_score(args.score_input, args.score_output)
        logging.info("Scored %s", args.score_output)
        return
    if not args.reuse_model:
        from src.data import generate, clean, features
        from src.modelling import fit_evaluate
        generate()
        customers, monthly, outcomes = clean()
        f = features(customers, monthly, outcomes)
        fit_evaluate(f)
    if not args.core_only:
        from src.delivery import build_delivery
        build_delivery(sqlserver=args.sqlserver, rebuild_powerbi=args.rebuild_powerbi)
    write_json(ROOT / "reports/run_manifest.json", {"status": "PASS", "elapsed_seconds": round(time.perf_counter() - started, 2),
        "reused_model": args.reuse_model, "core_only": args.core_only, "sqlserver_requested": args.sqlserver})
    logging.info("Completed in %.1f seconds", time.perf_counter() - started)


if __name__ == "__main__":
    main()
