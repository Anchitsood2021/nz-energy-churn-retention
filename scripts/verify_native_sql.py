"""Reconcile the already-loaded dedicated SQL database without reloading data."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.warehouse import verify_sqlserver_existing

if __name__ == "__main__":
    verify_sqlserver_existing()
