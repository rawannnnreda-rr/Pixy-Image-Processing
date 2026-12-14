"""
Static check: every `from app.x import y` in the project points at something that exists.

It reads the source files without running them, so it works even where FastAPI is not
installed, and it catches typos in the route files before the server is started.
"""

import ast
import unittest

from tests.factories import BACKEND_DIR

APP_DIR = BACKEND_DIR / "app"


def module_file(dotted):
    base = BACKEND_DIR.joinpath(*dotted.split("."))
    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
        if candidate.exists():
            return candidate
    return None


def defined_names(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names.update(t.id for t in targets if isinstance(t, ast.Name))
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name).split(".")[0] for a in node.names)
    return names


class InternalImportTests(unittest.TestCase):
    def test_every_internal_import_resolves(self):
        problems = []
        for path in sorted(list(APP_DIR.rglob("*.py")) + [BACKEND_DIR / "main.py"]):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not (isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == "app"):
                    continue
                target = module_file(node.module)
                if target is None:
                    problems.append(f"{path.name}: module {node.module} not found")
                    continue
                known = defined_names(target)
                for alias in node.names:
                    if alias.name not in known and module_file(f"{node.module}.{alias.name}") is None:
                        problems.append(f"{path.name}: {alias.name!r} is not defined in {node.module}")
        self.assertEqual(problems, [])

    def test_no_future_annotations_import(self):
        # Python 3.14 evaluates type hints lazily; FastAPI reads them at startup. Keep them plain.
        offenders = [
            p.name
            for p in APP_DIR.rglob("*.py")
            if "from __future__ import annotations" in p.read_text(encoding="utf-8")
        ]
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
