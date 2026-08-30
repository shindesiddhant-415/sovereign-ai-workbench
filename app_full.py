import streamlit as st
import requests
import subprocess
import re
import os
from docx import Document
import pytesseract
from PIL import Image
import chromadb

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ---------- Core LLM call ----------
def ask_ollama(model, prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": model, "prompt": prompt, "stream": False}
    )
    return response.json()["response"]

# ---------- Router ----------
def route(user_input, uploaded_file=None):
    if uploaded_file is not None:
        fname = uploaded_file.name.lower()
        if fname.endswith((".png", ".jpg", ".jpeg")):
            return "vision/ocr", None

    code_keywords = ["code", "python", "script", "function", "calculate", "compute", "program", "flow rate"]
    if any(kw in user_input.lower() for kw in code_keywords):
        return "coder", "qwen2.5-coder:1.5b"

    return "reasoning", "qwen2.5:3b-instruct"

# ---------- OCR + Approval Note pipeline ----------
def extract_text(image_file):
    img = Image.open(image_file)
    return pytesseract.image_to_string(img)

def draft_approval_note(ocr_text, context=""):
    prompt = f"""You are drafting an internal approval note based on an inspection report.
{f"Relevant SOP/reference context: {context}" if context else ""}

Extracted report text:
---
{ocr_text}
---

Write a formal approval note with these sections:
1. Summary of Findings
2. Risk Assessment
3. Recommended Action
4. Approval Status (write "Pending Review")
"""
    return ask_ollama("qwen2.5:3b-instruct", prompt)

def save_as_docx(content, filename="approval_note.docx"):
    doc = Document()
    doc.add_heading("Approval Note", level=1)
    for line in content.split("\n"):
        if line.strip():
            doc.add_paragraph(line)
    doc.save(filename)
    return filename

# ---------- Coding sandbox pipeline ----------
def generate_code(task_description):
    prompt = f"""Write a Python script that solves this task:
{task_description}

Rules:
- Wrap your ENTIRE response in a single ```python code block.
- Do not write any text before or after the code block.
- Always include any necessary import statements at the top.
- Use only plain ASCII characters (no special symbols like superscripts).
- Print the final result clearly using print().
"""
    raw = ask_ollama("qwen2.5-coder:1.5b", prompt)
    match = re.search(r"```python\s*(.*?)```", raw, re.DOTALL)
    code = match.group(1).strip() if match else raw.strip()

    common_imports = {"math": "import math", "random": "import random", "datetime": "import datetime"}
    for module, import_line in common_imports.items():
        if module + "." in code and import_line not in code:
            code = import_line + "\n" + code
    return code

def run_in_sandbox(code, filename="generated_task.py"):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(code)
    abs_path = os.path.abspath(filename)
    docker_cmd = [
        "docker", "run", "--rm", "--network", "none",
        "-v", f"{abs_path}:/app/{filename}",
        "python:3.11-slim", "python", f"/app/{filename}"
    ]
    result = subprocess.run(docker_cmd, capture_output=True, text=True, timeout=30)
    return result.stdout, result.stderr

# ---------- RAG: local knowledge base ----------
chroma_client = chromadb.PersistentClient(path="./chroma_db")
kb_collection = chroma_client.get_or_create_collection(name="sop_knowledge_base")

def add_to_kb(doc_id, text):
    kb_collection.upsert(documents=[text], ids=[doc_id])

def query_kb(query_text, n_results=2, max_distance=1.0):
    if kb_collection.count() == 0:
        return ""
    results = kb_collection.query(query_texts=[query_text], n_results=n_results)
    docs = results.get("documents", [[]])[0]
    distances = results.get("distances", [[]])[0]

    relevant_docs = [doc for doc, dist in zip(docs, distances) if dist < max_distance]
    return "\n---\n".join(relevant_docs)

# ---------- Streamlit UI ----------
st.title("Sovereign AI Workbench — Prototype")
st.caption("All models run locally via Ollama. No internet calls at any point.")

tab1, tab2, tab3 = st.tabs(["General Task", "Scanned Report → Approval Note", "Knowledge Base"])

with tab1:
    user_input = st.text_area("Enter your task:")
    if st.button("Run Task"):
        task_type, model = route(user_input)
        st.write(f"**Routing decision:** `{task_type}`" + (f" → model: `{model}`" if model else ""))
        results = kb_collection.query(query_texts=["corrosion inspection findings"], n_results=2)
        print(results["distances"])

        if task_type == "coder":
            with st.spinner("Generating code..."):
                code = generate_code(user_input)
            st.code(code, language="python")
            with st.spinner("Running in sandboxed container (--network none)..."):
                stdout, stderr = run_in_sandbox(code)
            st.markdown("**Output:**")
            st.text(stdout if stdout else stderr)
        else:
            context = query_kb(user_input)
            with st.spinner(f"Running on {model}..."):
                prompt = f"Context from internal knowledge base:\n{context}\n\nTask: {user_input}" if context else user_input
                result = ask_ollama(model, prompt)
            if context:
                st.caption("Grounded using internal knowledge base match.")
            st.markdown("### Response")
            st.write(result)

with tab2:
    uploaded_file = st.file_uploader("Upload a scanned report (image)", type=["png", "jpg", "jpeg"])
    if uploaded_file and st.button("Process Report"):
        st.write("**Routing decision:** `vision/ocr` → Tesseract OCR + `qwen2.5:3b-instruct`")
        with st.spinner("Extracting text via OCR..."):
            ocr_text = extract_text(uploaded_file)
        st.text_area("Extracted Text", ocr_text, height=150)

        context = query_kb(ocr_text)
        with st.spinner("Drafting approval note..."):
            note = draft_approval_note(ocr_text, context)
        if context:
            st.caption("Grounded using internal knowledge base match.")
        st.markdown("### Drafted Approval Note")
        st.write(note)

        filename = save_as_docx(note)
        with open(filename, "rb") as f:
            st.download_button("Download Approval Note (.docx)", f, file_name=filename)

with tab3:
    st.write("Add internal SOPs/manuals so the assistant can ground its answers in them.")
    doc_id = st.text_input("Document name/ID (e.g., 'SOP-Heat-Exchanger')")
    doc_text = st.text_area("Paste document text here")
    if st.button("Add to Knowledge Base"):
        if doc_id and doc_text:
            add_to_kb(doc_id, doc_text)
            st.success(f"Added '{doc_id}' to knowledge base.")
    st.write(f"Documents currently in knowledge base: {kb_collection.count()}")