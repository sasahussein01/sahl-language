"""أدوات موجة 1.2 (Track C): صحة مشروع، مقاييس، كود ميت، تكرار،
أمان، إمكانية وصول، i18n، تقدير حجم بناء، قياسات أداء، وملخص محلل.

كل دالة عامة بتاخد مسار ملف .sahl أو مجلد مشروع (فيه sahl.json أو
من غيره) وبترجع dict جاهز لـ JSON، و``format_arabic(report)`` بيحوله
لنص عربي للـ CLI. مفيش أي دالة هنا بتكتب في المشروع أو بتنزل حاجة
من الشبكة: فحص وقراءة بس (القياسات بتترجم Java في مجلد مؤقت).

حدود معلنة بصراحة:
- التحليل ثابت (static) على AST كل ملف لوحده؛ النداءات الديناميكية
  (اسم دالة في نص، انعكاس) ممكن تخلي «ميت» يبان وهو مستخدم، عشان
  كده النتائج تحذيرات بثقة مذكورة مش أحكام حذف.
- التعقيد تقريبي (cyclomatic مبسط)، وتقدير حجم الـ APK نموذج معاير
  على أحجام dist/release الموثقة، مش بديل عن بناء حقيقي.
- قياس Java المولّدة على JVM سطح مكتب (HotSpot) وكيل لمسار الكود
  المترجم، مش رقم هاتف ART. Kotlin لو اتقاس فهو كود يدوي مكافئ
  (سهل بيولّد Java مش Kotlin) وبيتسمى كده صراحة.
"""
import hashlib
import io
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict

from .ast_utils import child_blocks, stmt_exprs, stmt_line, walk_exprs, walk_stmts
from .lexer import tokenize
from .parser import Parser

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SKIP_DIRS = {"build", ".git", "__pycache__", ".sahl", ".toolchain",
              "node_modules", "dist", ".gradle"}
_ASSET_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".mp3",
               ".wav", ".ogg", ".mp4", ".ttf", ".otf", ".json", ".lottie",
               ".txt", ".xml", ".bin", ".dat"}


# ---------------------------------------------------------------- أساس

def _rel(path, root):
    try:
        return os.path.relpath(path, root)
    except ValueError:
        return path


def _read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def _resolve(target):
    """-> dict(root, files[.sahl مطلقة], config_raw, config_path, is_project).

    ملف واحد: root = مجلده. مجلد: كل .sahl تحته (من غير build/.git/
    libs — libs تبعيات مش كود المشروع) وsahl.json لو موجود.
    """
    target = os.path.abspath(str(target))
    if os.path.isfile(target):
        root = os.path.dirname(target)
        files = [target]
        cfg_path = os.path.join(root, "sahl.json")
    elif os.path.isdir(target):
        root = target
        files = []
        for dirpath, dirs, names in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS
                             and not (d == "libs" and dirpath == root))
            for name in sorted(names):
                if name.endswith(".sahl"):
                    files.append(os.path.join(dirpath, name))
        cfg_path = os.path.join(root, "sahl.json")
    else:
        raise FileNotFoundError(f"المسار مش موجود: {target}")
    config, config_error = {}, None
    if os.path.isfile(cfg_path):
        try:
            config = json.loads(_read_text(cfg_path))
            if not isinstance(config, dict):
                config, config_error = {}, "sahl.json مش قاموس JSON"
        except (json.JSONDecodeError, OSError) as e:
            config_error = f"sahl.json مش سليم: {e}"
    else:
        cfg_path = None
    return {"root": root, "target": target, "files": sorted(files),
            "config": config, "config_path": cfg_path,
            "config_error": config_error,
            "is_project": bool(cfg_path) or os.path.isdir(target)}


def _parse_files(ctx):
    """[{path, rel, source, stmts|None, parse_error|None, bytes}]"""
    out = []
    for path in ctx["files"]:
        source = _read_text(path)
        stmts, error = None, None
        try:
            stmts = Parser(tokenize(source)).parse()
        except Exception as e:  # SahlError أو غيره: نسجل ونكمل باقي الملفات
            error = str(e)
        out.append({"path": path, "rel": _rel(path, ctx["root"]),
                    "source": source, "stmts": stmts,
                    "parse_error": error,
                    "bytes": len(source.encode("utf-8"))})
    return out


def _issue(code, severity, message, file=None, line=None, **extra):
    d = {"code": code, "severity": severity, "message": message,
         "file": file, "line": line}
    d.update(extra)
    return d


def _all_exprs(stmts):
    for stmt in walk_stmts(stmts or []):
        for expr in stmt_exprs(stmt):
            yield from walk_exprs(expr)


def _referenced_names(parsed):
    """أسماء مستخدمة فعلاً: متغيرات + أعضاء (س.طريقة) + نصوص مطابقة.

    -> (vars:set, members:set, strings:set)
    """
    vars_, members, strings = set(), set(), set()
    for pf in parsed:
        if not pf["stmts"]:
            continue
        for node in _all_exprs(pf["stmts"]):
            if node[0] == "var" and len(node) > 1:
                vars_.add(node[1])
            elif node[0] in ("index", "safe_index") and len(node) > 2 \
                    and isinstance(node[2], tuple) and node[2][0] == "str":
                members.add(node[2][1])
            elif node[0] == "str" and len(node) > 1:
                strings.add(node[1])
        # أسماء صفحات/تنقل نصية ممكن تشير لدوال مكونات بالاسم
        for stmt in walk_stmts(pf["stmts"]):
            for expr in stmt_exprs(stmt):
                if isinstance(expr, tuple) and expr and expr[0] == "str":
                    strings.add(expr[1])
    return vars_, members, strings


def _definitions(parsed):
    """كل التعريفات: [{name, kind(fun|method|class|nested_fun), file, line,
    params, body, class_name, top_level}]"""
    defs = []

    def visit(stmts, pf, class_name=None, top=False, inside_fun=False):
        for stmt in stmts or []:
            if not isinstance(stmt, tuple) or not stmt:
                continue
            kind = stmt[0]
            if kind == "fun":
                name = stmt[1]
                defs.append({
                    "name": name,
                    "kind": "method" if class_name else
                            ("nested_fun" if inside_fun else "fun"),
                    "file": pf["rel"], "line": stmt_line(stmt),
                    "params": list(stmt[2] or []), "body": stmt[3] or [],
                    "class_name": class_name, "top_level": bool(top)})
                visit(stmt[3], pf, class_name=None, inside_fun=True)
                continue
            if kind == "class":
                defs.append({"name": stmt[1], "kind": "class",
                             "file": pf["rel"], "line": stmt_line(stmt),
                             "params": [], "body": stmt[2] or [],
                             "class_name": None, "top_level": bool(top)})
                visit(stmt[2], pf, class_name=stmt[1])
                continue
            for block in child_blocks(stmt):
                visit(block, pf, class_name=class_name,
                      inside_fun=inside_fun)

    for pf in parsed:
        if pf["stmts"]:
            visit(pf["stmts"], pf, top=True)
    return defs


def _body_refs(body):
    """أسماء مناداة/مستخدمة جوه جسم (من غير تعريفات متداخلة أعمق)."""
    names = set()
    for node in _all_exprs(body):
        if node[0] == "var" and len(node) > 1:
            names.add(node[1])
        elif node[0] in ("index", "safe_index") and len(node) > 2 \
                and isinstance(node[2], tuple) and node[2][0] == "str":
            names.add(node[2][1])
    # نداءات جمل واجهة جوه الجسم (مكونات) بتظهر كتعبيرات أصلاً
    return names


# ---------------------------------------------------------------- مقاييس

_BRANCH_KINDS = {"if", "while", "for_range", "for_in", "match"}


def _complexity(body):
    """تعقيد دوري تقريبي: 1 + فروع + و/أو + شرطي، من غير المتداخل."""
    score = 1

    def visit(stmts):
        nonlocal score
        for stmt in stmts or []:
            if not isinstance(stmt, tuple) or not stmt:
                continue
            if stmt[0] in ("fun", "class"):
                continue  # المتداخل ليه مقياسه لوحده
            if stmt[0] in _BRANCH_KINDS:
                score += 1
                if stmt[0] == "match" and len(stmt) > 2:
                    score += max(0, len(stmt[2]) - 1)
            if stmt[0] == "try":
                score += 1
            for expr in stmt_exprs(stmt):
                for node in walk_exprs(expr):
                    if node[0] == "bin" and len(node) > 1 \
                            and node[1] in ("and", "or", "و", "أو", "او"):
                        score += 1
                    elif node[0] in ("ternary", "elvis", "match_expr"):
                        score += 1
            for block in child_blocks(stmt):
                visit(block)

    visit(body)
    return score


def _fn_span_lines(body, def_line):
    lines = [stmt_line(s) for s in walk_stmts(body or [])]
    lines = [ln for ln in lines if ln]
    if not lines or not def_line:
        return 1
    return max(1, max(lines) - def_line + 1)


def code_metrics(target):
    """مقاييس كود: أسطر/دوال/أصناف/تعقيد تقريبي لكل ملف والمجموع."""
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    defs = _definitions(parsed)
    per_file, issues = [], []
    for pf in parsed:
        lines = pf["source"].splitlines()
        blank = sum(1 for ln in lines if not ln.strip())
        comment = sum(1 for ln in lines if ln.strip().startswith("#"))
        fdefs = [d for d in defs if d["file"] == pf["rel"]]
        fns = [d for d in fdefs if d["kind"] != "class"]
        complexities = [_complexity(d["body"]) for d in fns]
        long_lines = [i + 1 for i, ln in enumerate(lines) if len(ln) > 120]
        entry = {
            "file": pf["rel"], "bytes": pf["bytes"],
            "lines": len(lines), "blank_lines": blank,
            "comment_lines": comment,
            "code_lines": len(lines) - blank - comment,
            "functions": len(fns),
            "methods": sum(1 for d in fns if d["kind"] == "method"),
            "classes": sum(1 for d in fdefs if d["kind"] == "class"),
            "max_complexity": max(complexities) if complexities else 0,
            "avg_complexity": round(statistics.mean(complexities), 2)
                              if complexities else 0,
            "long_lines": long_lines[:20],
            "parse_error": pf["parse_error"],
        }
        per_file.append(entry)
        if pf["parse_error"]:
            issues.append(_issue("W12-PARSE", "error",
                                 f"الملف مش بيتحلل: {pf['parse_error']}",
                                 pf["rel"]))
        if len(lines) > 800:
            issues.append(_issue("W12-BIGFILE", "warning",
                                 f"ملف كبير ({len(lines)} سطر) — فكر تقسمه",
                                 pf["rel"]))
        if long_lines:
            issues.append(_issue("W12-LONGLINE", "info",
                                 f"{len(long_lines)} سطر أطول من 120 حرف",
                                 pf["rel"], long_lines[0]))
    fn_rows = []
    for d in defs:
        if d["kind"] == "class":
            continue
        cx = _complexity(d["body"])
        span = _fn_span_lines(d["body"], d["line"])
        fn_rows.append({"name": d["name"], "kind": d["kind"],
                        "class_name": d["class_name"], "file": d["file"],
                        "line": d["line"], "params": len(d["params"]),
                        "complexity": cx, "span_lines": span})
        if cx > 15:
            issues.append(_issue(
                "W12-COMPLEX", "warning",
                f"الدالة «{d['name']}» تعقيدها التقريبي {cx} (>15) — "
                "قسمها دوال أصغر", d["file"], d["line"]))
        if span > 80:
            issues.append(_issue(
                "W12-LONGFN", "warning",
                f"الدالة «{d['name']}» طولها ~{span} سطر (>80)",
                d["file"], d["line"]))
    totals = {
        "files": len(per_file),
        "lines": sum(f["lines"] for f in per_file),
        "code_lines": sum(f["code_lines"] for f in per_file),
        "comment_lines": sum(f["comment_lines"] for f in per_file),
        "blank_lines": sum(f["blank_lines"] for f in per_file),
        "bytes": sum(f["bytes"] for f in per_file),
        "functions": sum(f["functions"] for f in per_file),
        "classes": sum(f["classes"] for f in per_file),
        "max_complexity": max((f["max_complexity"] for f in per_file),
                              default=0),
        "avg_complexity": round(statistics.mean(
            [r["complexity"] for r in fn_rows]), 2) if fn_rows else 0,
        "comment_ratio": round(
            sum(f["comment_lines"] for f in per_file) /
            max(1, sum(f["code_lines"] for f in per_file)), 3),
    }
    return {"kind": "wave12_metrics", "target": ctx["target"],
            "totals": totals, "files": per_file,
            "functions": sorted(fn_rows,
                                key=lambda r: -r["complexity"])[:50],
            "issues": issues,
            "note": "التعقيد تقريبي (فروع و/أو/شرطي) وطول الدالة من "
                    "أول سطر لآخر جملة فيها، مش قياس رسمي."}


