import pytesseract
from PIL import Image
import requests
from docx import Document

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def extract_text(image_path):
    img = Image.open(image_path)
    return pytesseract.image_to_string(img)

def ask_ollama(model, prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": model, "prompt": prompt, "stream": False}
    )
    return response.json()["response"]

def draft_approval_note(ocr_text):
    prompt = f"""You are drafting an internal approval note based on an inspection report.

Here is the extracted report text:
---
{ocr_text}
---

Write a formal approval note with these sections:
1. Summary of Findings
2. Risk Assessment
3. Recommended Action
4. Approval Status (write "Pending Review")

Keep it concise and professional."""
    return ask_ollama("qwen2.5:3b-instruct", prompt)

def save_as_docx(content, filename="approval_note.docx"):
    doc = Document()
    doc.add_heading("Approval Note", level=1)
    for line in content.split("\n"):
        if line.strip():
            doc.add_paragraph(line)
    doc.save(filename)
    print(f"Saved: {filename}")

if __name__ == "__main__":
    print("Step 1: OCR extraction...")
    ocr_text = extract_text("sample_report.png")
    print(ocr_text)

    print("\nStep 2: Drafting approval note...")
    note = draft_approval_note(ocr_text)
    print(note)

    print("\nStep 3: Saving as Word doc...")
    save_as_docx(note)