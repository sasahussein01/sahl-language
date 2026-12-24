#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق الشاشات الميتة والتنقل الديناميكي (موجة 40).

بيجمع تعريفات الصفحات `صفحة "الاسم"` في ملفات .sahl (بره build/)
ويدور على طريق وصول لكل صفحة:
- أول صفحة في ملف الدخول (sahl.json: entry) هي الرئيسية.
- `عنصر_تنقل "الاسم"` في شريط/تبويبات.
- تنقل حرفي: `تنقل "الاسم"` / `تنقل("الاسم")` /
  `تنقل_بدون_رجوع` / `ارجع_لـ("الاسم")` / `تنقل_مع("الاسم"، ...)`.
- هدف رابط عميق: `عرف_رابط_عميق("app://x", "الاسم")`.
وحارس التنقل `حارس_تنقل("الاسم"، ...)` مش طريق وصول — الحارس
بيحمي صفحة، مش بيفتحها، فمش بيتحسب.

اللي مفيش طريق حرفي ليه بيتصنف:
- «محتمل ديناميكي» لو فيه تنقل غير حرفي في المشروع
  (`تنقل(متغير)` أو `تنقل "صفحة " + س` أو تضمين `$`)، أو اسم
  الصفحة ظاهر كنص حرفي بره تعريفها (قائمة أسماء بتتلف عليها) —
  دي تراجعها يدوياً قبل أي حذف.
- «ميتة» غير كده: غالباً شاشة اتنسيت أو اتشال زرها.

وكمان بيبلغ: تنقل حرفي لصفحة مش معرفة (خطأ حقيقي غالباً غلطة
إملائية)، وتعريف صفحة مكرر بنفس الاسم. الأداة ما بتحذفش أي
حاجة أبداً — القرار بإيدك. ده فحص ثابت، مش بديل عن تجربة
التنقل في التطبيق نفسه.

الاستخدام:
    python3 tools/dead_screen_audit.py <project-dir> [--json] [--strict]
بيرجع 0 عادة، و1 لو فيه تنقل لصفحة مش معرفة أو مشروع مش
موجود، ومع --strict بيرجع 1 كمان لو فيه شاشات ميتة، و2 لخطأ
استخدام.
"""
import json
import os
import re
import sys

EXCLUDED_DIRS = {"build", ".git", "__pycache__", ".toolchain", "dist",
                 "node_modules", ".gradle"}
MAX_FILE_BYTES = 2 * 1024 * 1024

PAGE_RE = re.compile(r'(?<![\w])صفحة\s*\(?\s*"([^"]*)"')
NAV_ITEM_RE = re.compile(r'عنصر_تنقل\s*\(?\s*"([^"]*)"')
# تنقل حرفي بكل صوره؛ الاسم في مجموعة 1. تنقل_مع أول معامل هو الصفحة.
NAV_LITERAL_RE = re.compile(
    r'(?<![\w])(?:تنقل_بدون_رجوع|تنقل_مع|ارجع_لـ|تنقل)'
    r'\s*\(?\s*"([^"]*)"')
DEEP_LINK_RE = re.compile(
    r'عرف_رابط_عميق\s*\(\s*"[^"]*"\s*[,،]\s*"([^"]*)"')
# تنقل غير حرفي: تنقل(متغير) / تنقل متغير / تنقل "نص" + ... /
# تضمين $ جوه النص الحرفي نفسه بيتكشف لوحده. حد كلمة قبلها عشان
# معامل_تنقل/شريط_تنقل/سبب_منع_تنقل مايتحسبوش، ولازم قوس أو
# معامل بعدها عشان كلمة «تنقل» جوه نص وصف ماتتحسبش.
NAV_CALL_RE = re.compile(
    r'(?<![\w])(?:تنقل_بدون_رجوع|تنقل_مع|ارجع_لـ|تنقل)(?![\w])'
    r'(?:\s*\(\s*(?P<paren>"[^"]*")?|\s+(?P<bare>"[^"]*"|[\w]+))')
STRING_RE = re.compile(r'"([^"]*)"')


def _read(path):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def _strip_comments(text):
    """شيل تعليقات # بره النصوص، مع الحفاظ على أرقام الأسطر."""
    out = []
    for line in text.split("\n"):
        buf, in_str, i = [], False, 0
        while i < len(line):
            ch = line[i]
            if ch == '"' and (i == 0 or line[i - 1] != "\\"):
                in_str = not in_str
            elif ch == "#" and not in_str:
                break
            buf.append(ch)
            i += 1
        out.append("".join(buf))
    return "\n".join(out)


