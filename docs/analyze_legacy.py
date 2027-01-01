import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "coldstore_legacy.py"
OUTPUT = ROOT / "docs" / "static_analysis_summary.txt"


def find_module_globals(tree):
    """ตัวแปรที่ถูกกำหนดค่าที่ระดับโมดูล (นอกฟังก์ชัน)"""
    names = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.append(target.id)
    return names


def count_decisions(func):
    """นับจุดตัดสินใจ โดยแยก elif ออกจาก if"""
    counts = {"if": 0, "elif": 0, "for": 0, "while": 0, "except": 0}
    elif_nodes = set()
    for node in ast.walk(func):
        if isinstance(node, ast.If):
            # ast เก็บ elif เป็น If ที่ซ้อนใน orelse และเริ่มคอลัมน์เดียวกับ if ตัวแม่
            if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
                child = node.orelse[0]
                if child.col_offset == node.col_offset:
                    elif_nodes.add(child)
            counts["elif" if node in elif_nodes else "if"] += 1
        elif isinstance(node, ast.For):
            counts["for"] += 1
        elif isinstance(node, ast.While):
            counts["while"] += 1
        elif isinstance(node, ast.ExceptHandler):
            counts["except"] += 1
    return counts


def analyze(func, module_globals):
    declared, used = set(), set()
    for node in ast.walk(func):
        if isinstance(node, ast.Global):
            declared.update(node.names)
        elif isinstance(node, ast.Name) and node.id in module_globals:
            used.add(node.id)
    return declared, used


def main():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    module_globals = find_module_globals(tree)
    lines = [f"Static Analysis: {SOURCE.name}",
             f"Module globals: {', '.join(module_globals)}", ""]
    for func in tree.body:
        if not isinstance(func, ast.FunctionDef):
            continue
        loc = func.end_lineno - func.lineno + 1
        declared, used = analyze(func, module_globals)
        counts = count_decisions(func)
        detail = ", ".join(f"{k}={v}" for k, v in counts.items())
        lines += [f"{func.name}()",
                  f"  Lines           : {func.lineno}-{func.end_lineno} (LOC {loc})",
                  f"  global declared : {', '.join(sorted(declared)) or '-'}",
                  f"  globals used    : {', '.join(sorted(used)) or '-'}",
                  f"  Decision points : {sum(counts.values())} ({detail})", ""]
    report = "\n".join(lines)
    print(report)
    OUTPUT.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()