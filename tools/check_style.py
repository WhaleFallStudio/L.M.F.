"""L.M.F Godot 工程的 GDScript 风格检查工具。

检查项与 PEP 8 保持一致：
1. 不使用制表符，缩进为 4 个空格的整数倍；
2. 单行不超过 79 个字符；
3. 行尾不得有空白；
4. 文件以换行符结尾；
5. 圆括号、方括号、花括号成对出现。

用法：
    python check_style.py [工程根目录]
"""

import os
import sys

MAX_LINE_LENGTH = 79
SKIP_DIRS = {".godot", "export", "__pycache__"}


def iter_script_files(root):
    """遍历工程中的所有 .gd 脚本。"""
    for current, dirs, files in os.walk(root):
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
        for name in sorted(files):
            if name.endswith(".gd"):
                yield os.path.join(current, name)


def strip_literals(line):
    """去掉一行中的字符串与注释，便于统计括号。"""
    result = []
    quote = ""
    index = 0
    while index < len(line):
        char = line[index]
        if quote:
            if char == "\\":
                index += 2
                continue
            if char == quote:
                quote = ""
            index += 1
            continue
        if char == "#":
            break
        if char in ("'", '"'):
            quote = char
            index += 1
            continue
        result.append(char)
        index += 1
    return "".join(result), quote


def check_file(path):
    """检查单个脚本，返回问题描述列表。"""
    problems = []
    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()
    if not content.endswith("\n"):
        problems.append("文件末尾缺少换行符")
    lines = content.split("\n")
    balance = 0
    depth = 0
    for number, line in enumerate(lines, start=1):
        if "\t" in line:
            problems.append(
                "第 %d 行使用了制表符" % number
            )
        if line != line.rstrip():
            problems.append(
                "第 %d 行行尾存在空白" % number
            )
        if len(line) > MAX_LINE_LENGTH:
            problems.append(
                "第 %d 行长度 %d 超过 %d"
                % (number, len(line), MAX_LINE_LENGTH)
            )
        code, unclosed = strip_literals(line)
        if unclosed:
            problems.append(
                "第 %d 行字符串未闭合" % number
            )
        indent = len(code) - len(code.lstrip(" "))
        if depth == 0 and code.strip() and indent % 4 != 0:
            problems.append(
                "第 %d 行缩进 %d 不是 4 的倍数" % (number, indent)
            )
        balance += code.count("(") - code.count(")")
        balance += code.count("[") - code.count("]")
        balance += code.count("{") - code.count("}")
        depth += code.count("(") - code.count(")")
        depth += code.count("[") - code.count("]")
        depth += code.count("{") - code.count("}")
    if balance != 0:
        problems.append("括号不平衡（差值 %d）" % balance)
    return problems


def main(argv):
    """检查命令行指定目录下的全部 GDScript 文件。"""
    root = argv[1] if len(argv) > 1 else "."
    checked = 0
    failed = 0
    for path in iter_script_files(root):
        checked += 1
        problems = check_file(path)
        if not problems:
            continue
        failed += 1
        print(os.path.relpath(path, root))
        for problem in problems:
            print("    " + problem)
    print("检查脚本 %d 个，存在问题 %d 个。" % (checked, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
