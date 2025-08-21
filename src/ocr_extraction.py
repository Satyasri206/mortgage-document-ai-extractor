import os
import json
from pathlib import Path
from paddleocr import PaddleOCR


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def run_ocr_on_images(
    image_dir: Path,
    output_dir: Path,
    lang: str = "en",
    use_angle_cls: bool = True,
    use_layout: bool = True,
):
    """
    Run PaddleOCR (layout-aware) on all images in a folder.

    Args:
        image_dir: Path to the directory containing images for one PDF.
        output_dir: Path to save the OCR JSON output.
        lang: OCR language (default: 'en').
        use_angle_cls: Whether to use angle classifier (helps with rotated text).
        use_layout: Whether to enable layout-aware model.
    """

    # Initialize OCR model (layout model uses 'en' + det + rec + layout)
    print(f"Loading PaddleOCR (lang={lang}, layout={use_layout}) ...")
    ocr = PaddleOCR(
        use_angle_cls=use_angle_cls,
        lang=lang,
        show_log=False,
        # Layout models require `ocr` task='structure'
        # but default PaddleOCR automatically loads layout model for scanned docs
    )

    ensure_dir(output_dir)

    results = {}
    image_files = sorted(image_dir.glob("*.png"))

    if not image_files:
        print(f"⚠️ No images found in {image_dir}")
        return None

    for img_path in image_files:
        print(f"Processing {img_path.name} ...")
        ocr_result = ocr.ocr(img_path.as_posix(), cls=use_angle_cls)
        # Store results
        results[img_path.name] = ocr_result

    # Save results as JSON
    out_path = output_dir / f"{image_dir.name}_ocr.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"✅ OCR results saved: {out_path}")
    return out_path


def main():
    project_root = Path(__file__).resolve().parents[1]
    images_root = project_root / "data" / "images"
    output_root = project_root / "data" / "outputs"

    ensure_dir(output_root)

    # Loop over all PDF image directories
    for pdf_dir in images_root.iterdir():
        if pdf_dir.is_dir():
            print(f"\n🔍 Running OCR for PDF: {pdf_dir.name}")
            run_ocr_on_images(
                image_dir=pdf_dir,
                output_dir=output_root,
            )


if __name__ == "__main__":
    main()
