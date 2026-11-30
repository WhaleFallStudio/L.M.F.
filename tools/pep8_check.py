# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""A focused PEP 8 checker used by the project CI.

This is not a replacement for pycodestyle, but it covers the rules
that matter for this repository: line length, whitespace, blank lines,
import order, naming, bare excepts and simple style mistakes.  It also
reports unused imports (a pyflakes style check) because the rewrite
must stay clean.
"""

import argparse
import ast
import re
import sys
import tokenize
from pathlib import Path

EXCLUDED_DIRS = {
    "setup",
    "legacy",
    "runtime",
    "__pycache__",
    ".git",
    ".godot",
    ".pytest_cache",
}
MAX_LINE = 79
COMPARISON_RE = re.compile(r"==\s*(None|True|False)\b")
BARE_EXCEPT_RE = re.compile(r"^\s*except\s*:")
NOQA_RE = re.compile(r"#\s*noqa\b", re.IGNORECASE)


def iter_python_files(root):
    """Yield every Python file that belongs to the project."""
    for path in sorted(root.rglob("*.py")):
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if "tests" in path.parts and "stub" in path.parts:
            continue
        yield path


def blank_lines_before(lines, index):
    """Return how many blank lines precede a zero based ``index``."""
    count = 0
    position = index - 1
    while position >= 0 and not lines[position].strip():
        count += 1
        position -= 1
    return count


def node_start(node):
    """Return the line where a decorated definition really starts."""
    lines = [node.lineno]
    for decorator in getattr(node, "decorator_list", []):
        lines.append(decorator.lineno)
    return min(lines)


def check_blank_lines(path, lines, tree, errors):
    """Check E301/E302/E303 for classes and functions."""
    body = getattr(tree, "body", [])
    previous = None
    for node in body:
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
        ):
            index = node_start(node) - 1
            count = blank_lines_before(lines, index)
            if previous is not None and count < 2:
                errors.append(
                    "{}:{}: E302 expected 2 blank lines, got {}".format(
                        path, node_start(node), count
                    )
                )
            elif previous is None and count > 2:
                errors.append(
                    "{}:{}: E303 too many blank lines ({})".format(
                        path, node_start(node), count
                    )
                )
            if isinstance(node, ast.ClassDef):
                check_class_blank_lines(path, lines, node, errors)
            previous = node


def check_class_blank_lines(path, lines, node, errors):
    """Check E301 between methods of one class."""
    previous = None
    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if previous is not None:
                count = blank_lines_before(lines, node_start(item) - 1)
                if count < 1:
                    errors.append(
                        "{}:{}: E301 expected 1 blank line before "
                        "method".format(path, node_start(item))
                    )
                elif count > 1:
                    errors.append(
                        "{}:{}: E303 too many blank lines ({})".format(
                            path, node_start(item), count
                        )
                    )
            previous = item


def check_imports(path, lines, tree, errors):
    """Check E402 and unused imports."""
    used = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            current = node
            while isinstance(current, ast.Attribute):
                current = current.value
            if isinstance(current, ast.Name):
                used.add(current.id)
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name.split(".")[0]
                imports.append((name, node.lineno))
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    continue
                name = alias.asname or alias.name
                imports.append((name, node.lineno))
    for name, lineno in imports:
        if name == "__all__":
            continue
        if name not in used and not name.startswith("_"):
            errors.append(
                "{}:{}: F401 unused import {!r}".format(path, lineno, name)
            )

    seen_code = False
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if seen_code:
                lineno = node.lineno
                if lineno - 1 < len(lines) and NOQA_RE.search(
                    lines[lineno - 1]
                ):
                    continue
                errors.append(
                    "{}:{}: E402 module import not at top".format(
                        path, lineno
                    )
                )
        elif isinstance(node, ast.Expr) and isinstance(
            node.value, ast.Constant
        ) and isinstance(node.value.value, str):
            continue
        else:
            seen_code = True


def check_names(path, tree, errors):
    """Check class and function naming conventions."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if not re.match(r"^[A-Z][A-Za-z0-9]*$", node.name):
                errors.append(
                    "{}:{}: N801 class name {!r} is not CapWords".format(
                        path, node.lineno, node.name
                    )
                )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("__") and node.name.endswith("__"):
                continue
            if node.name in (
                "setUp",
                "tearDown",
                "setUpClass",
                "tearDownClass",
                "setUpModule",
                "tearDownModule",
            ):
                continue
            if not re.match(r"^[a-z_][a-z0-9_]*$", node.name):
                errors.append(
                    "{}:{}: N802 function name {!r} is not "
                    "snake_case".format(path, node.lineno, node.name)
                )
        elif isinstance(node, ast.Assign) and isinstance(
            node.value, ast.Lambda
        ):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    errors.append(
                        "{}:{}: E731 do not assign a lambda".format(
                            path, node.lineno
                        )
                    )