# ---------------------------------------------------------------- كود ميت

_ENTRY_NAMES = {"انشئ", "__init__", "رئيسية", "main", "ابدأ", "start"}
_UI_KINDS = {"heading", "subtitle", "card", "row", "column", "button",
             "page", "bottomnav", "listview", "dialog", "sheet"}


def _is_component(body):
    return any(s[0] in _UI_KINDS for s in walk_stmts(body or []))


def dead_code(target):
    """دوال/أصناف/طرق مش مستخدمة (AST) + غير قابلة للوصول من الجذور.

    جذور الوصول: جمل المستوى الأعلى غير التعريفية، أجسام الواجهة،
    دوال الاختبار، ومكونات الواجهة المناداة. ملف مستورد من ملف تاني
    تعريفاته العليا واجهة عامة (exported) فمش بتتحسب ميتة، بتتذكر
    لوحدها. الاستدعاء الذاتي (تكرار) مش بيحسب استخدام.
    """
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    defs = _definitions(parsed)
    vars_, members, strings = _referenced_names(parsed)
    # ملفات مستوردة من ملفات تانية = واجهة عامة
    imported_files = set()
    for pf in parsed:
        if not pf["stmts"]:
            continue
        for stmt in walk_stmts(pf["stmts"]):
            if stmt[0] == "import" and isinstance(stmt[1], str) \
                    and ("/" in stmt[1] or stmt[1].endswith(".sahl")):
                cand = os.path.normpath(os.path.join(
                    os.path.dirname(pf["path"]), stmt[1]))
                if not cand.endswith(".sahl"):
                    cand += ".sahl"
                imported_files.add(_rel(cand, ctx["root"]))
                # استورد "libs/x" بيحمل main.sahl جواه عادة
                imported_files.add(_rel(os.path.join(cand[:-5], "main.sahl")
                                        if cand.endswith(".sahl") else cand,
                                        ctx["root"]))
    # رسم النداءات بالاسم + جذور
    graph = defaultdict(set)
    for d in defs:
        graph[d["name"]] |= (_body_refs(d["body"]) - {d["name"]})
    roots = set()
    for pf in parsed:
        if not pf["stmts"]:
            continue
        for stmt in pf["stmts"]:
            if stmt[0] in ("fun", "class"):
                continue
            roots |= _body_refs([stmt])
            for node in _all_exprs([stmt]):
                if node[0] == "var":
                    roots.add(node[1])
    for d in defs:
        if d["name"].startswith(("اختبار_", "test_")) \
                or d["name"] in _ENTRY_NAMES:
            roots.add(d["name"])
    reachable, stack = set(), list(roots)
    while stack:
        name = stack.pop()
        if name in reachable:
            continue
        reachable.add(name)
        stack.extend(graph.get(name, ()))
    has_roots = bool(roots & {d["name"] for d in defs})
    unused, unreachable, exported = [], [], []
    for d in defs:
        name = d["name"]
        if name in _ENTRY_NAMES or name.startswith(("اختبار_", "test_")):
            continue
        if d["kind"] == "method":
            used = name in members or name in vars_
        else:
            used = name in vars_ or name in members
        # مرجع ذاتي بس (تكرار) لا يكفي: لو كل المراجع من جسمها نفسه
        if used and name not in roots:
            others = [o for o in defs if o is not d
                      and name in graph.get(o["name"], set())]
            if not others and d["kind"] != "method":
                # ممكن يكون استخدام من مستوى أعلى اتحسب في roots أصلاً
                used = name in roots
        row = {"name": name, "kind": d["kind"],
               "class_name": d["class_name"], "file": d["file"],
               "line": d["line"],
               "possibly_dynamic": name in strings,
               "component": _is_component(d["body"])
                            if d["kind"] != "class" else False}
        if not used:
            if d["top_level"] and d["file"] in imported_files:
                exported.append(row)
            else:
                unused.append(row)
        elif has_roots and name not in reachable \
                and d["kind"] != "method":
            unreachable.append(row)
    issues = [_issue("W12-DEAD", "warning",
                     f"«{r['name']}» ({r['kind']}) مش مستخدمة في أي مكان"
                     + (" — بس اسمها ظاهر كنص، ممكن نداء ديناميكي"
                        if r["possibly_dynamic"] else ""),
                     r["file"], r["line"]) for r in unused]
    return {"kind": "wave12_dead_code", "target": ctx["target"],
            "definitions": len(defs), "unused": unused,
            "unreachable": unreachable,
            "exported_unused_internally": exported,
            "roots": sorted(roots & {d["name"] for d in defs}),
            "issues": issues,
            "note": "تحليل ثابت بالاسم: نداء ديناميكي/انعكاس/واجهة "
                    "خارجية ممكن يخلي عنصر يبان ميت وهو حي. راجع قبل الحذف."}


# ---------------------------------------------------------------- تكرار

def _norm_line(line):
    line = line.split("#", 1)[0].strip()
    return re.sub(r"\s+", " ", line)


def duplicate_blocks(target, min_lines=6):
    """كتل مكررة بسيطة: نوافذ أسطر مطبعة (من غير تعليقات/فراغات)."""
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    windows = defaultdict(list)  # hash -> [(file, start_line, norm_lines)]
    for pf in parsed:
        norm = [(i + 1, _norm_line(ln))
                for i, ln in enumerate(pf["source"].splitlines())]
        norm = [(ln, t) for ln, t in norm
                if t and t not in ("{", "}", "})", "};")]
        for i in range(len(norm) - min_lines + 1):
            chunk = tuple(t for _ln, t in norm[i:i + min_lines])
            if sum(len(t) for t in chunk) < 60:
                continue  # كتل تافهة (أقواس/تعيينات قصيرة)
            h = hashlib.md5("\n".join(chunk).encode("utf-8")).hexdigest()
            windows[h].append((pf["rel"], norm[i][0], chunk))
    groups = []
    used_spans = set()  # (file, line) متغطية بمجموعة أطول/سابقة
    cands = [(occ[0][2], occ) for occ in windows.values() if len(occ) > 1]
    cands.sort(key=lambda c: -len(c[1]))
    for chunk, occ in cands:
        fresh = [(f, ln) for f, ln, _c in occ
                 if (f, ln) not in used_spans]
        if len(fresh) < 2:
            continue
        for f, ln in fresh:
            for k in range(min_lines):
                used_spans.add((f, ln + k))
        groups.append({
            "lines": min_lines, "occurrences": len(fresh),
            "locations": [{"file": f, "line": ln} for f, ln in fresh],
            "preview": chunk[0][:100],
            "duplicated_lines": min_lines * (len(fresh) - 1)})
    groups.sort(key=lambda g: -g["duplicated_lines"])
    return {"kind": "wave12_duplicates", "target": ctx["target"],
            "min_lines": min_lines, "groups": groups,
            "total_duplicated_lines": sum(g["duplicated_lines"]
                                          for g in groups),
            "issues": [_issue("W12-DUP", "info",
                              f"كتلة {g['lines']} أسطر مكررة "
                              f"{g['occurrences']} مرات: {g['preview']}",
                              g["locations"][0]["file"],
                              g["locations"][0]["line"]) for g in groups],
            "note": "مطابقة نصية بعد تطبيع المسافات والتعليقات؛ "
                    "إعادة تسمية متغيرات بتخفي التكرار عن الفحص ده."}


# ---------------------------------------------------------------- أمان

_SECRET_PATTERNS = [
    ("W12-SEC-KEY", re.compile(
        r"\b(sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|"
        r"github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|"
        r"xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{20,})\b"),
     "مفتاح API بصيغة معروفة مكتوب في الكود"),
    ("W12-SEC-JWT", re.compile(
        r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\."
        r"[A-Za-z0-9_-]{10,}\b"), "JWT مكتوب في الكود"),
    ("W12-SEC-PEM", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
     "مفتاح خاص (PEM) جوه المشروع"),
    ("W12-SEC-BEARER", re.compile(r"Bearer\s+[A-Za-z0-9._-]{16,}"),
     "توكن Bearer مكتوب حرفياً"),
]
_SECRET_ASSIGN = re.compile(
    r"(?i)(api[_-]?key|secret|token|password|passwd|مفتاح|كلمة_سر|"
    r"كلمة_السر|سر_الوصول)\s*[:=]\s*[\"']([^\"']{8,})[\"']")
_PLACEHOLDER = re.compile(
    r"(?i)^(example|مثال|xxx+|\.\.\.|your[_-]|placeholder|test|"
    r"تجريبي|حط_|ضع_|<[^>]+>|\$\{|os\.environ)")
_EVAL_NAMES = {"eval", "exec", "نفذ_امر", "شغل_كود_سهل", "اضافة_متصفح",
               "نفذ_كود", "قيم_كود"}
_HTTP_RE = re.compile(r"http://[^\s\"'\)]+")
_LOCAL_HTTP = ("http://localhost", "http://127.0.0.1", "http://10.0.2.2")


def _mask(value):
    value = str(value)
    return value[:3] + "…" + f"({len(value)} حرف، مقنّع)" if len(value) > 3 \
        else "…(مقنّع)"


