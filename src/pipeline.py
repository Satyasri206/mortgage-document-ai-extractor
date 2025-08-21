import os
from pathlib import Path
import subprocess


def run_step(script: str):
    """Helper to run each step as a subprocess."""
    print(f"\n🚀 Running {script} ...")
    result = subprocess.run(["python", script], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"❌ Error in {script}")
        print(result.stderr)
        exit(1)
    else:
        print(result.stdout)


def main():
    project_root = Path(__file__).resolve().parents[1]
    src = project_root / "src"

    steps = [
    "pdf_to_images_converter.py",   # Step 1
    "ocr_extraction.py",
    "preprocessing.py",
    "ai_extraction.py",
    "validation.py",
]


    for step in steps:
        run_step(str(src / step))

    print("\n✅ Full pipeline completed!")
    print("👉 Check data/outputs/ for final _validated.json files.")


if __name__ == "__main__":
    main()
