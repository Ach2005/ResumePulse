import os
from pdfminer.high_level import extract_text
from docx import Document
import pytesseract
import pymupdf
from PIL import Image

# Tesseract installation path
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


def extract_pdf_text(file_path):
    """
    First tries normal PDF text extraction.
    If little/no text is found, automatically uses OCR.
    """

    try:
        text = extract_text(file_path)

        # Normal text-based PDF
        if text and len(text.strip()) >= 50:
            return text.strip()

    except Exception as e:
        print(f"PDF text extraction failed: {e}")

    # Scanned/image-based PDF
    print("Little or no text found. Trying OCR...")
    return extract_pdf_with_ocr(file_path)


def extract_pdf_with_ocr(file_path):
    """
    Extract text from scanned/image-based PDF using OCR.
    """

    extracted_text = []

    try:
        pdf = pymupdf.open(file_path)

        for page_number, page in enumerate(pdf):

            print(f"OCR processing page {page_number + 1}...")

            # Render PDF page as a high-resolution image
            pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))

            image = Image.frombytes(
                "RGB",
                [pix.width, pix.height],
                pix.samples
            )

            # Run OCR
            text = pytesseract.image_to_string(image)

            if text.strip():
                extracted_text.append(text)

        pdf.close()

    except Exception as e:
        print(f"OCR extraction failed: {e}")

    return "\n".join(extracted_text).strip()


def extract_docx_text(file_path):
    """
    Extract text from DOCX files.
    """

    try:
        document = Document(file_path)

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        return "\n".join(paragraphs).strip()

    except Exception as e:
        print(f"DOCX extraction failed: {e}")
        return ""


def extract_resume_text(file_path):
    """
    Detect file type and extract resume text.
    """

    extension = os.path.splitext(file_path)[1].lower()

    if extension == ".pdf":
        return extract_pdf_text(file_path)

    elif extension == ".docx":
        return extract_docx_text(file_path)

    elif extension == ".doc":
        return extract_docx_text(file_path)

    else:
        raise ValueError(f"Unsupported file format: {extension}")