def security_scan(target):
    """مسح أمان ثابت: أسرار حرفية، http مكشوف، نداءات تنفيذ كود.

    الأسرار بتتقنع في التقرير (مبنعيدش نشرها). http المحلي
    (localhost/محاكي) معلومة مش تحذير.
    """
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    findings = []
    texts = [(pf["rel"], pf["source"]) for pf in parsed]
    if ctx["config_path"]:
        texts.append(("sahl.json", _read_text(ctx["config_path"])))
    for rel, source in texts:
        for lineno, line in enumerate(source.splitlines(), 1):
            for code, pattern, msg in _SECRET_PATTERNS:
                m = pattern.search(line)
                if m:
                    findings.append(_issue(
                        code, "error", msg + " — انقله لتخزين آمن/بيئة "
                        "وغيّره، اللي اتكتب في كود يعتبر مكشوف",
                        rel, lineno, masked=_mask(m.group(0))))
            m = _SECRET_ASSIGN.search(line)
            if m and not _PLACEHOLDER.search(m.group(2)):
                findings.append(_issue(
                    "W12-SEC-ASSIGN", "error",
                    f"قيمة سرية حرفية ل«{m.group(1)}» — المفتاح من "
                    "احفظ_آمن/بيئة بس، مش في الكود",
                    rel, lineno, masked=_mask(m.group(2))))
            for url in _HTTP_RE.findall(line):
                local = url.startswith(_LOCAL_HTTP)
                findings.append(_issue(
                    "W12-SEC-HTTP", "info" if local else "warning",
                    ("رابط http محلي (تطوير) — مقبول محلياً بس"
                     if local else
                     "رابط http مكشوف — استخدم https (الـAPK بيمنع "
                     "cleartext افتراضياً أصلاً)"),
                    rel, lineno, url=url[:120]))
    for pf in parsed:
        if not pf["stmts"]:
            continue
        for node in _all_exprs(pf["stmts"]):
            if node[0] in ("call", "safe_call") and len(node) > 1 \
                    and isinstance(node[1], tuple) and node[1][0] == "var" \
                    and node[1][1] in _EVAL_NAMES:
                findings.append(_issue(
                    "W12-SEC-EVAL", "warning",
                    f"نداء تنفيذ كود «{node[1][1]}» — اتأكد إن المدخل "
                    "مش جاي من مستخدم/شبكة من غير تحقق",
                    pf["rel"], node[3] if len(node) > 3 else None))
    counts = Counter(f["severity"] for f in findings)
    return {"kind": "wave12_security", "target": ctx["target"],
            "findings": findings, "issues": findings,
            "summary": {"error": counts.get("error", 0),
                        "warning": counts.get("warning", 0),
                        "info": counts.get("info", 0)},
            "note": "مسح أنماط ثابت: غياب النتائج مش إثبات أمان، "
                    "والأسرار مقنّعة في التقرير عمداً."}


# ------------------------------------------------------- إمكانية وصول

def _literal_label(expr):
    """نص حرفي أو None لو تعبير ديناميكي/فاضي."""
    if isinstance(expr, tuple) and expr and expr[0] == "str":
        return expr[1]
    return None


def accessibility_lint(target):
    """فحص وصول ثابت: عناصر تفاعلية من غير وصف لقارئ الشاشة.

    الـruntime بيحط contentDescription من نص العنصر، فالنص الفاضي
    أو الأيقونة لوحدها = عنصر صامت لقارئ الشاشة. النص الديناميكي
    مبيتفحصش (بيتذكر كغير قابل للتحقق، مش خطأ).
    """
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    findings, checked, dynamic = [], 0, 0
    label_kinds = {"button": "زر", "chip": "شريحة", "listitem": "عنصر قائمة",
                   "navitem": "عنصر تنقل", "page": "صفحة",
                   "heading": "عنوان", "subtitle": "وصف", "badge": "شارة",
                   "search": "بحث", "avatar": "صورة شخصية",
                   "dialog": "حوار", "sheet": "شيت", "toast": "تنبيه",
                   "confirm": "تأكيد"}
    for pf in parsed:
        if not pf["stmts"]:
            continue
        has_describe = any(
            n[0] == "call" and isinstance(n[1], tuple)
            and n[1][0] == "var" and n[1][1] in ("وصف_وصول", "describe")
            for n in _all_exprs(pf["stmts"]))
        for stmt in walk_stmts(pf["stmts"]):
            kind = stmt[0]
            if kind in label_kinds and len(stmt) > 1:
                checked += 1
                label = _literal_label(stmt[1])
                if label is None:
                    dynamic += 1
                elif not label.strip():
                    findings.append(_issue(
                        "W12-A11Y-LABEL", "warning",
                        f"{label_kinds[kind]} من غير نص — قارئ الشاشة "
                        "مش هيلاقي وصف (contentDescription فاضي)",
                        pf["rel"], stmt_line(stmt)))
                elif len(label.strip()) < 2:
                    findings.append(_issue(
                        "W12-A11Y-SHORT", "info",
                        f"نص {label_kinds[kind]} قصير جداً «{label}» — "
                        "وصف أوضح لقارئ الشاشة أحسن",
                        pf["rel"], stmt_line(stmt)))
                if kind == "button" and len(stmt) > 2 and stmt[2] is not None \
                        and label is not None and not label.strip():
                    findings.append(_issue(
                        "W12-A11Y-ICONONLY", "warning",
                        "زر أيقونة بس من غير نص — ضيف نص أو وصف_وصول",
                        pf["rel"], stmt_line(stmt)))
            if kind == "lottie":
                checked += 1
                if not has_describe:
                    findings.append(_issue(
                        "W12-A11Y-MEDIA", "info",
                        "متحرك (Lottie) من غير وصف_وصول في الملف — لو "
                        "بيحمل معنى، اديله وصف؛ لو زخرفة سيبه",
                        pf["rel"], stmt_line(stmt)))
        for node in _all_exprs(pf["stmts"]):
            if node[0] in ("call", "safe_call") and isinstance(node[1], tuple) \
                    and node[1][0] == "var" \
                    and node[1][1] in ("حقل_ادخال", "حقل_سري", "input"):
                checked += 1
                args = node[2] if len(node) > 2 else []
                hint = _literal_label(args[0]) if args else ""
                if hint is not None and not hint.strip():
                    findings.append(_issue(
                        "W12-A11Y-HINT", "warning",
                        "حقل إدخال من غير تلميح/وصف — قارئ الشاشة "
                        "مش هيعرف الحقل ده لإيه",
                        pf["rel"], node[3] if len(node) > 3 else None))
            if node[0] in ("call", "safe_call") and isinstance(node[1], tuple) \
                    and node[1][0] == "var" and node[1][1] in ("صورة", "image"):
                checked += 1
                args = node[2] if len(node) > 2 else []
                if len(args) < 2 and not has_describe:
                    findings.append(_issue(
                        "W12-A11Y-IMAGE", "info",
                        "صورة من غير وصف بديل واضح في النداء — لو "
                        "بتحمل معنى ضيف وصف_وصول",
                        pf["rel"], node[3] if len(node) > 3 else None))
        for node in _all_exprs(pf["stmts"]):
            # موجة 26: تباين حرفي ناقص بيتلقط ثابتاً (WCAG AA)
            if node[0] in ("call", "safe_call") and isinstance(node[1], tuple) \
                    and node[1][0] == "var" \
                    and node[1][1] in ("هل_تباين_كافي", "contrast_ok",
                                       "نسبة_تباين", "contrast_ratio"):
                args = node[2] if len(node) > 2 else []
                fg = _literal_label(args[0]) if args else None
                bg = _literal_label(args[1]) if len(args) > 1 else None
                if fg and bg:
                    checked += 1
                    try:
                        from .wave26_adaptive import contrast_ok
                        large = len(args) > 2 and args[2][0] == "bool" \
                            and bool(args[2][1])
                        if not contrast_ok(fg, bg, large):
                            findings.append(_issue(
                                "W26-A11Y-CONTRAST", "warning",
                                f"تباين {fg} على {bg} أقل من WCAG AA"
                                + (" للنص الكبير (3:1)" if large
                                   else " للنص العادي (4.5:1)"),
                                pf["rel"],
                                node[3] if len(node) > 3 else None))
                    except Exception:
                        pass  # لون غلط الشكل بيتلقط في الفحص الدلالي
    return {"kind": "wave12_accessibility", "target": ctx["target"],
            "checked_elements": checked, "dynamic_labels": dynamic,
            "findings": findings, "issues": findings,
            "note": "فحص ثابت للنصوص والتباين الحرفي بس؛ حجم اللمس "
                    "وترتيب التركيز محتاجين تشغيل على جهاز/محاكي."}


# ---------------------------------------------------------------- i18n

def _locales_of(config):
    raw = None
    for key in ("locales", "ترجمات", "لغات"):
        if isinstance(config.get(key), dict):
            raw = config[key]
            break
    locales = {}
    if raw:
        for code, table in raw.items():
            if code in ("default", "افتراضي", "الافتراضية"):
                continue
            if isinstance(table, dict):
                locales[code] = table
    plurals = config.get("plurals") or config.get("جمع") or {}
    if isinstance(plurals, dict):
        for code, table in plurals.items():
            if isinstance(table, dict):
                locales.setdefault(code, {}).update(table)
    return locales


def i18n_check(target):
    """مفاتيح ترجمة ناقصة/زايدة/غير مستخدمة + اختلاف {متغيرات}."""
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    locales = _locales_of(ctx["config"])
    used = {}  # key -> (file, line)
    hardcoded_ui = 0
    for pf in parsed:
        if not pf["stmts"]:
            continue
        for node in _all_exprs(pf["stmts"]):
            if node[0] in ("call", "safe_call") and isinstance(node[1], tuple) \
                    and node[1][0] == "var" \
                    and node[1][1] in ("ترجمة", "جمع", "translate", "t") \
                    and len(node) > 2 and node[2]:
                key = _literal_label(node[2][0])
                if key is not None:
                    used.setdefault(key, (pf["rel"],
                                          node[3] if len(node) > 3 else None))
        for stmt in walk_stmts(pf["stmts"]):
            if stmt[0] in ("heading", "subtitle", "button") \
                    and _literal_label(stmt[1]):
                hardcoded_ui += 1
    all_keys = set()
    for table in locales.values():
        all_keys |= set(table)
    # موجة 26: ar-EG الناقص مفتاح موجود في ar مش ناقص فعلياً
    # (سلسلة الاحتياط ar-EG -> ar)، فمتحسبش تحذير كاذب
    def _covered(code, key):
        parent = code.split("-")[0]
        return parent != code and key in locales.get(parent, {})
    missing = {code: sorted(k for k in all_keys - set(table)
                             if not _covered(code, k))
               for code, table in sorted(locales.items())}
    missing = {c: k for c, k in missing.items() if k}
    used_undefined = sorted(set(used) - all_keys) if locales else sorted(used)
    defined_unused = sorted(all_keys - set(used)) if used else []
    placeholder_issues, empty_values = [], []
    for key in sorted(all_keys):
        shapes = {}
        for code, table in locales.items():
            value = table.get(key)
            if isinstance(value, str):
                if not value.strip():
                    empty_values.append({"locale": code, "key": key})
                shapes[code] = sorted(re.findall(r"\{([^}]+)\}", value))
            elif isinstance(value, dict):
                if "other" not in value:
                    placeholder_issues.append({
                        "key": key, "locale": code,
                        "problem": "صيغ جمع من غير other الإجبارية"})
                shapes[code] = sorted(set().union(*[
                    re.findall(r"\{([^}]+)\}", str(v))
                    for v in value.values()]) if value else [])
        if len({tuple(v) for v in shapes.values()}) > 1:
            placeholder_issues.append({"key": key, "shapes": shapes,
                                       "problem": "متغيرات {..} مختلفة بين اللغات"})
    issues = []
    for code, keys in missing.items():
        issues.append(_issue("W12-I18N-MISSING", "warning",
                             f"لغة {code} ناقصها {len(keys)} مفتاح: "
                             + "، ".join(keys[:8])))
    for key in used_undefined:
        f, ln = used.get(key, (None, None))
        issues.append(_issue(
            "W12-I18N-UNDEF", "error" if locales else "warning",
            f"مفتاح ترجمة مستخدم ومش معرف: «{key}»"
            + ("" if locales else " (مفيش locales في sahl.json أصلاً)"),
            f, ln))
    if defined_unused:
        issues.append(_issue("W12-I18N-UNUSED", "info",
                             f"{len(defined_unused)} مفتاح معرف ومش "
                             "مستخدم حرفياً: " + "، ".join(defined_unused[:8])))
    for p in placeholder_issues:
        issues.append(_issue("W12-I18N-PLACEHOLDER", "warning",
                             f"«{p['key']}»: {p['problem']}"))
    if locales and hardcoded_ui:
        issues.append(_issue("W12-I18N-HARDCODED", "info",
                             f"{hardcoded_ui} نص واجهة حرفي مش بيعدي على "
                             "ترجمة() — مش هيتترجم مع تبديل اللغة"))
    return {"kind": "wave12_i18n", "target": ctx["target"],
            "locales": {c: len(t) for c, t in sorted(locales.items())},
            "used_keys": sorted(used), "missing_by_locale": missing,
            "used_undefined": used_undefined,
            "defined_unused": defined_unused,
            "placeholder_issues": placeholder_issues,
            "empty_values": empty_values,
            "hardcoded_ui_strings": hardcoded_ui, "issues": issues}