def check_tokens(path, text, errors):
    """Check whitespace and token level style."""
    try:
        reader = iter(text.splitlines(True)).__next__
        tokens = list(tokenize.generate_tokens(reader))
    except (tokenize.TokenError, IndentationError) as exc:
        errors.append("{}: tokenize failed: {}".format(path, exc))
        return
    for token in tokens:
        if token.type == tokenize.INDENT and "\t" in token.string:
            errors.append(
                "{}:{}: W191 indentation contains tabs".format(
                    path, token.start[0]
                )
            )
        if token.type == tokenize.OP and token.string == ",":
            line = token.line
            end = token.end[1]
            following = line[end:end + 1]
            if (
                following
                and not following.isspace()
                and following not in ")]}:"
            ):
                errors.append(
                    "{}:{}: E231 missing whitespace after ','".format(
                        path, token.start[0]
                    )
                )
    for index, line in enumerate(text.splitlines(), start=1):
        if "\t" in line and not line.lstrip().startswith("#"):
            errors.append(
                "{}:{}: W191 indentation contains tabs".format(path, index)
            )
        if len(line) > MAX_LINE:
            errors.append(
                "{}:{}: E501 line too long ({} > {})".format(
                    path, index, len(line), MAX_LINE
                )
            )
        if line.rstrip() != line:
            code = "W293" if not line.strip() else "W291"
            errors.append(
                "{}:{}: {} trailing whitespace".format(path, index, code)
            )
        if COMPARISON_RE.search(line):
            errors.append(
                "{}:{}: E711 comparison to None/True/False".format(
                    path, index
                )
            )
        if BARE_EXCEPT_RE.match(line):
            errors.append(
                "{}:{}: E722 bare except".format(path, index)
            )
    if not text.endswith(("\n", "\r\n")):
        errors.append("{}: W292 no newline at end of file".format(path))
    if text.endswith("\n\n") or text.endswith("\r\n\r\n"):
        errors.append("{}: W391 blank line at end of file".format(path))


def check_file(path):
    """Return a list of problems for one file."""
    errors = []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return ["{}: cannot read: {}".format(path, exc)]
    lines = text.splitlines()
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return ["{}:{}: syntax error: {}".format(path, exc.lineno, exc.msg)]
    check_tokens(path, text, errors)
    check_blank_lines(path, lines, tree, errors)
    check_imports(path, lines, tree, errors)
    check_names(path, tree, errors)
    if path.name[:1].isupper():
        errors.append("{}: N999 module name should be lowercase".format(path))
    return errors


def main(argv=None):
    """Run the checker over the project or the given paths."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["."])
    args = parser.parse_args(argv)
    root = Path(args.paths[0]).resolve() if args.paths else Path(".").resolve()
    files = []
    for value in args.paths or ["."]:
        candidate = Path(value).resolve()
        if candidate.is_file():
            files.append(candidate)
        else:
            files.extend(iter_python_files(candidate))
    problems = []
    for path in sorted(set(files)):
        problems.extend(check_file(path))
    for problem in problems:
        print(problem)
    print("checked {} files, {} problems".format(len(files), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
