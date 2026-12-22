"""أدوات سهل: منسق (fmt) ومدقق (lint) واكتشاف اختبارات .sahl.

المنسق محافظ بالعمد: بيظبط المسافات البادئة حسب الأقواس، والمسافات
حول العوامل والفواصل، ونهايات الأسطر — ومبيلمسش محتوى النصوص ولا
التعليقات ولا أسطر النصوص متعددة الأسطر، ومبيعيدش ترتيب الكود.
تشغيله مرتين = نفس النتيجة (idempotent).

المدقق قواعد أساسية بأكواد ثابتة S001..S015 (تحذيرات أغلبها،
والأخطاء بس لعدم توازن الأقواس واستيراد ملف مش موجود).
"""
import io
import os
import re
from dataclasses import dataclass

_SKIP_DIRS = ("build", ".git", "__pycache__", ".sahl", ".toolchain")
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF☀-➿️]")
_IMPORT_FILE_RE = re.compile(r'^\s*(?:استورد|import)\s+["\']([^"\']+)["\']')
_DECL_RE = re.compile(r"(?:متغير|ثابت|let|var|const)\s+([^\s=:(،,]+)")


@dataclass
class LintIssue:
    code: str
    line: int
    severity: str          # error | warning | info
    message: str
    file: str = None

    def __str__(self):
        where = f"{self.file}:" if self.file else ""
        return f"{where}{self.line}: {self.severity} {self.code} {self.message}"