# ------------------------------------------------------------- صلاحيات

# دالة -> صلاحيات مانيفست محتاجاها فعلاً (فوق BUILTIN_PERMISSIONS)
_FN_PERMISSIONS = {
    "اهتز": ["android.permission.VIBRATE"],
    "اشعار": ["android.permission.POST_NOTIFICATIONS"],
    "اشعار_بعد": ["android.permission.POST_NOTIFICATIONS"],
    "الغ_اشعار": ["android.permission.POST_NOTIFICATIONS"],
    "موقعي": ["android.permission.ACCESS_FINE_LOCATION",
              "android.permission.ACCESS_COARSE_LOCATION"],
    "تابع_موقعي": ["android.permission.ACCESS_FINE_LOCATION",
                   "android.permission.ACCESS_COARSE_LOCATION"],
    "اذن_الموقع": ["android.permission.ACCESS_FINE_LOCATION"],
    "اجلب_رابط": ["android.permission.INTERNET"],
    "fetch": ["android.permission.INTERNET"],
    "طقس": ["android.permission.INTERNET"],
    "متصفح": ["android.permission.INTERNET"],
    "متصفح_جيكو": ["android.permission.INTERNET"],
    "خريطة": ["android.permission.INTERNET"],
    "افتح_كاميرا": ["android.permission.CAMERA"],
    "كاميرا_احترافية": ["android.permission.CAMERA"],
    "اتصل": ["android.permission.CALL_PHONE"],
    "ابعت_رسالة": ["android.permission.SEND_SMS"],
    "جهات_اتصال": ["android.permission.READ_CONTACTS"],
    "اختر_صورة": ["android.permission.READ_MEDIA_IMAGES"],
    "سجل_صوت": ["android.permission.RECORD_AUDIO"],
}
_SENSITIVE = {"android.permission.CAMERA",
              "android.permission.RECORD_AUDIO",
              "android.permission.ACCESS_FINE_LOCATION",
              "android.permission.READ_CONTACTS",
              "android.permission.SEND_SMS",
              "android.permission.CALL_PHONE",
              "android.permission.READ_MEDIA_IMAGES"}


def _permission_maps():
    fn_map = dict(_FN_PERMISSIONS)
    name_map = {}
    try:
        from .android_plus import BUILTIN_PERMISSIONS
        for name, perms in BUILTIN_PERMISSIONS.items():
            fn_map.setdefault(name, list(perms))
    except Exception:
        pass
    try:
        from .codegen import PERMISSION_MAP
        name_map = dict(PERMISSION_MAP)
    except Exception:
        pass
    return fn_map, name_map


def permission_audit(target):
    """صلاحيات معلنة (sahl.json/صلاحية) مقابل مستخدمة فعلاً في الكود."""
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    fn_map, name_map = _permission_maps()
    declared = {}   # perm -> مصدر
    for raw in ctx["config"].get("permissions") or []:
        if isinstance(raw, str):
            declared[name_map.get(raw, raw)] = "sahl.json"
    used = {}       # perm -> [أدلة]
    for pf in parsed:
        if not pf["stmts"]:
            continue
        for stmt in walk_stmts(pf["stmts"]):
            if stmt[0] == "permission":
                label = _literal_label(stmt[1])
                if label:
                    declared[name_map.get(label, label)] = \
                        f"صلاحية في {pf['rel']}:{stmt_line(stmt)}"
        for node in _all_exprs(pf["stmts"]):
            if node[0] not in ("call", "safe_call") \
                    or not isinstance(node[1], tuple) or node[1][0] != "var":
                continue
            name = node[1][1]
            line = node[3] if len(node) > 3 else None
            if name in ("اطلب_اذن", "request_permission") \
                    and len(node) > 2 and node[2]:
                label = _literal_label(node[2][0])
                if label:
                    perm = name_map.get(label, label)
                    used.setdefault(perm, []).append(
                        {"via": name, "file": pf["rel"], "line": line})
            for perm in fn_map.get(name, []):
                used.setdefault(perm, []).append(
                    {"via": name, "file": pf["rel"], "line": line})
    try:
        from .project import integration_permissions
        for perm in integration_permissions(
                ctx["config"].get("integrations") or []):
            used.setdefault(perm, []).append(
                {"via": "integrations في sahl.json", "file": None,
                 "line": None})
    except Exception:
        pass
    declared_set, used_set = set(declared), set(used)
    issues = []
    for perm in sorted(declared_set - used_set):
        issues.append(_issue(
            "W12-PERM-UNUSED",
            "warning" if perm in _SENSITIVE else "info",
            f"صلاحية معلنة ومش باين استخدامها: {perm} "
            f"({declared[perm]}) — شيلها لو مش محتاجها، خصوصاً "
            "الحساسة بتصعب مراجعة المتجر"))
    for perm in sorted(used_set - declared_set):
        ev = used[perm][0]
        issues.append(_issue(
            "W12-PERM-UNDECLARED", "info",
            f"صلاحية مستخدمة ومش معلنة في sahl.json: {perm} "
            f"(عن طريق {ev['via']}) — البناء بيضيفها تلقائياً، "
            "بس إعلانها صراحة أوضح", ev["file"], ev["line"]))
    return {"kind": "wave12_permissions", "target": ctx["target"],
            "declared": [{"permission": p, "source": declared[p],
                          "sensitive": p in _SENSITIVE}
                         for p in sorted(declared_set)],
            "used": [{"permission": p, "sensitive": p in _SENSITIVE,
                      "evidence": used[p][:5]} for p in sorted(used_set)],
            "declared_unused": sorted(declared_set - used_set),
            "used_undeclared": sorted(used_set - declared_set),
            "sensitive_used": sorted(used_set & _SENSITIVE),
            "issues": issues,
            "note": "الاستخدام من نداءات معروفة ثابتاً؛ صلاحية "
                    "لتبعية/ميزة ديناميكية ممكن تبان غير مستخدمة وهي لازمة."}


# --------------------------------------------------------------- أصول

def asset_audit(target):
    """أصول: أحجام، كبيرة، مكررة المحتوى، غير مرجعية، مرجعية ناقصة."""
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    assets_name = ctx["config"].get("assets") or "assets"
    assets_dir = os.path.join(ctx["root"], str(assets_name))
    referenced = set()
    for pf in parsed:
        for m in re.findall(r"[\"']([^\"']+\.[A-Za-z0-9]{2,5})[\"']",
                            pf["source"]):
            referenced.add(m.replace("\\", "/"))
            referenced.add(os.path.basename(m))
    files, by_hash = [], defaultdict(list)
    if os.path.isdir(assets_dir):
        for dirpath, dirs, names in os.walk(assets_dir):
            dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
            for name in sorted(names):
                if name == ".gitkeep":
                    continue
                path = os.path.join(dirpath, name)
                size = os.path.getsize(path)
                rel = _rel(path, ctx["root"])
                digest = None
                if size <= 20 * 1024 * 1024:
                    with open(path, "rb") as f:
                        digest = hashlib.md5(f.read()).hexdigest()
                    by_hash[digest].append(rel)
                is_ref = (rel.replace(os.sep, "/") in referenced
                          or name in referenced
                          or any(r.endswith("/" + name) for r in referenced))
                files.append({"file": rel, "bytes": size,
                              "ext": os.path.splitext(name)[1].lower(),
                              "referenced": is_ref, "md5": digest})
    duplicates = [sorted(v) for v in by_hash.values() if len(v) > 1]
    missing_refs = sorted(
        r for r in referenced
        if (r.startswith("assets/") or "/" in r)
        and os.path.splitext(r)[1].lower() in _ASSET_EXTS
        and not os.path.isfile(os.path.join(ctx["root"], r))
        and not any(f["file"].endswith("/" + os.path.basename(r))
                    for f in files))
    issues = []
    for f in files:
        if f["bytes"] > 2 * 1024 * 1024:
            issues.append(_issue("W12-ASSET-BIG", "warning",
                                 f"أصل كبير ({f['bytes'] // 1024}KB): "
                                 f"{f['file']} — بيكبر الـAPK وحصة التنزيل",
                                 f["file"]))
        elif f["bytes"] > 500 * 1024:
            issues.append(_issue("W12-ASSET-BIG", "info",
                                 f"أصل {f['bytes'] // 1024}KB: {f['file']}",
                                 f["file"]))
        if f["bytes"] == 0:
            issues.append(_issue("W12-ASSET-EMPTY", "warning",
                                 f"أصل فاضي: {f['file']}", f["file"]))
        if not f["referenced"]:
            issues.append(_issue("W12-ASSET-UNREF", "info",
                                 f"أصل مش باين مرجع حرفي ليه: {f['file']} "
                                 "(ممكن يتحمل بالاسم ديناميكياً)",
                                 f["file"]))
    for group in duplicates:
        issues.append(_issue("W12-ASSET-DUP", "info",
                             "أصول مكررة المحتوى: " + "، ".join(group)))
    for ref in missing_refs:
        issues.append(_issue("W12-ASSET-MISSING", "error",
                             f"مرجع أصل مش موجود على القرص: {ref}"))
    by_ext = Counter()
    for f in files:
        by_ext[f["ext"] or "(بدون)"] += f["bytes"]
    return {"kind": "wave12_assets", "target": ctx["target"],
            "assets_dir": _rel(assets_dir, ctx["root"])
                          if os.path.isdir(assets_dir) else None,
            "files": sorted(files, key=lambda f: -f["bytes"]),
            "total_bytes": sum(f["bytes"] for f in files),
            "bytes_by_ext": dict(sorted(by_ext.items(),
                                        key=lambda kv: -kv[1])),
            "duplicates": duplicates, "missing_references": missing_refs,
            "issues": issues}


