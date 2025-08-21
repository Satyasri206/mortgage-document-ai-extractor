import os
import json
from pathlib import Path
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.output_parsers import StructuredOutputParser, ResponseSchema

load_dotenv()  # Load API key from .env


def load_cleaned_text(clean_file: Path) -> str:
    """Flatten OCR JSON into a text block for AI."""
    with open(clean_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    text_blocks = []
    for page, blocks in data.items():
        for block in blocks:
            text_blocks.append(block["text"])
    return "\n".join(text_blocks)


def extract_fields_with_ai(text: str, model="gemini-1.5-flash") -> dict:
    """Send text to Gemini AI and extract structured fields with enforced schema."""

    llm = ChatGoogleGenerativeAI(model=model, temperature=0)

    # Define the schema we expect
    response_schemas = [
        ResponseSchema(name="borrowers", description="Borrower names and relationship"),
        ResponseSchema(name="loan_amount", description="Loan amount in $ format"),
        ResponseSchema(name="recording_date", description="Recording date"),
        ResponseSchema(name="recording_location", description="Location of recording"),
        ResponseSchema(name="lender_name", description="Lender company name"),
        ResponseSchema(name="lender_nmls_id", description="Lender NMLS ID"),
        ResponseSchema(name="broker_name", description="Broker name (null if not available)"),
        ResponseSchema(name="loan_originator_name", description="Loan originator name"),
        ResponseSchema(name="loan_originator_nmls_id", description="Loan originator NMLS ID"),
    ]

    parser = StructuredOutputParser.from_response_schemas(response_schemas)
    format_instructions = parser.get_format_instructions()

    # Build prompt
    prompt_template = f"""
You are an expert in reading OCR mortgage documents. 
Extract the following fields strictly as JSON.

{format_instructions}

Text:
{text}
"""

    result = llm.invoke(prompt_template)

    try:
        return parser.parse(result.content)
    except Exception as e:
        print("⚠️ Parsing failed. Raw model output was:\n", result.content)
        raise e


def process_file(clean_file: Path, output_dir: Path):
    """Process one cleaned OCR file with Gemini AI."""
    text = load_cleaned_text(clean_file)
    fields = extract_fields_with_ai(text)

    out_path = output_dir / clean_file.name.replace("_clean.json", "_final.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(fields, f, indent=2)

    print(f"✅ AI extraction saved: {out_path}")
    return out_path


def main():
    project_root = Path(__file__).resolve().parents[1]
    input_dir = project_root / "data" / "outputs"
    output_dir = project_root / "data" / "outputs"

    for clean_file in input_dir.glob("*_clean.json"):
        process_file(clean_file, output_dir)


if __name__ == "__main__":
    main()
