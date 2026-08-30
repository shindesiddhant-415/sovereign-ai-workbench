import streamlit as st
import requests

def ask_ollama(model, prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": model, "prompt": prompt, "stream": False}
    )
    return response.json()["response"]

def route(user_input, uploaded_file=None):
    """Very simple, explainable routing logic."""
    if uploaded_file is not None:
        fname = uploaded_file.name.lower()
        if fname.endswith((".png", ".jpg", ".jpeg", ".pdf")):
            return "vision/ocr", None  # handled separately, no LLM call here

    code_keywords = ["code", "python", "script", "function", "calculate", "compute", "program"]
    if any(kw in user_input.lower() for kw in code_keywords):
        return "coder", "qwen2.5-coder:1.5b"

    return "reasoning", "qwen2.5:3b-instruct"

st.title("Sovereign AI Workbench — Prototype")
st.caption("Local models only. No internet calls. (Confirm Wi-Fi is off for real demo.)")

user_input = st.text_area("Enter your task:")
uploaded_file = st.file_uploader("Or upload a file (image/PDF for scanned doc tasks)")

if st.button("Run"):
    task_type, model = route(user_input, uploaded_file)

    st.write(f"**Routing decision:** `{task_type}`" + (f" → model: `{model}`" if model else ""))

    if task_type == "vision/ocr":
        st.warning("Vision/OCR pipeline not wired up yet — next step.")
    else:
        with st.spinner(f"Running on {model}..."):
            result = ask_ollama(model, user_input)
        st.markdown("### Response")
        st.write(result)