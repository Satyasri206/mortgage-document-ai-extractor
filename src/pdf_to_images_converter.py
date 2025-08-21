import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Optional

# 🔍 Debug: show which Python + sys.path we’re using
print("🔍 Running with Python:", sys.executable)
print("🔍 First sys.path entries:", sys.path[:5])

try:
    from pdf2image import convert_from_path
    from PIL import Image
except ModuleNotFoundError as e:
    print("❌ Could not import a required library:", e)
    print("➡️ Try reinstalling inside venv with:")
    print("   pip uninstall -y pdf2image pillow")
    print("   pip install pdf2image pillow")
    sys.exit(1)


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def list_pdfs(input_dir: Path) -> List[Path]:
    return sorted([p for p in input_dir.glob("*.pdf") if p.is_file()])


def convert_pdf_to_images(
    pdf_path: Path,
    output_dir: Path,
    dpi: int = 300,
    fmt: str = "png",
    poppler_path: Optional[str] = None,
) -> List[Path]:
    """
    Convert a single PDF into page images.

    Args:
        pdf_path: path to the input PDF
        output_dir: directory where images will be written (one subfolder per PDF)
        dpi: rasterization DPI (300 is good for OCR)
        fmt: image format ('png' recommended for OCR)
        poppler_path: optional path to Poppler bin (Windows users commonly need this)

    Returns:
        List of written image paths.
    """
    pdf_stem = pdf_path.stem
    pdf_out_dir = output_dir / pdf_stem
    ensure_dir(pdf_out_dir)

    # Convert pages
    images: List[Image.Image] = convert_from_path(
        pdf_path.as_posix(),
        dpi=dpi,
        fmt=fmt,
        poppler_path=poppler_path,
    )

    written: List[Path] = []
    for i, img in enumerate(images, start=1):
        out_name = f"page-{i:03d}.{fmt.lower()}"
        out_path = pdf_out_dir / out_name
        img.save(out_path.as_posix(), fmt.upper(), optimize=False)  # Save lossless
        written.append(out_path)

    return written


def build_manifest(entries: Dict[str, List[str]], manifest_path: Path) -> None:
    """
    Save a simple JSON manifest mapping each PDF to its generated image paths.
    """
    manifest = {"version": "1.0", "items": entries}
    manifest_path.write_text(json.dumps(manifest, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Convert PDFs in data/input_pdfs/ to images in data/images/."
    )
    parser.add_argument(
        "--pdf",
        type=str,
        default=None,
        help="Optional: path to a single PDF to convert. If omitted, process all PDFs in data/input_pdfs/.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Rasterization DPI (default: 300).",
    )
    parser.add_argument(
        "--fmt",
        type=str,
        default="png",
        choices=["png", "jpeg", "jpg", "tiff"],
        help="Output image format (default: png).",
    )
    parser.add_argument(
        "--poppler-path",
        type=str,
        default=os.environ.get("POPPLER_PATH", None),
        help="Path to Poppler bin folder (Windows commonly needs this). "
             "If not provided, will rely on system installation.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    input_dir = project_root / "data" / "input_pdfs"
    output_dir = project_root / "data" / "images"
    ensure_dir(output_dir)

    manifest_entries: Dict[str, List[str]] = {}

    if args.pdf:
        target = Path(args.pdf)
        if not target.exists():
            raise FileNotFoundError(f"PDF not found: {target}")
        pdfs = [target]
    else:
        pdfs = list_pdfs(input_dir)
        if not pdfs:
            print(f"No PDFs found in: {input_dir}")
            return

    total_pages = 0
    for pdf in pdfs:
        print(f"Converting: {pdf.name}")
        written_paths = convert_pdf_to_images(
            pdf_path=pdf,
            output_dir=output_dir,
            dpi=args.dpi,
            fmt=args.fmt,
            poppler_path=args.poppler_path,
        )
        total_pages += len(written_paths)
        manifest_entries[pdf.name] = [str(p.relative_to(project_root)) for p in written_paths]
        print(f"  -> {len(written_paths)} pages -> {output_dir / pdf.stem}")

    manifest_path = project_root / "data" / "images" / "manifest.json"
    build_manifest(manifest_entries, manifest_path)
    print(f"\n✅ Done. Total pages: {total_pages}")
    print(f"📝 Manifest written to: {manifest_path}")


if __name__ == "__main__":
    main()
