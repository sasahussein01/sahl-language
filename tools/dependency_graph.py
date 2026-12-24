#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رسم تبعيات مشروع سهل (موجة 39) — من يستورد مين، وايه المكسور.

بيقرأ كل ملفات .sahl بره build/ وبيستخرج سطور «استورد»:
- استورد "screens/home.sahl"  -> تبعية ملف محلي (بيتحل جنب الملف
  المستورِد، ثم جذر المشروع، ثم src/، وبإضافة .sahl لو ناقصة).
- استورد رياضيات              -> مكتبة قياسية/خارجية (مش ملف مشروع).
وبيحسب: دورات الاستيراد، الاستيرادات المفقودة أو اللي بتخرج بره
جذر المشروع، الملفات اليتيمة (مش واصلة من ملف الدخول في sahl.json)،
وترتيب طوبولوجي (التبعيات قبل اللي بيستوردها) للملفات السليمة.
ما بيعدلش ولا بيبني أي حاجة.

الاستخدام:
    python3 tools/dependency_graph.py <project-dir> [--json] [--dot]
بيرجع 0 لو مفيش دورات/مفقود، 1 لو فيه، 2 لخطأ استخدام.
"""
import json
import os
import re
import sys

EXCLUDED_DIRS = {"build", ".git", "__pycache__", ".toolchain", "dist",
                 "node_modules", ".gradle"}
IMPORT_QUOTED_RE = re.compile(r'^\s*استورد\s+["\']([^"\']+)["\']')
IMPORT_BARE_RE = re.compile(r"^\s*استورد\s+([^\s\"'#;{}()]+)\s*$")


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _strip_comment(line):
    """يشيل تعليق # بره النصوص المقتبسة (تقريب آمن لسطر استيراد)."""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            return line[:i]
    return line


def parse_imports(text):
    """يرجع [(kind, target)] وkind يا file يا module، بترتيب الظهور."""
    found = []
    for raw in text.splitlines():
        line = _strip_comment(raw)
        match = IMPORT_QUOTED_RE.match(line)
        if match:
            found.append(("file", match.group(1).strip()))
            continue
        match = IMPORT_BARE_RE.match(line)
        if match:
            found.append(("module", match.group(1).strip()))
    return found


def _sahl_files(root):
    out = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(files):
            if fn.endswith(".sahl"):
                out.append(os.path.relpath(os.path.join(dirpath, fn), root))
    return sorted(out)


def _resolve(root, importer_rel, target):
    """يحل استيراد ملف؛ يرجع (rel أو None, سبب الفشل أو '')."""
    if not target:
        return None, "مسار استيراد فارغ"
    candidates = []
    bases = [os.path.dirname(os.path.join(root, importer_rel)), root,
             os.path.join(root, "src")]
    for base in bases:
        cand = os.path.normpath(os.path.join(base, target))
        candidates.append(cand)
        if not cand.endswith(".sahl"):
            candidates.append(cand + ".sahl")
    for cand in candidates:
        if os.path.commonpath([root, cand]) != root:
            continue
        if os.path.isfile(cand):
            return os.path.relpath(cand, root), ""
    if any(os.path.commonpath([root, c]) != root for c in candidates[:1]):
        return None, "الاستيراد بيخرج بره جذر المشروع"
    return None, "الملف المستورَد مش موجود"


def _entry(root):
    try:
        manifest = json.loads(_read(os.path.join(root, "sahl.json")))
        if isinstance(manifest, dict) and manifest.get("entry"):
            return str(manifest["entry"])
    except ValueError:
        pass
    for guess in ("src/main.sahl", "main.sahl"):
        if os.path.isfile(os.path.join(root, guess)):
            return guess
    return None


def _find_cycles(graph):
    """دورات بسيطة بـDFS؛ كل دورة قائمة ملفات آخرها بيرجع لأولها."""
    cycles, state, stack = [], {}, []

    def visit(node):
        state[node] = 1
        stack.append(node)
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                cycle = stack[stack.index(nxt):] + [nxt]
                if cycle not in cycles:
                    cycles.append(cycle)
            elif state.get(nxt, 0) == 0:
                visit(nxt)
        stack.pop()
        state[node] = 2

    for node in sorted(graph):
        if state.get(node, 0) == 0:
            visit(node)
    return cycles


