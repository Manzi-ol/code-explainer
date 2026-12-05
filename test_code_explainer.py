import json
import tempfile
import unittest
from pathlib import Path

from code_explainer import detect_language, explain, main, render_markdown

SAMPLE = '''"""Small demo module."""

import os
from pathlib import Path


def greet(name):
    """Say hello."""
    return "Hello, " + name


class Greeter(object):
    """Greets people."""

    def hello(self, name):
        return greet(name)


VALUE = 3
'''

JS_SAMPLE = """
import fs from "fs";

function add(a, b) {
  return a + b;
}

class Calculator {
  multiply(a, b) { return a * b; }
}
"""


def write_sample(directory, name, text):
    path = Path(directory) / name
    path.write_text(text, encoding="utf-8")
    return path


class LanguageTests(unittest.TestCase):
    def test_detect_language(self):
        self.assertEqual(detect_language("app.py"), "Python")
        self.assertEqual(detect_language("index.js"), "JavaScript")
        self.assertEqual(detect_language("main.go"), "Go")
        self.assertEqual(detect_language("file.xyz"), "Unknown")


class PythonAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = write_sample(self.temp.name, "sample.py", SAMPLE)
        self.report = explain(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_basic_counts(self):
        self.assertEqual(self.report["language"], "Python")
        self.assertGreater(self.report["lines"], 10)
        self.assertGreater(self.report["nonblank_lines"], 5)

    def test_docstring(self):
        self.assertEqual(self.report["docstring"], "Small demo module.")

    def test_imports(self):
        self.assertIn("os", self.report["imports"])
        self.assertIn("pathlib.Path", self.report["imports"])

    def test_functions(self):
        names = [item["name"] for item in self.report["functions"]]
        self.assertIn("greet", names)
        greet = next(item for item in self.report["functions"] if item["name"] == "greet")
        self.assertEqual(greet["args"], ["name"])
        self.assertEqual(greet["doc"], "Say hello.")

    def test_classes_and_methods(self):
        self.assertEqual(self.report["classes"][0]["name"], "Greeter")
        self.assertEqual(self.report["classes"][0]["bases"], ["object"])
        self.assertEqual(self.report["classes"][0]["methods"][0]["name"], "hello")

    def test_markdown(self):
        markdown = render_markdown(self.report)
        self.assertIn("# Code explanation: sample.py", markdown)
        self.assertIn("## Imports (2)", markdown)
        self.assertIn("greet(name) at line", markdown)
        self.assertIn("Greeter at line", markdown)


class GenericAnalysisTests(unittest.TestCase):
    def test_javascript(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_sample(tmp, "app.js", JS_SAMPLE)
            report = explain(path)
        self.assertEqual(report["language"], "JavaScript")
        self.assertIn("add", [item["name"] for item in report["functions"]])
        self.assertIn("Calculator", [item["name"] for item in report["classes"]])
        self.assertTrue(report["imports"])


class CliTests(unittest.TestCase):
    def test_json_output(self):
        import contextlib
        import io

        with tempfile.TemporaryDirectory() as tmp:
            path = write_sample(tmp, "sample.py", SAMPLE)
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = main([str(path), "--json"])
        self.assertEqual(code, 0)
        data = json.loads(buffer.getvalue())
        self.assertEqual(data["language"], "Python")

    def test_missing_file(self):
        self.assertEqual(main(["not-a-real-file.py"]), 2)


if __name__ == "__main__":
    unittest.main()