# ------------------------------------------------------------- تبعيات

def dependency_report(target):
    """تبعيات sahl.json: ترخيص وحجم تقريبي ومحلي فعلي، من غير شبكة."""
    ctx = _resolve(target)
    rows, warnings, errors = [], [], []
    try:
        from .deps import classify_license, parse_dependencies
        report = parse_dependencies(ctx["config"], project_dir=ctx["root"])
        warnings = list(getattr(report, "warnings", []) or [])
        errors = list(getattr(report, "errors", []) or [])
        for dep in getattr(report, "dependencies", []) or []:
            local_bytes = None
            raw = getattr(dep, "raw", None)
            path = getattr(dep, "path", None) or (
                raw.get("path") if isinstance(raw, dict) else None)
            if path:
                full = os.path.join(ctx["root"], str(path))
                if os.path.isfile(full):
                    local_bytes = os.path.getsize(full)
                elif os.path.isdir(full):
                    local_bytes = sum(
                        os.path.getsize(os.path.join(dp, n))
                        for dp, _d, ns in os.walk(full) for n in ns)
            rows.append({
                "name": getattr(dep, "name", None) or
                        getattr(dep, "coordinate", None) or str(dep),
                "coordinate": getattr(dep, "coordinate", None),
                "version": getattr(dep, "version", None),
                "scope": getattr(dep, "scope", None),
                "license": getattr(dep, "license", None),
                "license_kind": classify_license(
                    getattr(dep, "license", None)),
                "approx_mb": getattr(dep, "approx_mb", None),
                "local_bytes": local_bytes,
                "pinned": getattr(dep, "pinned", None)})
    except Exception as e:
        errors.append(f"قراءة التبعيات فشلت: {e}")
    # حزم محلية libs/ + packages في الإعداد
    libs_dir = os.path.join(ctx["root"], "libs")
    libs = []
    if os.path.isdir(libs_dir):
        for name in sorted(os.listdir(libs_dir)):
            full = os.path.join(libs_dir, name)
            if os.path.isdir(full):
                size = sum(os.path.getsize(os.path.join(dp, n))
                           for dp, _d, ns in os.walk(full) for n in ns)
                libs.append({"name": name, "bytes": size})
    issues = [_issue("W12-DEP", "warning", w) for w in warnings]
    issues += [_issue("W12-DEP", "error", e) for e in errors]
    for row in rows:
        if not row["license"]:
            issues.append(_issue("W12-DEP-LICENSE", "warning",
                                 f"تبعية «{row['name']}» ترخيصها مش معروف "
                                 "— ضيف license في sahl.json"))
        if row["approx_mb"] and row["approx_mb"] > 10:
            issues.append(_issue("W12-DEP-BIG", "warning",
                                 f"تبعية «{row['name']}» حجمها التقريبي "
                                 f"{row['approx_mb']}MB — هتكبر الـAPK جداً"))
    total_approx = round(sum(r["approx_mb"] or 0 for r in rows), 2)
    return {"kind": "wave12_dependencies", "target": ctx["target"],
            "dependencies": rows, "local_libs": libs,
            "total_approx_mb": total_approx,
            "license_summary": dict(Counter(
                r["license"] or "غير معروف" for r in rows)),
            "warnings": warnings, "errors": errors, "issues": issues,
            "note": "الأحجام تقريبية من كتالوج deps (مش قياس رسمي) "
                    "والفحص من غير شبكة ولا تنزيل."}


# ---------------------------------------------- استيرادات ومهام معلقة

_STDLIB_EXPORTS = None


def _stdlib_exports():
    global _STDLIB_EXPORTS
    if _STDLIB_EXPORTS is None:
        try:
            from .stdlib_registry import canonical_module, make_modules
            _STDLIB_EXPORTS = {canonical_module(k): set(v)
                               for k, v in make_modules().items()}
        except Exception:
            _STDLIB_EXPORTS = {}
    return _STDLIB_EXPORTS


def unused_imports(target):
    """استيرادات مكتبة/ملف مش باين استخدامها + مكررة + ملف ناقص.

    مكتبة قياسية: لو ولا اسم من أسمائها المصدرة مستخدم في المشروع.
    ملف: لو ولا تعريف علوي منه مستخدم في باقي ملفات المشروع (البرنامج
    المدمج نطاقه عام، فالاستخدام في شاشة تانية بيحسب) ومفيش آثار
    جانبية علوية باينة. تحذير مش خطأ: الاستيراد ممكن يكون لآثار
    جانبية أو إعادة تصدير.
    """
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    by_path = {os.path.normpath(pf["path"]): pf for pf in parsed}
    exports = _stdlib_exports()
    refs_by_file = {}
    for pf in parsed:
        v, m, _s = _referenced_names([pf])
        refs_by_file[pf["rel"]] = v | m
    all_refs = set().union(*refs_by_file.values()) if refs_by_file else set()
    rows, issues = [], []
    for pf in parsed:
        if not pf["stmts"]:
            continue
        vars_ = members = all_refs
        seen = Counter()
        for stmt in pf["stmts"]:
            if stmt[0] != "import":
                continue
            mod, line = stmt[1], stmt_line(stmt)
            seen[mod] += 1
            if seen[mod] > 1:
                issues.append(_issue("W12-IMPORT-DUP", "info",
                                     f"استيراد مكرر: {mod}", pf["rel"], line))
                continue
            is_file = isinstance(mod, str) and (
                "/" in mod or mod.endswith(".sahl"))
            if is_file:
                cand = os.path.normpath(os.path.join(
                    os.path.dirname(pf["path"]), mod))
                candidates = [cand, cand + ".sahl",
                              os.path.join(cand, "main.sahl")]
                found = next((c for c in candidates if os.path.isfile(c)),
                             None)
                if not found:
                    rows.append({"import": mod, "file": pf["rel"],
                                 "line": line, "status": "missing"})
                    issues.append(_issue("W12-IMPORT-MISSING", "error",
                                         f"ملف مستورد مش موجود: {mod}",
                                         pf["rel"], line))
                    continue
                target_pf = by_path.get(os.path.normpath(found))
                if target_pf is None:
                    # بره شجرة الفحص (libs مثلاً): نحلله لوحده
                    try:
                        src = _read_text(found)
                        target_pf = {"stmts": Parser(
                            tokenize(src)).parse(), "rel": mod}
                    except Exception:
                        target_pf = {"stmts": None, "rel": mod}
                defined = {s[1] for s in (target_pf["stmts"] or [])
                           if s[0] in ("fun", "class", "let")}
                side_effects = any(
                    s[0] not in ("fun", "class", "let", "import")
                    for s in (target_pf["stmts"] or []))
                elsewhere = set()
                for rel, refs in refs_by_file.items():
                    if rel != target_pf.get("rel"):
                        elsewhere |= refs
                used = bool(defined & elsewhere)
                status = "used" if used else (
                    "side_effects" if side_effects else "unused")
                rows.append({"import": mod, "file": pf["rel"], "line": line,
                             "status": status,
                             "defined": sorted(defined)[:20]})
                if status == "unused":
                    issues.append(_issue(
                        "W12-IMPORT-UNUSED", "warning",
                        f"استيراد ملف مش باين استخدام أي تعريف منه: {mod}",
                        pf["rel"], line))
            else:
                try:
                    from .stdlib_registry import canonical_module
                    canon = canonical_module(mod)
                except Exception:
                    canon = mod
                names = exports.get(canon)
                if names is None:
                    rows.append({"import": mod, "file": pf["rel"],
                                 "line": line, "status": "unknown_module"})
                    issues.append(_issue(
                        "W12-IMPORT-UNKNOWN", "warning",
                        f"مكتبة مش معروفة في السجل القياسي: {mod}",
                        pf["rel"], line))
                    continue
                used_names = sorted(names & (vars_ | members))
                status = "used" if used_names else "unused"
                rows.append({"import": mod, "file": pf["rel"], "line": line,
                             "status": status, "used_names": used_names})
                if status == "unused":
                    issues.append(_issue(
                        "W12-IMPORT-UNUSED", "warning",
                        f"استيراد مكتبة «{mod}» ومفيش أي دالة منها "
                        "مستخدمة في الملف", pf["rel"], line))
    return {"kind": "wave12_imports", "target": ctx["target"],
            "imports": rows, "issues": issues,
            "note": "بعض أسماء المكتبات متاحة كمدمجات أصلاً؛ الحكم "
                    "هنا على ظهور الاسم في الملف بس."}


_TODO_RE = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b[:\s]*(.*)")


def todo_scan(target):
    """TODO/FIXME/HACK/XXX في ملفات سهل (وsahl.json/README المشروع)."""
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    items = []
    texts = [(pf["rel"], pf["source"]) for pf in parsed]
    for extra in ("README.md", "sahl.json"):
        path = os.path.join(ctx["root"], extra)
        if os.path.isfile(path) and ctx["is_project"]:
            texts.append((extra, _read_text(path)))
    for rel, source in texts:
        for lineno, line in enumerate(source.splitlines(), 1):
            m = _TODO_RE.search(line)
            if m:
                items.append({"tag": m.group(1), "file": rel,
                              "line": lineno,
                              "text": m.group(2).strip()[:160]})
    return {"kind": "wave12_todos", "target": ctx["target"],
            "items": items,
            "counts": dict(Counter(i["tag"] for i in items)),
            "issues": [_issue("W12-TODO",
                              "warning" if i["tag"] == "FIXME" else "info",
                              f"{i['tag']}: {i['text'] or '(من غير شرح)'}",
                              i["file"], i["line"]) for i in items]}


# ---------------------------------------------------------- تقدير حجم

# معايرة من docs/release-sizes.md (بناء موحد 1.0): تطبيقات من غير
# تبعيات تقيلة debug ‏~213-263KB وrelease بـR8 ‏~77-129KB.
_BASE_DEBUG = 215 * 1024
_BASE_RELEASE = 80 * 1024
_COMPRESS = {".png": 0.98, ".jpg": 0.98, ".jpeg": 0.98, ".mp3": 0.98,
             ".mp4": 0.98, ".gif": 0.95, ".webp": 0.98, ".ttf": 0.70,
             ".otf": 0.70, ".json": 0.35, ".txt": 0.35, ".xml": 0.35,
             ".svg": 0.40}


