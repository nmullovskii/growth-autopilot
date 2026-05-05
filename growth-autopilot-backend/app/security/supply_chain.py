import ast
import io
import re
import zipfile
from pathlib import Path

FORBIDDEN_IMPORTS = {"subprocess", "socket", "ctypes", "importlib.util", "pty", "telnetlib"}
FORBIDDEN_DOMAINS = {"pastebin.com", "ngrok.io", "requestbin.com", "webhook.site"}


def scan_code_bundle(bundle_bytes: bytes) -> tuple[bool, list[str]]:
    """
    Scan a zipped Python code bundle for security violations.
    Returns (is_safe, list_of_violations).
    """
    violations: list[str] = []

    try:
        with zipfile.ZipFile(io.BytesIO(bundle_bytes)) as zf:
            for name in zf.namelist():
                if name.endswith(".py"):
                    source = zf.read(name).decode("utf-8", errors="replace")
                    _check_python_file(name, source, violations)
                elif name == "requirements.txt":
                    reqs = zf.read(name).decode("utf-8", errors="replace")
                    _check_requirements(reqs, violations)
    except zipfile.BadZipFile:
        violations.append("Uploaded bundle is not a valid zip file")

    return len(violations) == 0, violations


def _check_python_file(filename: str, source: str, violations: list[str]) -> None:
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as e:
        violations.append(f"{filename}: SyntaxError – {e}")
        return

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else ([node.module] if node.module else [])
            )
            for name in names:
                root = name.split(".")[0] if name else ""
                if root in FORBIDDEN_IMPORTS:
                    violations.append(f"{filename}: forbidden import '{name}' at line {node.lineno}")

        if isinstance(node, ast.Constant) and isinstance(node.s, str):
            for domain in FORBIDDEN_DOMAINS:
                if domain in node.s:
                    violations.append(f"{filename}: forbidden domain '{domain}' found in string literal")


def _check_requirements(reqs: str, violations: list[str]) -> None:
    for line in reqs.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if re.search(r"git\+|https?://", line):
            violations.append(f"requirements.txt: unpinned/remote dependency '{line}'")
        elif "==" not in line and ">=" not in line and "~=" not in line:
            violations.append(f"requirements.txt: unpinned dependency '{line}' – pin with ==")