def _sahl_files(root):
    found = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(files):
            if fn.endswith(".sahl"):
                found.append(os.path.relpath(
                    os.path.join(dirpath, fn), root))
    return found


def _entry_file(root):
    try:
        with open(os.path.join(root, "sahl.json"),
                  encoding="utf-8", errors="replace") as f:
            data = json.load(f)
        entry = data.get("entry") if isinstance(data, dict) else None
        if isinstance(entry, str) and entry:
            return os.path.normpath(entry)
    except (OSError, ValueError):
        pass
    for guess in ("src/main.sahl", "main.sahl"):
        if os.path.isfile(os.path.join(root, guess)):
            return guess
    return None


def audit_screens(root):
    result = {"path": root, "ok": False, "entry": None,
              "pages": [], "reachable": [], "dead": [],
              "maybe_dynamic": [], "dynamic_sites": [],
              "broken_targets": [], "duplicates": [],
              "skipped_files": [], "errors": []}
    if not os.path.isdir(root):
        result["errors"].append(f"المجلد مش موجود: {root}")
        return result
    entry = _entry_file(root)
    result["entry"] = entry

    defined = {}          # name -> [{file, line}]
    order = []            # أسماء بترتيب أول تعريف
    reachable = {}        # name -> [أسباب الوصول]
    literal_targets = []  # (name, file, line, kind)
    dynamic_sites = []
    string_uses = {}      # نص حرفي -> عدد مرات ظهوره بره التعريف

    def reach(name, why):
        reachable.setdefault(name, [])
        if why not in reachable[name]:
            reachable[name].append(why)

    files = _sahl_files(root)
    # ملف الدخول الأول عشان «أول صفحة» تبقى الرئيسية فعلاً
    if entry in files:
        files.remove(entry)
        files.insert(0, entry)
    home_taken = False
    for rel in files:
        text = _read(os.path.join(root, rel))
        if text is None:
            result["skipped_files"].append(rel)
            continue
        text = _strip_comments(text)
        for lineno, line in enumerate(text.split("\n"), 1):
            page_names_here = set()
            for m in PAGE_RE.finditer(line):
                name = m.group(1)
                page_names_here.add(name)
                if name not in defined:
                    defined[name] = []
                    order.append(name)
                defined[name].append({"file": rel, "line": lineno})
                if rel == entry and not home_taken:
                    home_taken = True
                    reach(name, "أول صفحة في ملف الدخول (الرئيسية)")
            for m in NAV_ITEM_RE.finditer(line):
                literal_targets.append(
                    (m.group(1), rel, lineno, "عنصر_تنقل"))
                reach(m.group(1), "عنصر_تنقل")
            for m in DEEP_LINK_RE.finditer(line):
                literal_targets.append(
                    (m.group(1), rel, lineno, "رابط_عميق"))
                reach(m.group(1), "هدف رابط عميق")
            for m in NAV_LITERAL_RE.finditer(line):
                name = m.group(1)
                if "$" in name:
                    dynamic_sites.append({
                        "file": rel, "line": lineno,
                        "snippet": line.strip()[:80]})
                    continue
                literal_targets.append((name, rel, lineno, "تنقل"))
                reach(name, "تنقل حرفي")
            # تنقل غير حرفي: النداء موجود ومفيش نص حرفي نضيف بعده
            # (أو النص ملزوق بـ +). عنصر_تنقل/حارس_تنقل مش هنا.
            # كلمة «تنقل» جوه نص وصفي مش نداء: فرّغ النصوص الأول
            # (الحرفي النضيف بيبقى "" وبيتخطى، والملزوق بـ + بيبان)
            code_line = STRING_RE.sub('""', line)
            for m in NAV_CALL_RE.finditer(code_line):
                rest = code_line[m.end():].lstrip()
                literal = m.group("paren") or m.group("bare")
                if literal is not None and not literal.startswith('"'):
                    literal = None  # اسم متغير: تنقل ديناميكي
                if literal is not None and "$" not in literal \
                        and not rest.startswith("+"):
                    continue  # حرفي نضيف، اتحسب فوق
                if literal is not None and "$" in literal:
                    continue  # اتسجل في حلقة الحرفي
                dynamic_sites.append({
                    "file": rel, "line": lineno,
                    "snippet": line.strip()[:80]})
            # اسم الصفحة في حارس_تنقل مش دليل وصول ديناميكي —
            # الحارس بيحميها بس، فمايتحسبش استخداماً للنص
            guard_names = set(re.findall(
                r'حارس_تنقل\s*\(\s*"([^"]*)"', line))
            for m in STRING_RE.finditer(line):
                value = m.group(1)
                if value and value not in page_names_here \
                        and value not in guard_names:
                    string_uses[value] = string_uses.get(value, 0) + 1

    result["dynamic_sites"] = dynamic_sites
    for name in order:
        spots = defined[name]
        result["pages"].append({
            "name": name, "defined": spots,
            "reachable_by": reachable.get(name, [])})
        if len(spots) > 1:
            result["duplicates"].append(
                {"name": name, "defined": spots})
        if name in reachable:
            result["reachable"].append(name)
        elif dynamic_sites or string_uses.get(name):
            result["maybe_dynamic"].append(name)
        else:
            result["dead"].append(name)
    seen_broken = set()
    for name, rel, lineno, kind in literal_targets:
        if name not in defined and (name, rel, lineno) not in seen_broken:
            seen_broken.add((name, rel, lineno))
            result["broken_targets"].append({
                "name": name, "file": rel, "line": lineno,
                "kind": kind})
    result["ok"] = not result["broken_targets"] and not result["errors"]
    return result


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    result = audit_screens(args[0])
    if "--json" in argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"شاشات مشروع: {result['path']} "
              f"(الدخول: {result['entry'] or 'مش معروف'})")
        print(f"صفحات: {len(result['pages'])}، بيتوصلها: "
              f"{len(result['reachable'])}، ميتة: "
              f"{len(result['dead'])}، محتمل ديناميكي: "
              f"{len(result['maybe_dynamic'])}")
        for page in result["pages"]:
            spot = page["defined"][0]
            where = f"{spot['file']}:{spot['line']}"
            if page["reachable_by"]:
                print(f"  حية «{page['name']}» ({where}) — "
                      + "، ".join(page["reachable_by"]))
            elif page["name"] in result["maybe_dynamic"]:
                print(f"  محتمل ديناميكي «{page['name']}» ({where}) "
                      "— راجعها يدوياً قبل أي حذف")
            else:
                print(f"  ميتة؟ «{page['name']}» ({where}) — مفيش "
                      "طريق وصول حرفي ليها")
        for site in result["dynamic_sites"]:
            print(f"  تنقل ديناميكي {site['file']}:{site['line']}: "
                  f"{site['snippet']}")
        for dup in result["duplicates"]:
            spots = "، ".join(
                f"{s['file']}:{s['line']}" for s in dup["defined"])
            print(f"  تعريف مكرر «{dup['name']}»: {spots}")
        for broken in result["broken_targets"]:
            print(f"  خطأ: {broken['kind']} لصفحة مش معرفة "
                  f"«{broken['name']}» في "
                  f"{broken['file']}:{broken['line']}")
        for rel in result["skipped_files"]:
            print(f"  اتخطى (كبير أو مش مقروء): {rel}")
        for error in result["errors"]:
            print("  خطأ:", error)
        print("ملحوظة: الأداة ما بتحذفش؛ «ميتة؟» قرار مراجعة.")
    if result["errors"] or result["broken_targets"]:
        return 1
    if "--strict" in argv and result["dead"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
