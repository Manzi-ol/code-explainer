# Code Explainer

> Project #49 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

Point it at a source file and get a structural explanation: language, line
counts, imports, functions, classes and methods. Python is parsed with the
`ast` module for accuracy; other languages use conservative regexes. An
optional LLM mode adds a prose walkthrough when `OPENAI_API_KEY` is set.

## Features

- Language detection from the file extension
- Total, non-blank and comment line counts
- Python: module docstring, imports, top-level functions, classes and methods
- JavaScript, TypeScript, Go, Rust, Java, C, C++, C#, Ruby, PHP, Shell: regex summary
- Markdown report or `--json`
- No dependencies beyond the standard library
- Works fully offline

## Use it

```bash
python code_explainer.py app.py
python code_explainer.py src/index.js --json
python code_explainer.py app.py --llm
```

| Flag | Meaning |
|------|---------|
| `file` | Source file to explain |
| `--json` | Print structured JSON |
| `--llm` | Add an LLM explanation when a key is set |

Example output:

```text
# Code explanation: app.py

- Language: Python
- Lines: 24 (18 non-blank, 2 comments)
- Module docstring: Small demo module.

## Imports (2)
- os
- pathlib.Path

## Functions (1)
- greet(name) at line 6 - Say hello.

## Classes (1)
- Greeter at line 10 (bases: object) - 1 method(s)
  - hello(self) at line 11
```

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `OPENAI_API_KEY` | unset | Enables `--llm` |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Compatible endpoint |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model name |

## Test

```bash
python -m unittest -v
```

## Layout

| File | Purpose |
|------|---------|
| `code_explainer.py` | Analyzers, report and CLI |
| `test_code_explainer.py` | Tests |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 3: AI-Powered.

## Install

```bash
pip install manzi-code-explainer
code-explainer --help
```

Prebuilt wheels and sdists are attached to every GitHub Release. `publish.yml` ships the package to PyPI via Trusted Publishing (no API token).
