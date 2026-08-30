import pytesseract
from PIL import Image

# Update this path to wherever your Tesseract installer put it
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def extract_text(image_path):
    img = Image.open(image_path)
    text = pytesseract.image_to_string(img)
    return text

if __name__ == "__main__":
    text = extract_text("sample_report.png")
    print("EXTRACTED TEXT:")
    print(text)