import json
import re
from pathlib import Path
from typing import Dict, Any


def normalize_loan_amount(amount: str) -> str:
    if not amount:
        return None
    digits = re.sub(r"[^\d.]", "", amount)
    try:
        return "${:,.2f}".format(float(digits))
    except ValueError:
        return amount


def normalize_date(date_str: str) -> str:
    """Try to standardize date format as 'Month D, YYYY'."""
    if not date_str:
        return None

    # Remove unwanted chars
    date_str = date_str.strip().replace(",", "")

    # Common OCR issues
    date_str = date_str.replace("O", "0")

    # Already fine? Return
    if re.match(r"^[A-Za-z]+\s+\d{1,2},\s*\d{4}$", date_str):
        return date_str

    # Try to detect yyyy-mm-dd
    m = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", date_str)
    if m:
        import calendar
        year, month, day = map(int, m.groups())
        month_name = calendar.month_name[month]
        return f"{month_name} {day}, {year}"

    return date_str


def normalize_nmls(nmls: str) -> str:
    if not nmls:
        return None
    digits = re.sub(r"\D", "", str(nmls))
    return digits if digits else None


def validate_and_normalize(data: Dict[str, Any]) -> Dict[str, Any]:
    """Clean and standardize AI-extracted fields."""

    data["loan_amount"] = normalize_loan_amount(data.get("loan_amount"))
    data["recording_date"] = normalize_date(data.get("recording_date"))
    data["lender_nmls_id"] = normalize_nmls(data.get("lender_nmls_id"))
    data["loan_originator_nmls_id"] = normalize_nmls(data.get("loan_originator_nmls_id"))

    if not data.get("broker_name"):
        data["broker_name"] = None

    return data


def process_file(final_file: Path, output_dir: Path):
    """Validate one AI JSON file and save normalized version."""
    with open(final_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    cleaned = validate_and_normalize(data)

    out_path = output_dir / final_file.name.replace("_final.json", "_validated.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, indent=2)

    print(f"✅ Validated JSON saved: {out_path}")
    return out_path


def main():
    project_root = Path(__file__).resolve().parents[1]
    input_dir = project_root / "data" / "outputs"
    output_dir = project_root / "data" / "outputs"

    for final_file in input_dir.glob("*_final.json"):
        process_file(final_file, output_dir)


if __name__ == "__main__":
    main()