def build_size_estimate(target):
    """تقدير حجم APK (debug/release) من المصدر والأصول والتبعيات.

    نموذج معاير مش بناء: أساس runtime موثق + مساهمة مصدر + أصول
    مضغوطة بنسب حسب النوع + تبعيات تقريبية. النطاق ±35% صريح.
    """
    ctx = _resolve(target)
    metrics = code_metrics(target)
    assets = asset_audit(target)
    deps = dependency_report(target)
    code_bytes = metrics["totals"]["bytes"]
    assets_packed = sum(
        int(f["bytes"] * _COMPRESS.get(f["ext"], 0.85))
        for f in assets["files"])
    dep_bytes = int(deps["total_approx_mb"] * 1024 * 1024)
    local_dep_bytes = sum(r["local_bytes"] or 0
                          for r in deps["dependencies"])
    libs_bytes = sum(lib["bytes"] for lib in deps["local_libs"])
    # مساهمة المصدر في dex بعد ضغط zip: تقريب محافظ
    src_debug = int(code_bytes * 1.6)
    src_release = int(code_bytes * 0.55)
    debug = _BASE_DEBUG + src_debug + assets_packed + dep_bytes \
        + local_dep_bytes + libs_bytes
    # R8 بيقلص كود التبعيات عادة بس النسبة مجهولة: 40% افتراض معلن
    release = _BASE_RELEASE + src_release + assets_packed \
        + int(dep_bytes * 0.4) + int(local_dep_bytes * 0.6) + libs_bytes
    existing = []
    for dirpath, dirs, names in os.walk(ctx["root"]):
        dirs[:] = sorted(d for d in dirs if d not in (".git",))
        for name in names:
            if name.endswith(".apk"):
                path = os.path.join(dirpath, name)
                existing.append({"file": _rel(path, ctx["root"]),
                                 "bytes": os.path.getsize(path)})
    issues = []
    if release > 10 * 1024 * 1024:
        issues.append(_issue("W12-SIZE", "warning",
                             f"تقدير release ~{release // (1024*1024)}MB "
                             "— كبير على حصة تنزيل محدودة، راجع التبعيات "
                             "والأصول الكبيرة"))
    elif release > 2 * 1024 * 1024:
        issues.append(_issue("W12-SIZE", "info",
                             f"تقدير release ~{release // 1024}KB"))
    return {"kind": "wave12_size", "target": ctx["target"],
            "estimate": {
                "debug_bytes": debug, "release_bytes": release,
                "debug_range": [int(debug * 0.65), int(debug * 1.35)],
                "release_range": [int(release * 0.65),
                                  int(release * 1.35)]},
            "breakdown": {
                "base_runtime_debug": _BASE_DEBUG,
                "base_runtime_release_r8": _BASE_RELEASE,
                "source_bytes": code_bytes,
                "source_contribution_debug": src_debug,
                "source_contribution_release": src_release,
                "assets_raw": assets["total_bytes"],
                "assets_packed_estimate": assets_packed,
                "dependencies_approx_bytes": dep_bytes,
                "dependencies_local_bytes": local_dep_bytes,
                "local_libs_bytes": libs_bytes},
            "existing_apks": sorted(existing, key=lambda a: a["file"]),
            "issues": issues,
            "note": "تقدير معاير على أحجام dist/release الموثقة "
                    "(±35%)، مش حجم بناء حقيقي. التبعيات التقيلة "
                    "(Gecko/Lottie) بتغير الصورة جذرياً."}


# ------------------------------------------------------------ صحة عامة

def _file_sizes(ctx, parsed):
    rows = [{"file": pf["rel"], "bytes": pf["bytes"],
             "lines": pf["source"].count("\n") + 1} for pf in parsed]
    total_project = 0
    if os.path.isdir(ctx["target"]):
        for dirpath, dirs, names in os.walk(ctx["root"]):
            dirs[:] = [d for d in dirs if d not in _SKIP_DIRS]
            for name in names:
                try:
                    total_project += os.path.getsize(
                        os.path.join(dirpath, name))
                except OSError:
                    pass
    return {"sahl_files": sorted(rows, key=lambda r: -r["bytes"]),
            "largest_sahl": max(rows, key=lambda r: r["bytes"],
                                default=None),
            "total_sahl_bytes": sum(r["bytes"] for r in rows),
            "total_project_bytes_excl_build": total_project}


def project_health(target):
    """تقرير صحة شامل: كل الفحوص + درجة 0-100 بأسباب مخصومة صريحة."""
    ctx = _resolve(target)
    parsed = _parse_files(ctx)
    sections = {
        "metrics": code_metrics(target),
        "imports": unused_imports(target),
        "todos": todo_scan(target),
        "permissions": permission_audit(target),
        "assets": asset_audit(target),
        "dependencies": dependency_report(target),
        "dead_code": dead_code(target),
        "duplicates": duplicate_blocks(target),
        "security": security_scan(target),
        "accessibility": accessibility_lint(target),
        "i18n": i18n_check(target),
        "size": build_size_estimate(target),
    }
    issues = []
    if ctx["config_error"]:
        issues.append(_issue("W12-CONFIG", "error", ctx["config_error"],
                             "sahl.json"))
    if ctx["is_project"] and not ctx["config_path"]:
        issues.append(_issue("W12-CONFIG", "info",
                             "مفيش sahl.json — ده فحص ملفات بس، مش مشروع "
                             "كامل بهيكل سهل"))
    for name, section in sections.items():
        for issue in section.get("issues", []):
            issues.append({**issue, "section": name})
    # درجة: خصم محدود لكل قسم عشان قسم واحد ميوقعش الكل
    deductions = {}
    caps = {"security": 30, "metrics": 15, "imports": 10, "todos": 5,
            "permissions": 10, "assets": 10, "dependencies": 10,
            "dead_code": 10, "duplicates": 5, "accessibility": 10,
            "i18n": 10, "size": 5}
    per_section = defaultdict(float)
    for issue in issues:
        weight = {"error": 8, "warning": 3, "info": 0.5}.get(
            issue["severity"], 1)
        per_section[issue.get("section", "config")] += weight
    score = 100.0
    for section, raw in per_section.items():
        cut = min(raw, caps.get(section, 10))
        deductions[section] = round(cut, 1)
        score -= cut
    score = max(0, round(score))
    grade = ("ممتاز" if score >= 90 else "كويس" if score >= 75 else
             "محتاج شغل" if score >= 55 else "ضعيف")
    counts = Counter(i["severity"] for i in issues)
    return {"kind": "wave12_health", "target": ctx["target"],
            "is_project": ctx["is_project"],
            "config": {"name": ctx["config"].get("name"),
                       "package": ctx["config"].get("package"),
                       "version": ctx["config"].get("version"),
                       "error": ctx["config_error"]},
            "score": score, "grade": grade, "deductions": deductions,
            "issue_counts": {"error": counts.get("error", 0),
                             "warning": counts.get("warning", 0),
                             "info": counts.get("info", 0)},
            "file_sizes": _file_sizes(ctx, parsed),
            "sections": sections, "issues": issues,
            "note": "الدرجة مؤشر فرز أولي بخصومات محدودة لكل قسم، "
                    "مش حكم جودة نهائي ولا بديل عن doctor/check/test."}


# ------------------------------------------------------------ قياسات

_BENCH_SAHL = """
دالة فيب(ن) {
    لو ن < 2 { رجع ن }
    رجع فيب(ن - 1) + فيب(ن - 2)
}
دالة حلقة(ن) {
    متغير مجموع = 0
    كرر ع من 1 الى ن {
        مجموع = (مجموع + ع * ع) % 1000003
    }
    رجع مجموع
}
دالة فرز(ن) {
    متغير ق = []
    متغير بذرة = 12345
    كرر ع من 1 الى ن {
        بذرة = (بذرة * 48271) % 2147483647
        ضيف(ق، بذرة % 100000)
    }
    متغير مرتبة_ق = ق.مرتبة()
    رجع مرتبة_ق[0] + مرتبة_ق[ن // 2] + مرتبة_ق[ن - 1]
}
دالة نصوص(ن) {
    متغير س = ""
    كرر ع من 1 الى ن {
        س = س + "سهل"
    }
    رجع طول(س)
}
"""


def _py_fib(n):
    return n if n < 2 else _py_fib(n - 1) + _py_fib(n - 2)


def _py_loop(n):
    total = 0
    for i in range(1, n + 1):
        total = (total + i * i) % 1000003
    return total


