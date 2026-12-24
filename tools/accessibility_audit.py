#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق وصول مشروع سهل (موجة 39) — فحص ثابت لقابلية الاستخدام.

بيفحص ملفات .sahl بره build/ بقواعد واضحة قابلة للمراجعة:
- تسمية فارغة: زر/عنوان/وصف/صفحة/عنصر_تنقل بنص "" (خطأ).
- زر عائم أيقونة بس: زر_عائم("add") أو بتسمية فارغة (خطأ) — قارئ
  الشاشة محتاج اسم.
- صورة من غير نص بديل قريب: صورة(...) ومفيش وصف_وصول/نص_بديل/
  اعلن_وصول في ±2 سطر (تحذير؛ صورة زخرفية ممكن تتجاهلها بوعي).
- عنوان إعدادات فارغ: صف_مفتاح("")/صف_اعداد("")/مجموعة_اعدادات("") (خطأ).
- خط صغير: حجم_خط(ن) أو حجم_الخط(ن) أقل من 12 (تحذير).
- هدف لمس صغير: هدف_لمس_كافي(ع، ط) أي بُعد أقل من 48dp (تحذير).
- تباين ضعيف: نسبة_تباين("#..", "#..") أقل من 4.5 (WCAG AA للنص
  العادي) — بيتحسب فعلياً بمعادلة اللمعان النسبي.
- إيموجي في سطر واجهة (تحذير: أيقونة رسمية + تسمية أوضح لقارئ
  الشاشة).
ده فحص ثابت إرشادي، مش بديل عن تجربة TalkBack على جهاز حقيقي.

الاستخدام:
    python3 tools/accessibility_audit.py <project-dir> [--json] [--strict]
