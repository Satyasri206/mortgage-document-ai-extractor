import json
import re
from pathlib import Path


def fix_common_ocr_errors(text: str) -> str:
    """
    Fix frequent OCR misreads like 'O' vs '0' and currency detection.
    """
    if not text:
        return text

    # Replace common misreads
    text = text.replace("O", "0") if re.search(r"\dO\d", text) else text
    text = text.replace("l", "1") if re.search(r"\dl\d", text) else text

    # Normalize currency
    text = re.sub(r"(\d+)\s*\$", r"$\1", text)  # "1000 $" → "$1000"
    text = re.sub(r"\$[\s]*(\d)", r"$\1", text) # "$ 1000" → "$1000"

    # Remove multiple spaces
    text = re.sub(r"\s{2,}", " ", text)

    return text.strip()


def preprocess_ocr_file(ocr_file: Path, output_dir: Path):
    """
    Preprocess a single OCR JSON file.
    """
    with open(ocr_file, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    cleaned_output = {}

    for page, results in raw_data.items():
        cleaned_blocks = []
        if not results or not results[0]:
            continue

        for block in results[0]:  # PaddleOCR format: results[0] = list of blocks
            bbox, (text, conf) = block
            text = fix_common_ocr_errors(text)
            cleaned_blocks.append({
                "bbox": bbox,
                "text": text,
                "confidence": conf
            })

        cleaned_output[page] = cleaned_blocks

    # Save cleaned JSON
    out_path = output_dir / ocr_file.name.replace("_ocr.json", "_clean.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(cleaned_output, f, indent=2, ensure_ascii=False)

    print(f"✅ Preprocessed OCR saved: {out_path}")
    return out_path


def main():
    project_root = Path(__file__).resolve().parents[1]
    ocr_dir = project_root / "data" / "outputs"
    output_dir = project_root / "data" / "outputs"

    for file in ocr_dir.glob("*_ocr.json"):
        print(f"Cleaning OCR file: {file.name}")
        preprocess_ocr_file(file, output_dir)


if __name__ == "__main__":
    main()