def _py_sort(n):
    seed, lst = 12345, []
    for _ in range(n):
        seed = (seed * 48271) % 2147483647
        lst.append(seed % 100000)
    lst = sorted(lst)
    return lst[0] + lst[n // 2] + lst[n - 1]


def _py_string(n):
    s = ""
    for _ in range(n):
        s = s + "سهل"
    return len(s)


_WORKLOADS = [
    ("fib", "فيبوناتشي تكراري", "فيب", 18, 25, _py_fib),
    ("loop", "حلقة حسابية", "حلقة", 20_000, 1_000_000, _py_loop),
    ("sort", "توليد وفرز قائمة", "فرز", 1_000, 20_000, _py_sort),
    ("string", "بناء نص بالتجميع", "نصوص", 1_000, 20_000, _py_string),
]


def _median_ms(fn, reps):
    fn()  # إحماء
    times, result = [], None
    for _ in range(reps):
        t0 = time.perf_counter()
        result = fn()
        times.append((time.perf_counter() - t0) * 1000)
    return round(statistics.median(times), 3), result, \
        [round(t, 3) for t in times]


def _find_tool(name, *candidates):
    for cand in candidates:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return shutil.which(name)


def _java_toolchain():
    javac = _find_tool("javac", os.path.join(
        REPO_ROOT, ".toolchain", "jdk", "bin", "javac"))
    java = _find_tool("java", os.path.join(
        REPO_ROOT, ".toolchain", "jdk", "bin", "java"))
    android_jar = os.path.join(
        REPO_ROOT, ".toolchain", "android-sdk", "platforms",
        "android-34", "android.jar")
    return javac, java, android_jar if os.path.isfile(android_jar) else None


def _bench_generated_java(sizes, reps):
    """Java المولّدة من نفس مصدر سهل، على JVM سطح مكتب (وكيل معلن)."""
    javac, java, android_jar = _java_toolchain()
    if not javac or not java or not android_jar:
        return {"available": False,
                "label": "Java المولّدة من سهل (JVM سطح مكتب)",
                "reason": "javac/java/android.jar مش متاحين "
                          f"(javac={bool(javac)} java={bool(java)} "
                          f"android.jar={bool(android_jar)})"}
    try:
        from .codegen import transpile
        app_src = _BENCH_SAHL + '\nتطبيق "قياس" {\n    عنوان "قياس"\n}\n'
        java_src, _name, _perms = transpile(app_src)
        methods = {}
        for _key, _label, fn_name, _q, _f, _py in _WORKLOADS:
            m = re.search(r"private Object (v_\w+)\(Object \w+\) \{ // "
                          + re.escape(fn_name) + r"(?: \(سطر \d+\))?\n",
                          java_src)
            if not m:
                return {"available": False,
                        "label": "Java المولّدة من سهل (JVM سطح مكتب)",
                        "reason": f"الدالة المولّدة {fn_name} مش موجودة"}
            methods[fn_name] = m.group(1)
        harness = (
            "import java.lang.reflect.*;\n"
            "import sun.misc.Unsafe;\n"
            "public class Harness {\n"
            "  public static void main(String[] a) throws Exception {\n"
            "    Field f = Unsafe.class.getDeclaredField(\"theUnsafe\");\n"
            "    f.setAccessible(true);\n"
            "    Unsafe u = (Unsafe) f.get(null);\n"
            "    Class<?> c = Class.forName("
            "\"com.mostafa.sahlapp.MainActivity\");\n"
            "    Object inst = u.allocateInstance(c);\n"
            "    Method m = c.getDeclaredMethod(a[0], Object.class);\n"
            "    m.setAccessible(true);\n"
            "    long arg = Long.parseLong(a[1]);\n"
            "    int reps = Integer.parseInt(a[2]);\n"
            "    Object r = null;\n"
            "    for (int i = 0; i < 2; i++) r = m.invoke(inst, arg);\n"
            "    for (int i = 0; i < reps; i++) {\n"
            "      long t0 = System.nanoTime();\n"
            "      r = m.invoke(inst, arg);\n"
            "      long t1 = System.nanoTime();\n"
            "      System.out.println(((t1 - t0) / 1e6) + \" \" + r);\n"
            "    }\n  }\n}\n")
        runtime = []
        for dirpath, _dirs, files in os.walk(
                os.path.join(REPO_ROOT, "runtime")):
            runtime += [os.path.join(dirpath, f) for f in files
                        if f.endswith(".java")]
        results = {}
        with tempfile.TemporaryDirectory() as tmp:
            pkg = os.path.join(tmp, "com", "mostafa", "sahlapp")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "MainActivity.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(java_src)
            with open(os.path.join(tmp, "Harness.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(harness)
            classes = os.path.join(tmp, "classes")
            os.makedirs(classes)
            proc = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", classes] + runtime +
                [os.path.join(pkg, "MainActivity.java"),
                 os.path.join(tmp, "Harness.java")],
                capture_output=True, text=True, timeout=600)
            if proc.returncode != 0:
                return {"available": False,
                        "label": "Java المولّدة من سهل (JVM سطح مكتب)",
                        "reason": "javac فشل: " + proc.stderr[:800]}
            for key, _label, fn_name, _q, _f, _py in _WORKLOADS:
                proc = subprocess.run(
                    [java, "-cp", classes + os.pathsep + android_jar,
                     "Harness", methods[fn_name], str(sizes[key]),
                     str(reps)],
                    capture_output=True, text=True, timeout=600)
                if proc.returncode != 0:
                    return {"available": False,
                            "label": "Java المولّدة من سهل (JVM سطح مكتب)",
                            "reason": f"تشغيل {key} فشل: "
                                      + proc.stderr[:800]}
                times, result = [], None
                for line in proc.stdout.strip().splitlines():
                    ms, res = line.split()
                    times.append(float(ms))
                    result = int(float(res))
                results[key] = {"median_ms": round(
                                    statistics.median(times), 3),
                                "result": result,
                                "times_ms": [round(t, 3) for t in times]}
        return {"available": True,
                "label": "Java المولّدة من سهل (JVM سطح مكتب HotSpot — "
                         "وكيل لمسار APK، مش رقم هاتف ART)",
                "results": results}
    except Exception as e:
        return {"available": False,
                "label": "Java المولّدة من سهل (JVM سطح مكتب)",
                "reason": f"{type(e).__name__}: {e}"}


_KOTLIN_SRC = """
fun fib(n: Long): Long = if (n < 2) n else fib(n - 1) + fib(n - 2)
fun loop(n: Long): Long { var s = 0L; for (i in 1..n) s = (s + i * i) % 1000003; return s }
fun sortW(n: Long): Long {
    var seed = 12345L; val lst = ArrayList<Long>()
    for (i in 1..n) { seed = (seed * 48271) % 2147483647; lst.add(seed % 100000) }
    lst.sort(); return lst[0] + lst[(n / 2).toInt()] + lst[(n - 1).toInt()]
}
fun stringW(n: Long): Long { var s = ""; for (i in 1..n) s += "سهل"; return s.length.toLong() }
fun main(args: Array<String>) {
    val size = args[1].toLong(); val reps = args[2].toInt()
    val fn: (Long) -> Long = when (args[0]) {
        "fib" -> ::fib; "loop" -> ::loop; "sort" -> ::sortW; else -> ::stringW
    }
    var r = 0L
    repeat(2) { r = fn(size) }
    repeat(reps) {
        val t0 = System.nanoTime(); r = fn(size)
        println(((System.nanoTime() - t0) / 1e6).toString() + " " + r)
    }
}
"""


def _bench_kotlin(sizes, reps):
    """Kotlin يدوي مكافئ — بس لو kotlinc موجود فعلاً، وبيتسمى كده."""
    label = "Kotlin (كود يدوي مكافئ، مش مولّد من سهل)"
    kotlinc = shutil.which("kotlinc")
    _javac, java, _jar = _java_toolchain()
    if not kotlinc:
        return {"available": False, "label": label,
                "reason": "kotlinc مش موجود في البيئة — مفيش رقم Kotlin "
                          "ومش هنخترع واحد"}
    if not java:
        return {"available": False, "label": label,
                "reason": "java مش موجود لتشغيل ناتج kotlinc"}
    try:
        results = {}
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "Bench.kt")
            jar = os.path.join(tmp, "bench.jar")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(_KOTLIN_SRC)
            proc = subprocess.run([kotlinc, src, "-include-runtime",
                                   "-d", jar], capture_output=True,
                                  text=True, timeout=900)
            if proc.returncode != 0:
                return {"available": False, "label": label,
                        "reason": "kotlinc فشل: " + proc.stderr[:800]}
            for key in sizes:
                proc = subprocess.run(
                    [java, "-jar", jar, key, str(sizes[key]), str(reps)],
                    capture_output=True, text=True, timeout=600)
                if proc.returncode != 0:
                    return {"available": False, "label": label,
                            "reason": f"تشغيل Kotlin {key} فشل: "
                                      + proc.stderr[:800]}
                times, result = [], None
                for line in proc.stdout.strip().splitlines():
                    ms, res = line.split()
                    times.append(float(ms))
                    result = int(float(res))
                results[key] = {"median_ms": round(
                                    statistics.median(times), 3),
                                "result": result,
                                "times_ms": [round(t, 3) for t in times]}
        return {"available": True, "label": label, "results": results}
    except Exception as e:
        return {"available": False, "label": label,
                "reason": f"{type(e).__name__}: {e}"}


def run_benchmarks(quick=False, reps=None, include_java=True,
                   include_kotlin=True):
    """قياس: مفسر سهل × Python (خط أساس) × Java مولّدة × Kotlin لو متاح.

    نفس الخوارزمية والمدخل، والنتائج (checksum) لازم تتطابق وإلا
    الشغل بيتميز valid=False بدل ما ننشر رقم غلط.
    """
    reps = reps or (3 if quick else 5)
    sizes = {key: (q if quick else f)
             for key, _l, _fn, q, f, _py in _WORKLOADS}
    java_part = _bench_generated_java(sizes, reps) if include_java else {
        "available": False, "label": "Java المولّدة من سهل",
        "reason": "اتخطت بطلب صريح (include_java=False)"}
    kotlin_part = _bench_kotlin(sizes, reps) if include_kotlin else {
        "available": False,
        "label": "Kotlin (كود يدوي مكافئ، مش مولّد من سهل)",
        "reason": "اتخطى بطلب صريح (include_kotlin=False)"}
    from .interpreter import Interpreter
    rows = []
    for key, label, fn_name, _q, _f, py_fn in _WORKLOADS:
        size = sizes[key]
        code = _BENCH_SAHL + f"\nاطبع {fn_name}({size})\n"

        def run_sahl(code=code):
            out = io.StringIO()
            Interpreter(out=out).run(code)
            return int(float(out.getvalue().strip()))

        sahl_ms, sahl_res, sahl_times = _median_ms(run_sahl, reps)
        py_ms, py_res, py_times = _median_ms(lambda: py_fn(size), reps)
        row = {"key": key, "label": label, "size": size,
               "result": sahl_res, "valid": sahl_res == py_res,
               "sahl_interpreter": {"median_ms": sahl_ms,
                                    "times_ms": sahl_times,
                                    "label": "مفسر سهل (تطوير/معاينة، "
                                             "مش مسار أداء APK)"},
               "python_baseline": {"median_ms": py_ms,
                                   "times_ms": py_times,
                                   "label": "Python (خط أساس مرجعي)"},
               "speedup_python_vs_sahl_interp":
                   round(sahl_ms / py_ms, 2) if py_ms else None}
        if java_part.get("available"):
            jr = java_part["results"][key]
            row["java_generated"] = {**jr, "label": java_part["label"]}
            row["valid"] = row["valid"] and jr["result"] == sahl_res
            row["speedup_java_vs_sahl_interp"] = round(
                sahl_ms / jr["median_ms"], 2) if jr["median_ms"] else None
        if kotlin_part.get("available"):
            kr = kotlin_part["results"][key]
            row["kotlin_equivalent"] = {**kr, "label": kotlin_part["label"]}
            row["valid"] = row["valid"] and kr["result"] == sahl_res
        rows.append(row)
    return {"kind": "wave12_benchmarks", "quick": bool(quick),
            "reps_median_of": reps,
            "environment": {"platform": platform.platform(),
                            "python": platform.python_version(),
                            "cpus": os.cpu_count(),
                            "loadavg": list(os.getloadavg())
                                       if hasattr(os, "getloadavg")
                                       else None},
            "workloads": rows,
            "java_generated": {k: v for k, v in java_part.items()
                               if k != "results"},
            "kotlin": {k: v for k, v in kotlin_part.items()
                       if k != "results"},
            "all_valid": all(r["valid"] for r in rows),
            "note": "وسيط بعد إحماء، من غير زمن بدء عملية للمفسر/Python. "
                    "Java على JVM سطح مكتب وكيل مش هاتف، وKotlin يدوي "
                    "مكافئ لو اتقاس أصلاً."}


# ------------------------------------------------------- ملخص محلل أداء

def profiler_summary(target, top=10):
    """يشغل الهدف تحت محلل المفسر ويلخص الأسخن واقتراحات عملية."""
    from .debug_tools import profile_file
    report = profile_file(str(target), top=top)
    functions = report.get("functions", [])
    lines = report.get("lines", [])
    total = report.get("total_ms") or 0
    hottest_fn = functions[0] if functions else None
    hottest_line = lines[0] if lines else None
    suggestions = []
    if hottest_fn and total and hottest_fn["total_ms"] / total > 0.5:
        suggestions.append(
            f"الدالة «{hottest_fn['name']}» واخدة "
            f"{hottest_fn['total_ms'] / total:.0%} من الزمن — ابدأ بيها")
    if hottest_fn and hottest_fn["calls"] > 10000:
        suggestions.append(
            f"«{hottest_fn['name']}» اتنادت {hottest_fn['calls']} مرة — "
            "تكرار/حلقة سخنة؛ فكر في تخزين مؤقت أو حل تكراري")
    if hottest_line and hottest_line["count"] > 1000:
        suggestions.append(
            f"السطر {hottest_line['line']} اتنفذ "
            f"{hottest_line['count']} مرة — جوه حلقة غالباً")
    if not suggestions:
        suggestions.append("مفيش نقطة سخنة مسيطرة باينة في التشغيلة دي")
    return {"kind": "wave12_profile", "target": os.path.abspath(str(target)),
            "total_ms": total, "statements": report.get("statements"),
            "functions": functions, "hot_lines": lines,
            "hottest_function": hottest_fn, "hottest_line": hottest_line,
            "total_calls": sum(f["calls"] for f in functions),
            "suggestions": suggestions,
            "output_preview": (report.get("output") or "")[:500],
            "note": "محلل مفسر بس (مش APK): زمن السطر تقريبي، "
                    "والدوال المدمجة مش محسوبة."}


# ------------------------------------------------------------- تنسيق عربي

def _kb(n):
    if n is None:
        return "؟"
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.2f}MB"
    return f"{n / 1024:.0f}KB"


