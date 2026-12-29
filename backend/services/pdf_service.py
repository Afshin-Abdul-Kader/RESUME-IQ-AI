import pymupdf


def extract_pdf_text(data: bytes) -> str:
    """
    Extract readable text from a PDF file using PyMuPDF.

    Raises:
        ValueError: If the PDF is invalid, encrypted, or contains no extractable text.
    """

    if not data:
        raise ValueError("The uploaded PDF is empty.")

    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:

            if doc.needs_pass:
                raise ValueError(
                    "This PDF is password-protected. Please upload an unlocked PDF."
                )

            if doc.page_count == 0:
                raise ValueError("The PDF contains no pages.")

            extracted_text = []

            for page in doc:
                page_text = page.get_text("text")

                if page_text.strip():
                    extracted_text.append(page_text.strip())

            text = "\n\n".join(extracted_text).strip()

            if not text:
                raise ValueError(
                    "No readable text found. This may be a scanned PDF."
                )

            return text

    except ValueError:
        raise

    except Exception as error:
        raise ValueError(
            "Unable to read this PDF. Please upload a valid PDF file."
        ) from error