def _topo_order(graph, cyclic_nodes):
    """التبعيات قبل المستورِد؛ ملفات الدورات مستبعدة ومذكورة لوحدها."""
    order, seen = [], set()

    def visit(node):
        if node in seen or node in cyclic_nodes:
            return
        seen.add(node)
        for dep in graph.get(node, []):
            visit(dep)
        order.append(node)

    for node in sorted(graph):
        visit(node)
    return order


def build_graph(path):
    root = os.path.abspath(path)
    result = {"path": root, "ok": False, "entry": None, "files": [],
              "edges": {}, "modules": {}, "missing": [], "cycles": [],
              "orphans": [], "topo_order": [], "fan_in": {}, "fan_out": {},
              "errors": []}
    if not os.path.isdir(root):
        result["errors"].append(f"«{path}» مش مجلد مشروع موجود")
        return result
    files = _sahl_files(root)
    result["files"] = files
    graph = {rel: [] for rel in files}
    for rel in files:
        for kind, target in parse_imports(_read(os.path.join(root, rel))):
            if kind == "module":
                result["modules"].setdefault(rel, [])
                if target not in result["modules"][rel]:
                    result["modules"][rel].append(target)
                continue
            resolved, why = _resolve(root, rel, target)
            if resolved is None:
                result["missing"].append(
                    {"from": rel, "target": target, "reason": why})
            elif resolved not in graph[rel]:
                graph[rel].append(resolved)
    result["edges"] = {k: sorted(v) for k, v in graph.items() if v}
    result["fan_out"] = {k: len(v) for k, v in graph.items()}
    fan_in = {rel: 0 for rel in files}
    for deps in graph.values():
        for dep in deps:
            fan_in[dep] = fan_in.get(dep, 0) + 1
    result["fan_in"] = fan_in
    result["cycles"] = _find_cycles(graph)
    entry = _entry(root)
    result["entry"] = entry
    if entry and entry in graph:
        reachable, todo = set(), [entry]
        while todo:
            node = todo.pop()
            if node in reachable:
                continue
            reachable.add(node)
            todo.extend(graph.get(node, []))
        # ملفات الاختبارات مش يتيمة: هي مداخل لوحدها بطبيعتها
        result["orphans"] = [rel for rel in files
                             if rel not in reachable
                             and not rel.startswith("tests" + os.sep)]
    cyclic = {node for cycle in result["cycles"] for node in cycle}
    result["topo_order"] = _topo_order(graph, cyclic)
    result["ok"] = not result["cycles"] and not result["missing"]
    return result


def to_dot(result):
    lines = ["digraph sahl_deps {", '  rankdir="LR";']
    for src, deps in sorted(result["edges"].items()):
        for dep in deps:
            lines.append(f'  "{src}" -> "{dep}";')
    for src, mods in sorted(result["modules"].items()):
        for mod in mods:
            lines.append(f'  "{src}" -> "stdlib:{mod}" [style=dashed];')
    lines.append("}")
    return "\n".join(lines)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    result = build_graph(args[0])
    if "--dot" in argv:
        print(to_dot(result))
    elif "--json" in argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"تبعيات مشروع: {result['path']}")
        print(f"ملفات سهل: {len(result['files'])}، مدخل: "
              f"{result['entry'] or 'مش معروف'}")
        for src, deps in sorted(result["edges"].items()):
            print(f"  {src} -> {', '.join(deps)}")
        for miss in result["missing"]:
            print(f"  مفقود: {miss['from']} بيستورد «{miss['target']}» "
                  f"({miss['reason']})")
        for cycle in result["cycles"]:
            print("  دورة: " + " -> ".join(cycle))
        if result["orphans"]:
            print("  يتيمة (مش واصلة من المدخل): "
                  + ", ".join(result["orphans"]))
        for error in result["errors"]:
            print("  خطأ:", error)
        print("النتيجة:", "سليم" if result["ok"] else "فيه مشاكل تبعيات")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
