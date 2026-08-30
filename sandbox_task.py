import requests
import subprocess
import re
import os

def ask_ollama(model, prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": model, "prompt": prompt, "stream": False}
    )
    return response.json()["response"]

def generate_code(task_description):
    prompt = f"""Write a Python script that solves this task:
{task_description}

Rules:
- Wrap your ENTIRE response in a single ```python code block.
- Do not write any text before or after the code block.
- Always include any necessary import statements (e.g., import math) at the top.
- Use only plain ASCII characters in comments and print statements (no special symbols like ³, use "m^3/s" instead).
- Print the final result clearly using print().
"""
    raw = ask_ollama("qwen2.5-coder:1.5b", prompt)

    match = re.search(r"```python\s*(.*?)```", raw, re.DOTALL)
    if match:
        code = match.group(1).strip()
    else:
        match = re.search(r"```\s*(.*?)```", raw, re.DOTALL)
        code = match.group(1).strip() if match else raw.strip()

    # Safety net: inject common imports if referenced but missing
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
        "docker", "run", "--rm",
        "--network", "none",
        "-v", f"{abs_path}:/app/{filename}",
        "python:3.11-slim",
        "python", f"/app/{filename}"
    ]

    result = subprocess.run(docker_cmd, capture_output=True, text=True, timeout=30)
    return result.stdout, result.stderr

if __name__ == "__main__":
    task = "Calculate the flow rate (in m^3/s) through a pipe with diameter 0.15 m and fluid velocity 2.5 m/s using the formula Q = A * v where A is cross-sectional area."

    print("Step 1: Generating code...")
    code = generate_code(task)
    print(code)

    print("\nStep 2: Running in sandboxed container (--network none)...")
    stdout, stderr = run_in_sandbox(code)

    print("\nOutput:")
    print(stdout)
    if stderr:
        print("Errors:")
        print(stderr)