def iter_sahl_files(target):
    """ملف .sahl واحد أو كل ملفات المشروع (من غير build/.git/الكاش)."""
    if os.path.isfile(target):
        return [os.path.abspath(target)]
    out = []
    for dirpath, dirs, files in os.walk(target):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
        for fn in sorted(files):
            if fn.endswith(".sahl"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


# ---------------- تقسيم سطر: كود / نصوص / تعليق ----------------

def _split_line(line, in_string=None):
    """-> (code, comment, strings, end_in_string).

    strings: قائمة النصوص الحرفية بعلامات تنصيصها. in_string: علامة
    التنصيص لو السطر اللي فات فتح نص متعدد الأسطر ولسه مقفلش.
    """
    strings, code, i, n = [], [], 0, len(line)
    quote = in_string
    if quote:
        start = 0
        while i < n:
            if line[i] == "\\":
                i += 2
                continue
            if line[i] == quote:
                strings.append(line[start:i + 1])
                code.append(f"__SAHLSTR{len(strings) - 1}__")
                i += 1
                quote = None
                break
            i += 1
        if quote:  # السطر كله جوه نص
            return None, None, [line], quote
    while i < n:
        c = line[i]
        if c == "#":
            return "".join(code), line[i:], strings, None
        if c in "\"'":
            j = i + 1
            while j < n:
                if line[j] == "\\":
                    j += 2
                    continue
                if line[j] == c:
                    break
                j += 1
            if j >= n:  # نص مفتوح بيكمل في السطر اللي بعده
                strings.append(line[i:])
                code.append(f"__SAHLSTR{len(strings) - 1}__")
                return "".join(code), None, strings, c
            strings.append(line[i:j + 1])
            code.append(f"__SAHLSTR{len(strings) - 1}__")
            i = j + 1
            continue
        code.append(c)
        i += 1
    return "".join(code), None, strings, None


def _restore(code, strings):
    for idx, text in enumerate(strings):
        code = code.replace(f"__SAHLSTR{idx}__", text)
    return code


# ---------------- المنسق ----------------

def _space_code(code):
    code = re.sub(r"[ \t]+", " ", code).strip()
    if not code:
        return code
    # مسافة بين كلمة ونص ملزوقين: زر"نص" -> زر "نص" (والعكس)
    code = re.sub(r"(?<=[\w])(?=__SAHLSTR\d+__)", " ", code)
    code = re.sub(r"(__SAHLSTR\d+__)(?=[^\W\d])", r"\1 ", code)
    # عوامل مقارنة/تعيين/قسمة صحيحة: دايماً مسافات حولها
    code = re.sub(r"\s*(==|!=|<=|>=|\+=|-=|\*=|/=|//|=)\s*", r" \1 ", code)
    # + - * / % بس لو ثنائية فعلاً (مش سالب/موجب أحادي)
    code = re.sub(r"(?<=[\w\)\]])\s*([+\-*/%])\s*(?=[\w\(\[])", r" \1 ", code)
    code = re.sub(r"(?<=[\w\)\]])\s*([<>])\s*(?=[\w\(\[])", r" \1 ", code)
    # سالب أحادي بعد كلمة محجوزة: رجع -1 مش رجع - 1
    code = re.sub(r"\b(رجع|ارمي|اطبع|لو|طالما|و|او|أو|مش|return|throw|"
                  r"print|if|while|and|or|not) ([+\-]) (?=[\w\(])",
                  r"\1 \2", code)
    # فواصل (عربي/إنجليزي كما هي) ونقطتين ونقطة
    code = re.sub(r"\s*([,،])\s*", r"\1 ", code)
    code = re.sub(r"\s*:\s*", ": ", code)
    code = re.sub(r"\s*\.\s*", ".", code)
    # أقواس الاستدعاء/القوائم من غير مسافات داخلية (الأقواس المعقوفة لا)
    code = re.sub(r"([\(\[])\s+", r"\1", code)
    code = re.sub(r"\s+([\)\]])", r"\1", code)
    code = re.sub(r",\s*([\)\]])", r",\1", code)
    code = re.sub(r"[ ]{2,}", " ", code)
    return code.strip()


def format_source(source, indent="    "):
    """ينسق مصدر سهل. محافظ وidempotent، ومبيلمسش النصوص/التعليقات."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out, depth, bracket, in_string, blanks = [], 0, 0, None, 0
    for raw in lines:
        if in_string:
            # سطر جوه نص متعدد الأسطر: كما هو حرفياً
            out.append(raw)
            _c, _cm, _s, in_string = _split_line(raw, in_string)
            blanks = 0
            continue
        code, comment, strings, in_string = _split_line(raw.expandtabs(4))
        stripped = (code or "").strip()
        if not stripped and not comment:
            blanks += 1
            if out and blanks <= 2:
                out.append("")
            continue
        blanks = 0
        dedent = 1 if stripped[:1] in ("}", "]", ")") else 0
        level = max(0, depth + (1 if bracket > 0 and not dedent else 0)
                    - dedent)
        text = _restore(_space_code(code or ""), strings)
        if comment:
            comment = comment.rstrip()
            text = f"{text}  {comment}" if text else comment
        out.append(indent * level + text)
        bare = code or ""
        depth = max(0, depth + bare.count("{") - bare.count("}"))
        bracket = max(0, bracket + bare.count("(") + bare.count("[")
                      - bare.count(")") - bare.count("]"))
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n" if out else ""


def format_file(path, check=False):
    """يرجع True لو الملف محتاج/اتنسق. check=True مبيكتبش."""
    with open(path, encoding="utf-8") as f:
        source = f.read()
    formatted = format_source(source)
    if formatted == source:
        return False
    if not check:
        with open(path, "w", encoding="utf-8") as f:
            f.write(formatted)
    return True


def format_target(target, check=False):
    """ينسق ملف/مشروع؛ يرجع قائمة الملفات اللي اتغيرت (أو محتاجة تتغير)."""
    return [p for p in iter_sahl_files(target) if format_file(p, check=check)]


# ---------------- المدقق ----------------

def lint_source(source, filename=None):
    issues = []

    def add(code, line, severity, message):
        issues.append(LintIssue(code, line, severity, message, filename))

    if source and not source.endswith("\n"):
        add("S005", source.count("\n") + 1, "warning",
            "الملف مش بينتهي بسطر جديد")
    lines = source.split("\n")
    stack, in_string, blanks = [], None, 0
    imports, declared, code_words = {}, [], []
    pairs = {"}": "{", "]": "[", ")": "("}
    for lineno, raw in enumerate(lines, 1):
        if len(raw) > 120:
            add("S004", lineno, "warning",
                f"سطر طويل ({len(raw)} حرف) — قسمه")
        if raw != raw.rstrip() and raw.strip():
            add("S002", lineno, "warning", "مسافات زايدة في آخر السطر")
        if raw.startswith("\t") or "\t" in raw[:len(raw) - len(raw.lstrip())]:
            add("S003", lineno, "warning",
                "مسافة بادئة بـ Tab — استخدم 4 مسافات (sahlc fmt بيصلحها)")
        if not raw.strip():
            blanks += 1
            if blanks == 3:
                add("S006", lineno, "warning", "أكتر من سطرين فاضيين ورا بعض")
            continue
        blanks = 0
        code, comment, strings, in_string = _split_line(raw, in_string)
        if code is None:  # جوه نص متعدد الأسطر
            continue
        if comment and re.search(r"\b(TODO|FIXME|XXX)\b", comment):
            add("S007", lineno, "info", "علامة TODO/FIXME لسه موجودة")
        for text in strings:
            if _EMOJI_RE.search(text):
                add("S008", lineno, "warning",
                    "إيموجي في نص — الواجهة بأيقونات Material رسمية")
            if "http://" in text:
                add("S009", lineno, "warning",
                    "رابط http مش آمن — استخدم https")
        for ch in code:
            if ch in "{[(":
                stack.append((ch, lineno))
            elif ch in pairs:
                if not stack or stack[-1][0] != pairs[ch]:
                    add("S001", lineno, "error", f"قوس «{ch}» من غير فتح مقابل")
                else:
                    stack.pop()
        m = _IMPORT_FILE_RE.match(raw)
        if m:
            if m.group(1) in imports:
                add("S010", lineno, "warning",
                    f"استيراد مكرر: {m.group(1)}")
            imports[m.group(1)] = lineno
        for name in _DECL_RE.findall(code):
            declared.append((name, lineno))
        if re.search(r"==\s*(صح|غلط|true|false)\b", code):
            add("S013", lineno, "warning",
                "مقارنة بـ صح/غلط زايدة — استخدم القيمة نفسها أو «مش»")
        if re.search(r"\{\s*\}", code):
            add("S014", lineno, "info", "كتلة فاضية { }")
        if re.match(r"\s*(اطبع|print)\b", code):
            add("S015", lineno, "info", "اطبع للتصحيح؟ شيلها قبل النشر")
        code_words.append(code)
    for ch, lineno in stack:
        add("S001", lineno, "error", f"قوس «{ch}» اتفتح وماتقفلش")
    whole = "\n".join(code_words)
    for name, lineno in declared:
        if name.startswith("_"):
            continue
        if len(re.findall(r"(?<!\w)" + re.escape(name) + r"(?!\w)",
                          whole)) <= 1:
            add("S012", lineno, "warning",
                f"متغير «{name}» معلن ومش مستخدم في الملف ده")
    return sorted(issues, key=lambda i: (i.line, i.code))


def lint_file(path):
    with open(path, encoding="utf-8") as f:
        source = f.read()
    issues = lint_source(source, filename=path)
    base = os.path.dirname(os.path.abspath(path))
    for lineno, raw in enumerate(source.split("\n"), 1):
        m = _IMPORT_FILE_RE.match(raw)
        if m and not os.path.isfile(os.path.join(base, m.group(1))):
            issues.append(LintIssue(
                "S011", lineno, "error",
                f"ملف مستورد مش موجود: {m.group(1)}", path))
    return sorted(issues, key=lambda i: (i.line, i.code))


def lint_target(target):
    issues = []
    for path in iter_sahl_files(target):
        issues.extend(lint_file(path))
    return issues


# ---------------- اختبارات المشروع ----------------

def discover_tests(target):
    """ملف اختبار واحد، أو tests/*.sahl في مجلد المشروع (مرتبة)."""
    if os.path.isfile(target):
        return [os.path.abspath(target)]
    tests_dir = os.path.join(target, "tests")
    if not os.path.isdir(tests_dir):
        return []
    return sorted(os.path.join(tests_dir, fn)
                  for fn in os.listdir(tests_dir) if fn.endswith(".sahl"))


def run_project_tests(target):
    """يشغل كل اختبار .sahl بالمفسر؛ النجاح = من غير خطأ سهل.

    بيرجع [{file, ok, output, error}]. الاختبار بيأكد بنفسه بـ
    «ارمي "رسالة"» لو شرط فشل، أو بيطبع النتيجة للمراجعة.
    """
    from .errors import SahlError
    from .interpreter import Interpreter
    results = []
    for path in discover_tests(target):
        out = io.StringIO()
        try:
            Interpreter(out=out).run_file(path)
            results.append({"file": path, "ok": True,
                            "output": out.getvalue(), "error": None})
        except SahlError as e:
            results.append({"file": path, "ok": False,
                            "output": out.getvalue(), "error": str(e)})
        except Exception as e:  # خطأ غير متوقع = اختبار فاشل برضه
            results.append({"file": path, "ok": False,
                            "output": out.getvalue(),
                            "error": f"{type(e).__name__}: {e}"})
    return results
