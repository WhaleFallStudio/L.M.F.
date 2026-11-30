# Mulan Permissive Software License, Version 2 (Mulan PSL v2)
# Copyright (c) 2026 BerryFox
# L.M.F. is licensed under Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
# http://license.coscl.org.cn/MulanPSL2
"""Static checks for the Godot project.

Godot is not required: the script validates project settings, scene
resource references, script resource strings, indentation and the
global class names. It cannot replace running the editor, but it
catches broken paths and the most common .tscn/.gd mistakes.
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GODOT = ROOT / "godot"
RES_RE = re.compile(r'"(res://[^"]+)"')
EXT_RES_RE = re.compile(
    r'\[ext_resource[^\]]*path="([^"]+)"[^\]]*\]'
)
NODE_RE = re.compile(r'\[node name="([^"]+)" type="([^"]+)"')
SCRIPT_RE = re.compile(r'^script\s*=\s*ExtResource\("([^"]+)"\)')
SCRIPT_EXT_RE = re.compile(
    r'\[ext_resource type="Script"[^\]]*id="([^"]+)"'
)
CLASS_RE = re.compile(r"^class_name\s+([A-Za-z_][A-Za-z0-9_]*)")
ASSET_SUFFIXES = {
    ".tscn",
    ".gd",
    ".tres",
    ".png",
    ".jpeg",
    ".jpg",
    ".ogg",
    ".wav",
    ".txt",
    ".bbcode",
}


def res_path(value):
    """Convert a res:// path to a filesystem path."""
    relative = value[len("res://"):]
    return GODOT / relative


def check_project(problems):
    """Check project.godot settings."""
    path = GODOT / "project.godot"
    if not path.exists():
        problems.append("missing godot/project.godot")
        return
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("run/main_scene="):
            value = stripped.split("=", 1)[1].strip().strip('"')
            if not res_path(value).exists():
                problems.append("main scene missing: " + value)
        elif stripped.startswith("config/icon="):
            value = stripped.split("=", 1)[1].strip().strip('"')
            if not res_path(value).exists():
                problems.append("icon missing: " + value)
        elif stripped.startswith("theme/custom_font="):
            value = stripped.split("=", 1)[1].strip().strip('"')
            if not res_path(value).exists():
                problems.append("font missing: " + value)
        autoload = re.search(r'"[^"]*?\*(res://[^"]+)"', stripped)
        if autoload is not None:
            value = autoload.group(1)
            if not res_path(value).exists():
                problems.append("autoload script missing: " + value)


def check_scene(path, problems):
    """Check one text scene."""
    text = path.read_text(encoding="utf-8")
    resources = {}
    script_ids = set()
    for match in EXT_RES_RE.finditer(text):
        value = match.group(1)
        if not res_path(value).exists():
            problems.append(
                "{}: missing ext_resource {}".format(path.name, value)
            )
        resources[value] = True
    for match in SCRIPT_EXT_RE.finditer(text):
        script_ids.add(match.group(1))
    for line in text.splitlines():
        match = SCRIPT_RE.match(line.strip())
        if match:
            ext_id = match.group(1)
            if ext_id not in script_ids:
                problems.append(
                    "{}: script ext id {} not found".format(
                        path.name, ext_id
                    )
                )
    nodes = []
    for line in text.splitlines():
        match = NODE_RE.search(line)
        if match:
            nodes.append(match.group(1))
    if len(nodes) != len(set(nodes)):
        problems.append(
            "{}: duplicate node names".format(path.name)
        )
    if "[node name=" not in text:
        problems.append("{}: no node".format(path.name))


def check_script(path, problems, classes):
    """Check one GDScript file."""
    text = path.read_text(encoding="utf-8")
    for index, line in enumerate(text.splitlines(), start=1):
        if "\t" in line:
            problems.append(
                "{}:{}: tab indentation".format(path.name, index)
            )
        if line.rstrip() != line:
            problems.append(
                "{}:{}: trailing whitespace".format(path.name, index)
            )
    for match in CLASS_RE.finditer(text):
        name = match.group(1)
        if name in classes and classes[name] != path.name:
            problems.append(
                "{}: duplicate class_name {} (also in {})".format(
                    path.name, name, classes[name]
                )
            )
        classes[name] = path.name
    for match in RES_RE.finditer(text):
        value = match.group(1)
        suffix = Path(value).suffix.lower()
        if suffix not in ASSET_SUFFIXES:
            continue
        if not res_path(value).exists():
            problems.append(
                "{}: missing resource {}".format(path.name, value)
            )
    depth = 0
    in_string = ""
    escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == in_string:
                in_string = ""
            continue
        if char in "\"'":
            in_string = char
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            if depth < 0:
                problems.append(
                    "{}: unbalanced closing bracket".format(path.name)
                )
                break
    if depth != 0:
        problems.append(
            "{}: unbalanced brackets ({})".format(path.name, depth)
        )


def main(argv=None):
    """Run every check and print a summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    problems = []
    check_project(problems)
    scenes = sorted(GODOT.glob("**/*.tscn"))
    scripts = sorted(GODOT.glob("**/*.gd"))
    for scene in scenes:
        check_scene(scene, problems)
    classes = {}
    for script in scripts:
        check_script(script, problems, classes)
    for problem in problems:
        print(problem)
    print(
        "checked {} scenes, {} scripts, {} problems".format(
            len(scenes), len(scripts), len(problems)
        )
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
