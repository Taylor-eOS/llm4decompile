import os
import tempfile
import subprocess

OPT = "O0"
TIMEOUT = 10
BASE = os.path.dirname(os.path.abspath(__file__))
GHIDRA = os.path.join(BASE, "ghidra", "support", "analyzeHeadless")
POSTSCRIPT = os.path.join(BASE, "decompile.py")
PROJECT = "tmp_ghidra_proj"
SOURCE = os.path.join(BASE, "input.txt")
FUNCTION = "func0"

def compile_source(exe_path):
    cmd = ["gcc", f"-{OPT}", "-o", exe_path, SOURCE, "-lm"]
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
    print("Exit code:", result.returncode)
    if result.stdout:
        print("stdout:")
        print(result.stdout)
    if result.stderr:
        print("stderr:")
        print(result.stderr)
    if result.returncode != 0:
        raise RuntimeError("gcc failed")

def run_ghidra(exe_path, pseudo_path, temp_dir):
    cmd = [GHIDRA, temp_dir, PROJECT, "-import", exe_path, "-postScript", POSTSCRIPT, pseudo_path, "-deleteProject"]
    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    print("Exit code:", result.returncode)
    if result.stdout:
        print("stdout:")
        print(result.stdout)
    if result.stderr:
        print("stderr:")
        print(result.stderr)
    if result.returncode != 0:
        raise RuntimeError("Ghidra failed")

def extract_function(pseudo_path):
    with open(pseudo_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    collecting = False
    function = []
    for line in lines:
        if f"Function: {FUNCTION}" in line:
            collecting = True
            continue
        if collecting and line.startswith("// Function:"):
            break
        if collecting:
            function.append(line)
    while function and FUNCTION not in function[0]:
        function.pop(0)
    if not function:
        raise RuntimeError(f"Function '{FUNCTION}' not found")
    return "".join(function).strip()

def write_prompt(pseudocode):
    prompt = "# This is the decompiled pseudo-code from Ghidra:\n" + pseudocode + "\n# Rewrite it as clean source code:\n"
    with open(f"{FUNCTION}.pseudo", "w", encoding="utf-8") as f:
        f.write(prompt)

def main():
    print("SOURCE =", SOURCE)
    print("GHIDRA =", GHIDRA)
    with tempfile.TemporaryDirectory() as temp_dir:
        exe_path = os.path.join(temp_dir, "sample")
        pseudo_path = os.path.join(temp_dir, "sample.c")
        compile_source(exe_path)
        run_ghidra(exe_path, pseudo_path, temp_dir)
        pseudocode = extract_function(pseudo_path)
        write_prompt(pseudocode)

if __name__ == "__main__":
    main()
