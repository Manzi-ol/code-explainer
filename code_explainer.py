#!/usr/bin/env python3
"""Explain the structure of a source file.

Project #49 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

LANGUAGES = {
    ".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript",
    ".java": "Java", ".rb": "Ruby", ".go": "Go", ".rs": "Rust",
    ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++", ".cc": "C++",
    ".cs": "C#", ".php": "PHP", ".sh": "Shell", ".bash": "Shell",
    ".html": "HTML", ".css": "CSS", ".sql": "SQL", ".swift": "Swift",
    ".kt": "Kotlin", ".scala": "Scala", ".lua": "Lua",
}

FUNCTION_RE = re.compile(
    r"^\s*(?:export\s+)?(?:async\s+)?(?:def|function|func|fn|fun)\s+([A-Za-z_$][\w$]*)",
    re.M,
)
CLASS_RE = re.compile(r"^\s*(?:export\s+)?(?:abstract\s+)?(?:class|struct|interface|trait)\s+([A-Za-z_$][\w$]*)", re.M)
IMPORT_RE = re.compile(
    r"^\s*(?:import\s+(.+?)\s*;?$|from\s+(\S+)\s+import\s+(.+)$|#include\s+[<\"]([^>\"]+)[>\"]|using\s+([\w.]+)\s*;|require\s*\(\s*['\"]([^'\"]+)['\"]\s*\))",
    re.M,
)


def detect_language(path: str | Path) -> str:
    return LANGUAGES.get(Path(path).suffix.lower(), "Unknown")


def first_line(doc: str | None) -> str:
    if not doc:
        return ""
    return doc.strip().splitlines()[0].strip()


def function_info(node) -> dict:
    return {
        "name": node.name,
        "args": [arg.arg for arg in node.args.args],
        "line": node.lineno,
        "doc": first_line(ast.get_docstring(node)),
    }


def analyze_python(source: str) -> dict:
    tree = ast.parse(source)
    functions = []
    classes = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(function_info(node))
        elif isinstance(node, ast.ClassDef):
            methods = [
                function_info(child) for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            classes.append({
                "name": node.name,
                "line": node.lineno,
                "bases": [ast.unparse(base) for base in node.bases],
                "methods": methods,
                "doc": first_line(ast.get_docstring(node)),
            })

    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                imports.append(f"{module}.{alias.name}" if module else alias.name)

    return {
        "docstring": first_line(ast.get_docstring(tree)),
        "functions": functions,
        "classes": classes,
        "imports": list(dict.fromkeys(imports)),
    }


def analyze_generic(source: str) -> dict:
    functions = [
        {"name": match.group(1), "args": [], "line": source[:match.start()].count("\n") + 1, "doc": ""}
        for match in FUNCTION_RE.finditer(source)
    ]
    classes = [
        {"name": match.group(1), "line": source[:match.start()].count("\n") + 1, "bases": [], "methods": [], "doc": ""}
        for match in CLASS_RE.finditer(source)
    ]
    imports = []
    for match in IMPORT_RE.finditer(source):
        value = next((group for group in match.groups() if group), "").strip()
        if value:
            imports.append(re.sub(r"\s+", " ", value))
    return {
        "docstring": "",
        "functions": functions,
        "classes": classes,
        "imports": list(dict.fromkeys(imports)),
    }


def explain(path: str | Path) -> dict:
    path = Path(path)
    source = path.read_text(encoding="utf-8-sig", errors="replace")
    language = detect_language(path)
    lines = source.splitlines()
    details = analyze_python(source) if language == "Python" else analyze_generic(source)
    return {
        "path": str(path),
        "name": path.name,
        "language": language,
        "lines": len(lines),
        "nonblank_lines": sum(1 for line in lines if line.strip()),
        "comment_lines": sum(1 for line in lines if line.strip().startswith(("#", "//", "--"))),
        "docstring": details["docstring"],
        "imports": details["imports"],
        "functions": details["functions"],
        "classes": details["classes"],
    }


def render_markdown(report: dict) -> str:
    lines = [f"# Code explanation: {report['name']}", ""]
    lines.append(f"- Language: {report['language']}")
    lines.append(
        f"- Lines: {report['lines']} ({report['nonblank_lines']} non-blank, "
        f"{report['comment_lines']} comment)"
    )
    if report["docstring"]:
        lines.append(f"- Module docstring: {report['docstring']}")
    lines.append("")

    lines.append(f"## Imports ({len(report['imports'])})")
    if report["imports"]:
        lines.extend(f"- {name}" for name in report["imports"])
    else:
        lines.append("- none found")
    lines.append("")

    lines.append(f"## Functions ({len(report['functions'])})")
    if report["functions"]:
        for item in report["functions"]:
            args = ", ".join(item["args"])
            detail = f" - {item['doc']}" if item["doc"] else ""
            lines.append(f"- {item['name']}({args}) at line {item['line']}{detail}")
    else:
        lines.append("- none found")
    lines.append("")

    lines.append(f"## Classes ({len(report['classes'])})")
    if report["classes"]:
        for item in report["classes"]:
            bases = f" (bases: {', '.join(item['bases'])})" if item["bases"] else ""
            lines.append(f"- {item['name']} at line {item['line']}{bases} - {len(item['methods'])} method(s)")
            for method in item["methods"]:
                args = ", ".join(method["args"])
                lines.append(f"  - {method['name']}({args}) at line {method['line']}")
    else:
        lines.append("- none found")
    return "\n".join(lines)


def llm_explanation(report: dict, source: str) -> str | None:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Explain code clearly for a new developer. Use short paragraphs and a bullet list."},
            {"role": "user", "content": f"Explain this {report['language']} file:\n\n" + source[:12000]},
        ],
        "temperature": 0.3,
    }
    request = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            data = json.load(response)
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Explain a source file.")
    parser.add_argument("file", help="Source file to explain")
    parser.add_argument("--json", action="store_true", help="Print JSON")
    parser.add_argument("--llm", action="store_true", help="Add an LLM explanation if a key is set")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.file)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2
    try:
        report = explain(path)
    except (SyntaxError, UnicodeDecodeError) as exc:
        print(f"Could not parse file: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report))
        if args.llm:
            source = path.read_text(encoding="utf-8-sig", errors="replace")
            extra = llm_explanation(report, source)
            if extra:
                print("\n## AI explanation\n")
                print(extra)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())