بيرجع 0 لو مفيش أخطاء (ومع --strict: ولا تحذيرات)، 1 لو فيه،
2 لخطأ استخدام.
"""
import json
import os
import re
import sys

EXCLUDED_DIRS = {"build", ".git", "__pycache__", ".toolchain", "dist",
                 "node_modules", ".gradle"}
EMPTY_LABEL_RE = re.compile(
    r'(زر|عنوان|وصف|صفحة|عنصر_تنقل|شريحة|بحث)\s+""'
    r'|(صف_مفتاح|صف_اعداد|مجموعة_اعدادات)\s*\(\s*""')
FAB_RE = re.compile(r'زر_عائم\s*\(\s*"[^"]*"\s*(?:,\s*"([^"]*)")?')
IMAGE_RE = re.compile(r'\bصورة\s*\(')
ALT_HINTS = ("وصف_وصول", "نص_بديل", "اعلن_وصول", "أعلن_وصول")
FONT_RE = re.compile(r'حجم_(?:ال)?خط\s*\(\s*(\d+(?:\.\d+)?)\s*\)')
TOUCH_RE = re.compile(
    r'هدف_لمس_كافي\s*\(\s*(\d+(?:\.\d+)?)\s*[,،]\s*(\d+(?:\.\d+)?)\s*\)')
CONTRAST_RE = re.compile(
    r'نسبة_تباين\s*\(\s*"(#[0-9A-Fa-f]{6})"\s*[,،]\s*"(#[0-9A-Fa-f]{6})"')
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
MIN_FONT = 12
MIN_TOUCH_DP = 48
MIN_CONTRAST = 4.5


def _luminance(hex_color):
    channels = []
    for i in (1, 3, 5):
        value = int(hex_color[i:i + 2], 16) / 255.0
        channels.append(value / 12.92 if value <= 0.03928
                        else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] \
        + 0.0722 * channels[2]


def contrast_ratio(color_a, color_b):
    """نسبة تباين WCAG بين لونين #RRGGBB (من 1.0 لحد 21.0)."""
    lum_a, lum_b = _luminance(color_a), _luminance(color_b)
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def audit_accessibility(path):
    root = os.path.abspath(path)
    findings = []
    result = {"path": root, "ok": False, "files_scanned": 0,
              "findings": findings, "errors": 0, "warnings": 0,
              "score": 100, "fatal": []}
    if not os.path.isdir(root):
        result["fatal"].append(f"«{path}» مش مجلد مشروع موجود")
        result["score"] = 0
        return result

    def add(rel, line_no, rule, severity, message):
        findings.append({"file": rel, "line": line_no, "rule": rule,
                         "severity": severity, "message": message})

    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(files):
            if not fn.endswith(".sahl"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            lines = _read(full).splitlines()
            result["files_scanned"] += 1
            for idx, line in enumerate(lines):
                line_no = idx + 1
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                match = EMPTY_LABEL_RE.search(line)
                if match:
                    add(rel, line_no, "empty-label", "error",
                        f"«{match.group(1) or match.group(2)}» بتسمية فارغة — "
                        "قارئ الشاشة مش هيلاقي اسم")
                match = FAB_RE.search(line)
                if match and not (match.group(1) or "").strip():
                    add(rel, line_no, "fab-no-label", "error",
                        "زر_عائم أيقونة بس من غير تسمية نصية")
                if IMAGE_RE.search(line):
                    window = "\n".join(lines[max(0, idx - 2):idx + 3])
                    if not any(hint in window for hint in ALT_HINTS):
                        add(rel, line_no, "image-no-alt", "warning",
                            "صورة من غير وصف_وصول/نص_بديل قريب "
                            "(تجاهلها لو زخرفية بحتة)")
                match = FONT_RE.search(line)
                if match and float(match.group(1)) < MIN_FONT:
                    add(rel, line_no, "small-font", "warning",
                        f"حجم خط {match.group(1)} أقل من {MIN_FONT} "
                        "— صعب القراءة")
                match = TOUCH_RE.search(line)
                if match and min(float(match.group(1)),
                                 float(match.group(2))) < MIN_TOUCH_DP:
                    add(rel, line_no, "small-touch-target", "warning",
                        f"هدف لمس {match.group(1)}x{match.group(2)} "
                        f"أقل من {MIN_TOUCH_DP}dp")
                match = CONTRAST_RE.search(line)
                if match:
                    ratio = contrast_ratio(match.group(1), match.group(2))
                    if ratio < MIN_CONTRAST:
                        add(rel, line_no, "low-contrast", "warning",
                            f"تباين {match.group(1)} على {match.group(2)} "
                            f"= {ratio:.2f} أقل من {MIN_CONTRAST} (WCAG AA)")
                if EMOJI_RE.search(line):
                    add(rel, line_no, "emoji-ui", "warning",
                        "إيموجي في الواجهة — أيقونة رسمية وتسمية أوضح")
    result["errors"] = sum(1 for f in findings
                           if f["severity"] == "error")
    result["warnings"] = sum(1 for f in findings
                             if f["severity"] == "warning")
    result["score"] = max(0, 100 - 10 * result["errors"]
                          - 3 * result["warnings"])
    result["ok"] = result["errors"] == 0 and not result["fatal"]
    return result


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    result = audit_accessibility(args[0])
    if "--json" in argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"تدقيق وصول: {result['path']} "
              f"({result['files_scanned']} ملف، درجة {result['score']}/100)")
        for finding in result["findings"]:
            label = "خطأ" if finding["severity"] == "error" else "تحذير"
            print(f"  {label} {finding['file']}:{finding['line']} "
                  f"[{finding['rule']}] {finding['message']}")
        for error in result["fatal"]:
            print("  خطأ:", error)
        print("النتيجة:", "سليم" if result["ok"] and not result["warnings"]
              else "أخطاء وصول لازم تتصلح" if not result["ok"]
              else "مفيش أخطاء، فيه تحذيرات")
    if not result["ok"]:
        return 1
    if "--strict" in argv and result["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
