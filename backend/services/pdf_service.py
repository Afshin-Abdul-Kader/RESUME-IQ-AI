import fitz

def extract_pdf_text(data: bytes) -> str:
    chunks = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            chunks.append(page.get_text("text"))
    return "\n".join(chunks)