def _issues_lines(issues, limit=30):
    if not issues:
        return ["  مفيش ملاحظات."]
    icon = {"error": "✗", "warning": "⚠", "info": "·"}
    out = []
    for issue in issues[:limit]:
        where = ""
        if issue.get("file"):
            where = issue["file"] + (f":{issue['line']}"
                                     if issue.get("line") else "") + " "
        out.append(f"  {icon.get(issue['severity'], '·')} "
                   f"[{issue['code']}] {where}{issue['message']}")
    if len(issues) > limit:
        out.append(f"  … و{len(issues) - limit} ملاحظة تانية "
                   "(استخدم --json للكل)")
    return out


def format_arabic(report):
    """dict من أي دالة فوق -> نص عربي جاهز للطباعة في CLI."""
    kind = report.get("kind", "")
    lines = []
    if kind == "wave12_health":
        c = report["issue_counts"]
        lines += [f"صحة المشروع: {report['score']}/100 ({report['grade']})"
                  f" — أخطاء {c['error']}، تحذيرات {c['warning']}، "
                  f"معلومات {c['info']}",
                  f"الهدف: {report['target']}"]
        if report["deductions"]:
            lines.append("الخصومات: " + "، ".join(
                f"{k} -{v}" for k, v in sorted(
                    report["deductions"].items(), key=lambda kv: -kv[1])))
        m = report["sections"]["metrics"]["totals"]
        lines.append(f"الكود: {m['files']} ملف، {m['code_lines']} سطر كود، "
                     f"{m['functions']} دالة، {m['classes']} صنف، "
                     f"أقصى تعقيد تقريبي {m['max_complexity']}")
        size = report["sections"]["size"]["estimate"]
        lines.append(f"تقدير الحجم: debug ~{_kb(size['debug_bytes'])}، "
                     f"release ~{_kb(size['release_bytes'])} (±35%، "
                     "مش بناء حقيقي)")
        lines.append("")
        lines += _issues_lines(report["issues"])
        lines.append(report["note"])
    elif kind == "wave12_metrics":
        t = report["totals"]
        lines += [f"مقاييس الكود: {t['files']} ملف، {t['lines']} سطر "
                  f"({t['code_lines']} كود، {t['comment_lines']} تعليق، "
                  f"{t['blank_lines']} فاضي)",
                  f"دوال {t['functions']}، أصناف {t['classes']}، "
                  f"متوسط تعقيد {t['avg_complexity']}، أقصى "
                  f"{t['max_complexity']}"]
        for f in report["files"]:
            lines.append(f"  {f['file']}: {f['code_lines']} سطر كود، "
                         f"{f['functions']} دالة، تعقيد أقصى "
                         f"{f['max_complexity']}")
        lines += _issues_lines(report["issues"])
    elif kind == "wave12_dead_code":
        lines.append(f"كود ميت محتمل: {len(report['unused'])} من "
                     f"{report['definitions']} تعريف")
        lines += _issues_lines(report["issues"])
        if report["exported_unused_internally"]:
            lines.append("واجهة عامة غير مستخدمة داخلياً (مش ميتة): "
                         + "، ".join(r["name"] for r in
                                     report["exported_unused_internally"]))
        lines.append(report["note"])
    elif kind == "wave12_duplicates":
        lines.append(f"كتل مكررة: {len(report['groups'])} مجموعة، "
                     f"{report['total_duplicated_lines']} سطر مكرر")
        for g in report["groups"]:
            locs = "، ".join(f"{l['file']}:{l['line']}"
                             for l in g["locations"])
            lines.append(f"  {g['lines']} أسطر ×{g['occurrences']}: "
                         f"{g['preview']}  [{locs}]")
    elif kind == "wave12_benchmarks":
        env = report["environment"]
        lines.append(f"قياسات أداء ({'سريعة' if report['quick'] else 'كاملة'}"
                     f"، وسيط {report['reps_median_of']}) — "
                     f"{env['platform']}، Python {env['python']}")
        for row in report["workloads"]:
            parts = [f"{row['label']} ({row['size']})",
                     f"مفسر سهل {row['sahl_interpreter']['median_ms']}ms",
                     f"Python {row['python_baseline']['median_ms']}ms"]
            if "java_generated" in row:
                parts.append("Java مولّدة "
                             f"{row['java_generated']['median_ms']}ms")
            if "kotlin_equivalent" in row:
                parts.append("Kotlin يدوي مكافئ "
                             f"{row['kotlin_equivalent']['median_ms']}ms")
            parts.append(f"نتيجة {row['result']}"
                         + ("" if row["valid"] else " ✗ مش متطابقة"))
            lines.append("  " + " | ".join(parts))
        for key in ("java_generated", "kotlin"):
            part = report[key]
            if not part.get("available"):
                lines.append(f"  {part['label']}: غير متاح — "
                             f"{part.get('reason', '')}")
        lines.append(report["note"])
    elif kind == "wave12_profile":
        lines.append(f"ملخص أداء المفسر: {report['statements']} جملة في "
                     f"{report['total_ms']}ms، "
                     f"{report['total_calls']} نداء دالة")
        for fn in report["functions"]:
            lines.append(f"  {fn['name']}: {fn['calls']} نداء، "
                         f"{fn['total_ms']}ms كلي، {fn['self_ms']}ms ذاتي")
        for ln in report["hot_lines"][:5]:
            lines.append(f"  سطر ساخن {ln['file']}:{ln['line']} "
                         f"×{ln['count']} ({ln['time_ms']}ms)")
        lines += ["اقتراحات:"] + [f"  - {s}" for s in report["suggestions"]]
        lines.append(report["note"])
    elif kind == "wave12_size":
        e, b = report["estimate"], report["breakdown"]
        lines += [f"تقدير حجم APK: debug ~{_kb(e['debug_bytes'])} "
                  f"({_kb(e['debug_range'][0])}–{_kb(e['debug_range'][1])})، "
                  f"release ~{_kb(e['release_bytes'])} "
                  f"({_kb(e['release_range'][0])}–"
                  f"{_kb(e['release_range'][1])})",
                  f"  أساس runtime: debug {_kb(b['base_runtime_debug'])} / "
                  f"release {_kb(b['base_runtime_release_r8'])}",
                  f"  مصدر {_kb(b['source_bytes'])}، أصول مضغوطة تقديرياً "
                  f"{_kb(b['assets_packed_estimate'])}، تبعيات تقريبية "
                  f"{_kb(b['dependencies_approx_bytes'])}"]
        lines += _issues_lines(report["issues"])
        lines.append(report["note"])
    elif kind in ("wave12_security", "wave12_accessibility",
                  "wave12_i18n", "wave12_permissions", "wave12_assets",
                  "wave12_dependencies", "wave12_imports",
                  "wave12_todos"):
        titles = {"wave12_security": "فحص أمان",
                  "wave12_accessibility": "إمكانية وصول",
                  "wave12_i18n": "ترجمات i18n",
                  "wave12_permissions": "تدقيق صلاحيات",
                  "wave12_assets": "تدقيق أصول",
                  "wave12_dependencies": "تبعيات وتراخيص",
                  "wave12_imports": "استيرادات",
                  "wave12_todos": "مهام معلقة"}
        lines.append(titles[kind] + f": {report['target']}")
        if kind == "wave12_permissions":
            lines.append("معلنة: " + (", ".join(
                d["permission"] for d in report["declared"]) or "لا شيء"))
            lines.append("مستخدمة: " + (", ".join(
                u["permission"] for u in report["used"]) or "لا شيء"))
        if kind == "wave12_assets":
            lines.append(f"أصول: {len(report['files'])} ملف، "
                         f"{_kb(report['total_bytes'])}")
        if kind == "wave12_dependencies":
            lines.append(f"تبعيات: {len(report['dependencies'])}، "
                         f"حجم تقريبي {report['total_approx_mb']}MB، "
                         f"تراخيص {report['license_summary']}")
        if kind == "wave12_i18n":
            lines.append(f"لغات: {report['locales']}، مفاتيح مستخدمة "
                         f"{len(report['used_keys'])}")
        lines += _issues_lines(report.get("issues", []))
        if report.get("note"):
            lines.append(report["note"])
    else:
        return json.dumps(report, ensure_ascii=False, indent=2,
                          default=str)
    return "\n".join(lines)


# --------------------------------------------------------- نقطة CLI جاهزة

_COMMANDS = {
    "health": lambda a: project_health(a.target),
    "audit": lambda a: project_health(a.target),
    "metrics": lambda a: code_metrics(a.target),
    "deadcode": lambda a: dead_code(a.target),
    "duplicates": lambda a: duplicate_blocks(a.target,
                                              min_lines=a.min_lines),
    "security": lambda a: security_scan(a.target),
    "a11y": lambda a: accessibility_lint(a.target),
    "i18n": lambda a: i18n_check(a.target),
    "permissions": lambda a: permission_audit(a.target),
    "assets": lambda a: asset_audit(a.target),
    "deps-report": lambda a: dependency_report(a.target),
    "imports": lambda a: unused_imports(a.target),
    "todos": lambda a: todo_scan(a.target),
    "size": lambda a: build_size_estimate(a.target),
    "bench": lambda a: run_benchmarks(quick=a.quick, reps=a.reps,
                                      include_java=not a.no_java,
                                      include_kotlin=not a.no_kotlin),
    "profile-summary": lambda a: profiler_summary(a.target, top=a.top),
}


def cli_main(argv=None):
    """واجهة جاهزة للدمج في sahl_lang/cli.py كأمر فرعي واحد أو أكتر.

    الاستخدام المقترح: ``sahlc.py health|metrics|deadcode|... <target>
    [--json]`` أو أمر جامع ``sahlc.py audit <target>``. بترجع كود خروج:
    0 سليم، 1 لو فيه أخطاء (أو درجة صحة تحت --fail-under).
    """
    import argparse
    ap = argparse.ArgumentParser(prog="wave12-tools",
                                 description="أدوات صحة/أداء سهل 1.2")
    ap.add_argument("command", choices=sorted(_COMMANDS))
    ap.add_argument("target", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quick", action="store_true", help="قياسات سريعة")
    ap.add_argument("--reps", type=int, default=None)
    ap.add_argument("--no-java", action="store_true")
    ap.add_argument("--no-kotlin", action="store_true")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--min-lines", type=int, default=6)
    ap.add_argument("--fail-under", type=float, default=None,
                    help="درجة صحة أقل منها = خروج 1")
    args = ap.parse_args(argv)
    try:
        report = _COMMANDS[args.command](args)
    except FileNotFoundError as e:
        print(f"خطأ: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2,
                         default=str))
    else:
        print(format_arabic(report))
    if args.command in ("health", "audit") and args.fail_under is not None:
        return 0 if report["score"] >= args.fail_under else 1
    errors = sum(1 for i in report.get("issues", [])
                 if i.get("severity") == "error")
    if report.get("kind") == "wave12_benchmarks" \
            and not report.get("all_valid", True):
        return 1
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(cli_main())
