from pathlib import Path
import subprocess
import sys

BASE_DIR = Path(__file__).parent
steps = [
    "process_invoice.py",
    "reconcile_invoices.py",
    "export_summary.py",
    "save_to_db.py",
    "show_summary.py",
]

def main() -> None:
    # Subprocess: a way for Python to launch and run another script or command automatically.
    for script_name in steps:
        script_path = BASE_DIR / script_name
        print(f"\n--- Running {script_name} ---")
        result = subprocess.run([sys.executable, str(script_path)], check=False)
        if result.returncode != 0:
            print(f"Stopped because {script_name} exited with code {result.returncode}.")
            return
    print("\nPipeline finished! Check 'outputs\\reconciliation_summary.csv'.")


if __name__ == "__main__":
    main()