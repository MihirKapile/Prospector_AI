import os
from docx import Document
from PyPDF2 import PdfReader
from pptx import Presentation
from openpyxl import load_workbook

DOCS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "docs")

def extract_docx(path):
    doc = Document(path)
    return "\n".join([p.text for p in doc.paragraphs if p.text.strip()])

def extract_pdf(path):
    reader = PdfReader(path)
    text = []
    for page in reader.pages:
        text.append(page.extract_text() or "")
    return "\n".join(text)

def extract_pptx(path):
    prs = Presentation(path)
    text = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text.append(shape.text)
    return "\n".join(text)

def extract_xlsx(path):
    wb = load_workbook(path, data_only=True)
    text = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        text.append(f"--- Sheet: {sheet} ---")
        for row in ws.iter_rows(values_only=True):
            row_text = [str(cell) for cell in row if cell is not None]
            if row_text:
                text.append(" | ".join(row_text))
    return "\n".join(text)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "data", "docs")
OUTPUT_PATH = os.path.join(BASE_DIR, "data", "client_context.txt")

def process_documents():
    """Main function to orchestrate the document text extraction."""
    extractors = {
        ".docx": extract_docx,
        ".pdf": extract_pdf,
        ".pptx": extract_pptx,
        ".xlsx": extract_xlsx,
    }

    all_extracted_text = []
    
    if not os.path.exists(DOCS_DIR) or not os.listdir(DOCS_DIR):
        print(f"Docs directory is empty or not found at: {DOCS_DIR}")
        return False

    for fname in sorted(os.listdir(DOCS_DIR)):
        _, extension = os.path.splitext(fname)
        extractor_func = extractors.get(extension.lower())

        if extractor_func:
            path = os.path.join(DOCS_DIR, fname)
            try:
                content = extractor_func(path)
                all_extracted_text.append(f"--- Document: {fname} ---\n{content}")
            except Exception as e:
                print(f"Error processing {fname}: {e}")

    if all_extracted_text:
        output_content = "\n\n".join(all_extracted_text)
        with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
            f.write(output_content)
        print(f"✅ Combined text written to {OUTPUT_PATH}")
        return True
    else:
        print("No documents were processed.")
        return False

if __name__ == "__main__":
    process_documents()