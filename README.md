# Sovereign On-Premise AI Workbench

A fully offline, self-hosted AI assistant for confidential industrial workflows — built for **SIH Problem Statement 26117 (MRPL)**.

Runs entirely on local hardware via [Ollama](https://ollama.com). No data — text, images, or files — ever leaves the machine. Verified by running the full pipeline with the network connection physically disabled.

## What it does

- **Auto-routes tasks** to the right local model — a coding request goes to a code-specialized model, a document/reasoning request goes to a general-purpose model, an image upload goes to the OCR pipeline.
- **Reads scanned/handwritten documents** via OCR and drafts a structured, formal approval note from the extracted findings.
- **Grounds its answers in internal knowledge** — a local vector database (ChromaDB) stores organizational SOPs, and relevant ones are automatically retrieved and injected into the model's context (RAG).
- **Runs AI-generated code safely** inside an isolated Docker container with `--network none`, so generated code executes with zero network access and zero risk to the host machine.
- **Produces real deliverables** — a downloadable `.docx` approval note, not just chat text.
## Application Screenshots

- **Scanned inspection report → OCR extraction → RAG-grounded approval note draft**
  ![Scanned Report OCR](screenshots/Sample_Report_and_Scanned_Report_OCR.png)

- **Full working walkthrough** (extraction → complete drafted note → download button): [View PDF](screenshots/Scanned_Report_OCR_and_Approval_Working.pdf)

- **Coding task** — generated code executed and verified inside a network-isolated Docker sandbox
  ![Sandbox Verified Output](screenshots/Coding_Task_Sandbox_Verified_Output.png)

- **Local knowledge base** — SOP added for RAG grounding
  ![Knowledge Base SOP](screenshots/Knowledge_Base_SOP_Added.png)

- **General reasoning task** with model auto-routing
  ![Reasoning Task Routing](screenshots/Reasoning_Task_Model_Routing.png)

- **Sample generated deliverable:** [Download approval_note.docx](screenshots/approval_note.docx)

## Architecture

```
Streamlit UI
     |
  Router (keyword + file-type based)
     |
  -------------------------------------------------
  |                |                |              |
Reasoning       Coder model      Tesseract OCR   ChromaDB
model            (Docker          (reads scanned    (local vector DB —
(Ollama)         sandboxed        images)           stores & retrieves
                 execution)                          SOPs for RAG)
  |                |                |              |
  ------------------------------------------------- 
                     |
           python-docx (writes real .docx files)
```


## Tech stack

| Component | Tool | Why |
|---|---|---|
| Model serving | [Ollama](https://ollama.com) | Runs open-weight LLMs 100% locally via a local REST API |
| Reasoning model | `qwen2.5:3b-instruct` | General reasoning, summarization, document drafting |
| Coding model | `qwen2.5-coder:1.5b` | Code-specialized, better at generating correct Python |
| OCR | Tesseract (`pytesseract`) | Extracts text from scanned/handwritten images, fully offline |
| Sandbox | Docker (`--network none`) | Executes AI-generated code in isolation with zero network access |
| Knowledge base / RAG | [ChromaDB](https://www.trychroma.com/) | Local vector database for grounding responses in internal SOPs |
| Document generation | `python-docx` | Produces real, downloadable Word approval notes |
| Interface | [Streamlit](https://streamlit.io) | Single unified web UI tying all of the above together |

## Project structure

| File | Purpose |
|---|---|
| `app_full.py` | **Main app** — the unified Streamlit interface (router + OCR pipeline + coding sandbox + RAG, all in one) |
| `pipeline.py` | Standalone script: scanned image → OCR → RAG-grounded approval note → `.docx` (kept as a CLI fallback) |
| `sandbox_task.py` | Standalone script: task → generated Python code → Docker sandbox execution (kept as a CLI fallback) |
| `test_api.py` | Minimal script to verify Ollama's local API is reachable |
| `test_ocr.py` | Minimal script to verify Tesseract OCR is working |
| `test_distances.py` | Utility to inspect ChromaDB similarity-search distance scores (used to tune the RAG relevance threshold) |
| `sample_report.png` | Sample scanned inspection report used for testing the OCR → approval note pipeline |

## Setup

**Prerequisites:** [Ollama](https://ollama.com/download), [Docker Desktop](https://www.docker.com/products/docker-desktop/), [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (Windows build)

```bash
# 1. Pull the models
ollama pull qwen2.5:3b-instruct
ollama pull qwen2.5-coder:1.5b

# 2. Install Python dependencies
pip install requests streamlit pytesseract pillow python-docx chromadb

# 3. Update the Tesseract path in app_full.py if needed
#    (default: C:\Program Files\Tesseract-OCR\tesseract.exe)

# 4. Run the app
python -m streamlit run app_full.py
```

## Proof of offline operation

The entire pipeline — OCR extraction, RAG retrieval, LLM reasoning, code generation, and sandboxed execution — was tested and confirmed working with the machine's Wi-Fi **physically disabled**, demonstrating that no step in this system depends on an external network connection.

## Hardware note

Developed and tested on an NVIDIA RTX 3050 (6GB VRAM), using small quantized models to fit consumer hardware. The architecture is model-size-agnostic — swapping in larger open-weight models (e.g., 70B+/120B-class) on production-grade GPU hardware requires no changes to the routing, tool-calling, or RAG logic, only larger model names in the config.

## Team

Spartans — Smart India Hackathon 2026