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
            if line[i:i + len(quote)] == quote:
                strings.append(line[start:i + len(quote)])
                code.append(f"__SAHLSTR{len(strings) - 1}__")
                i += len(quote)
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
            # نص ثلاثي التنصيص """...""" (موجة 14)
            if line[i:i + 3] == c * 3:
                end = line.find(c * 3, i + 3)
                if end < 0:
                    strings.append(line[i:])
                    code.append(f"__SAHLSTR{len(strings) - 1}__")
                    return "".join(code), None, strings, c * 3
                strings.append(line[i:end + 3])
                code.append(f"__SAHLSTR{len(strings) - 1}__")
                i = end + 3
                continue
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
    code = re.sub(r"\s*(==|!=|<=|>=|<<=|>>=|//=|\*\*=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<|>>|//|=)\s*",
                  r" \1 ", code)
    # بتات ثنائية بمسافات (مش && و|| واتحاد الأنواع في سياق نوع:
    # المسافة حول | في النوع مقبولة نحوياً والمنسق ثابت الناتج)
    code = re.sub(r"(?<=[\w\)\]])\s*([&|^])\s*(?=[\w\(\[~])",
                  r" \1 ", code)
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


# ---------------- أدوات المحرر (LSP/REPL) ----------------

KEYWORD_DOCS = {
    "متغير": "متغير اسم = قيمة — تعريف متغير",
    "ثابت": "ثابت اسم = قيمة — تعريف ثابت",
    "اطبع": "اطبع قيمة — طباعة في المخرجات",
    "لو": "لو شرط { ... } ولا { ... } — شرط",
    "ولا": "ولا { ... } — فرع الشرط البديل (else)",
    "طالما": "طالما شرط { ... } — حلقة بشرط",
    "كرر": "كرر س من 1 الى 10 { ... } / كرر عنصر في قائمة { ... } — حلقة",
    "دالة": "دالة اسم(معاملات) { رجع قيمة } — تعريف دالة",
    "رجع": "رجع قيمة — إرجاع من الدالة",
    "صنف": "صنف اسم { متغيرات ودوال } — تعريف صنف",
    "حاول": "حاول { ... } امسك خطأ { ... } — معالجة أخطاء",
    "امسك": "امسك خطأ { ... } — التقاط خطأ من حاول",
    "ارمي": "ارمي قيمة — رمي خطأ يمسكه امسك",
    "استورد": "استورد مكتبة / استورد \"ملف.sahl\" — استيراد مكتبة أو ملف",
    "صح": "صح — القيمة المنطقية true",
    "غلط": "غلط — القيمة المنطقية false",
    "فاضي": "فاضي — لا قيمة (null)",
    "تطبيق": "تطبيق \"الاسم\" { ... } — كتلة التطبيق الرئيسية",
    "صفحة": "صفحة \"الاسم\" { ... } — صفحة في التطبيق",
    "زر": "زر \"النص\" { ... } — زر ينفذ الكتلة عند الضغط",
    "عنوان": "عنوان \"النص\" — عنوان كبير في الواجهة",
    "بطاقة": "بطاقة { ... } — حاوية بشكل بطاقة",
    "صف": "صف { ... } — ترتيب أفقي",
    "عمود": "عمود { ... } — ترتيب عمودي",
    "طابق": "طابق قيمة { حالة نمط { ... } } — مطابقة أنماط",
    "غير_متزامن": "غير_متزامن دالة اسم() { ... } — دالة غير متزامنة",
    "انتظر": "انتظر مستقبل — انتظار نتيجة غير متزامنة",
    "let": "let name = value — declare a variable",
    "fun": "fun name(params) { return value } — define a function",
    "if": "if cond { ... } else { ... }",
    "print": "print value",
    "return": "return value — return from a function",
    "import": "import module / import \"file.sahl\"",
    "class": "class Name { fields and methods }",
}

BUILTIN_DOCS = {
    "طول": "طول(قيمة) — طول نص أو قائمة أو قاموس",
    "len": "len(value) — length of text/list/dict",
    "ضيف": "ضيف(قائمة، عنصر) — إضافة عنصر لآخر القائمة",
    "نص": "نص(قيمة) — تحويل القيمة لنص",
    "رقم": "رقم(قيمة) — تحويل القيمة لرقم",
    "نوع": "نوع(قيمة) — اسم نوع القيمة (رقم/نص/قائمة…)",
    "ادخال": "ادخال(رسالة؟) — قراءة سطر من المستخدم",
    "مدى": "مدى(نهاية) / مدى(بداية، نهاية) — قائمة أرقام",
    "اجلب_رابط": "اجلب_رابط(رابط) — جلب محتوى رابط كنص",
    "احفظ": "احفظ(مفتاح، قيمة) — حفظ دائم على الجهاز",
    "اقرا": "اقرا(مفتاح، افتراضي؟) — قراءة قيمة محفوظة",
    "تفاعلي": "تفاعلي(قيمة) — حامل حالة تفاعلية (قيمة_الحالة/عين_الحالة)",
    "عداد_حالة": "عداد_حالة(0) — حالة عدّاد (زود_الحالة)",
    "قيمة_الحالة": "قيمة_الحالة(حالة) — قراءة الحالة (بتسجل اعتماد المنطقة)",
    "عين_الحالة": "عين_الحالة(حالة، قيمة) — تغيير الحالة وإعادة بناء المعتمدين",
    "زود_الحالة": "زود_الحالة(حالة، مقدار؟) — زيادة عدّاد الحالة",
    "منطقة_تفاعلية": "منطقة_تفاعلية(دالة() { ... }) — منطقة بتتبني من الحالة",
    "قائمة_معاد_تدويرها": "قائمة_معاد_تدويرها(عناصر، دالة(عنصر، موضع) { ... })",
    "تنقل_بدون_رجوع": "تنقل_بدون_رجوع(\"صفحة\") — تنقل من غير دفع في مكدس الرجوع",
    "ارجع_لـ": "ارجع_لـ(\"صفحة\") — رجوع لصفحة معينة في المكدس",
    "الصفحة_الحالية": "الصفحة_الحالية() — اسم الصفحة الحالية",
    "عمق_التنقل": "عمق_التنقل() — عدد خطوات مكدس الرجوع",
    "يدعم_ألوان_النظام": "يدعم_ألوان_النظام() — ألوان Material You (Android 12+)",
    "بدل_الوضع_الليلي": "بدل_الوضع_الليلي() — تبديل فاتح/داكن مع الحفظ",
    "الان": "الان() — الوقت الحالي بالملي ثانية",
    "تاريخ": "تاريخ() — التاريخ والوقت الحالي كنص",
    "موقعي": "موقعي(دالة(موقع) {...}) — GPS حقيقي بإذن وقت تشغيل، قاموس ناجح/خط_العرض/خط_الطول/دقة أو فشل بسبب",
    "my_location": "my_location(fn) — real GPS fix via callback dict",
    "تابع_موقعي": "تابع_موقعي(دالة) — تحديثات موقع مستمرة (اوقف_الموقع للإيقاف)",
    "اذن_الموقع": "اذن_الموقع() — \"دقيق\" أو \"تقريبي\" أو \"لا\"",
    "مركز_خريطة": "مركز_خريطة(خريطة، عرض، طول، تكبير؟) — إعادة تمركز الخريطة المدمجة",
    "ترجمة": "ترجمة(\"مفتاح\", {\"اسم\": قيمة}؟) — نص من locales في sahl.json باللغة الحالية",
    "translate": "translate(key, values?) — localized string from sahl.json locales",
    "بدل_اللغة": "بدل_اللغة(\"en\") — تبديل لغة التطبيق واتجاهه مع الحفظ",
    "اللغة_الحالية": "اللغة_الحالية() — كود اللغة الحالية (ar/en)",
    "شجرة_مشروع": "شجرة_مشروع(محرر، دالة(مسار)) — شجرة ملفات المشروع، دوس ملف يفتح في المحرر",
    "اظهر_الاكمال": "اظهر_الاكمال(محرر) — فتح قائمة إكمال الكلمات والدوال",
    "تشخيص_المحرر": "تشخيص_المحرر(محرر) — ملخص مشاكل الكود (أقواس/نصوص/تكرار)",
    "حالة_جيت": "حالة_جيت() — فرع جيت والملفات المتغيرة من آخر لقطة",
    "صدر_لبناء_جيت_هاب": "صدر_لبناء_جيت_هاب(محرر، اسم) — حفظ المشروع zip مع workflow لبناء APK على GitHub Actions",
    "تبويب_ترمينال_جديد": "تبويب_ترمينال_جديد(ترمينال) — فتح تبويب شل جديد",
}


def diagnose_source(source, filename=None):
    """تشخيص مصدر سهل للمحررات: [{line, severity, message, code}].

    line يبدأ من 1. أخطاء التحليل/الدلالة severity=error،
    وملاحظات lint severity=warning/info. الرسائل عربية كما هي
    من المحلل والفحص الدلالي.
    """
    from .errors import SahlError
    from .lexer import tokenize
    from .parser import Parser
    diags = []
    try:
        stmts = Parser(tokenize(source)).parse()
    except SahlError as e:
        return [{"line": e.line or 1, "severity": "error",
                 "message": e.msg, "code": "parse"}]
    try:
        from .semantic import analyze
        for err in analyze(stmts):
            diags.append({"line": err.line or 1, "severity": "error",
                          "message": err.msg, "code": "semantic"})
    except Exception:
        pass  # التشخيص مايقعش أبداً بسبب فحص إضافي
    for issue in lint_source(source, filename=filename):
        if issue.severity == "error" and diags:
            continue  # قوس ناقص اتقال خلاص من المحلل/الدلالة
        diags.append({"line": issue.line, "severity": issue.severity,
                      "message": issue.message, "code": issue.code})
    return sorted(diags, key=lambda d: (d["line"], d["severity"] != "error"))


_SYMBOL_KINDS = {"fun": "function", "class": "class", "let": "variable",
                 "app": "app", "page": "page"}


def document_symbols(source):
    """رموز المستند: [{name, kind, line, detail}] (line من 1).

    من AST لو المصدر سليم؛ ولو فيه خطأ تحليل بيرجع لبحث نصي
    بسيط عشان المحرر يفضل عارض الرموز أثناء الكتابة.
    """
    from .errors import SahlError
    from .lexer import tokenize
    from .parser import Parser
    try:
        stmts = Parser(tokenize(source)).parse()
    except SahlError:
        return _symbols_fallback(source)
    out = []

    def name_of(stmt):
        if stmt[0] in ("app", "page"):
            node = stmt[1]
            return node[1] if isinstance(node, tuple) and len(node) > 1 \
                else str(node)
        return stmt[1] if len(stmt) > 1 else ""

    def detail_of(stmt):
        if stmt[0] == "fun":
            return f"دالة {stmt[1]}({', '.join(stmt[2])})"
        if stmt[0] == "class":
            try:
                from .ast_utils import stmt_extras
                kind = stmt_extras(stmt).get("kind", "class")
            except Exception:
                kind = "class"
            return {"class": "صنف", "interface": "واجهة", "enum": "تعداد",
                    "data": "صنف_بيانات"}.get(kind, "صنف") + f" {stmt[1]}"
        return {"let": "متغير", "app": "تطبيق", "page": "صفحة"}.get(
            stmt[0], stmt[0]) + f" {name_of(stmt)}"

    def visit(block, depth=0):
        for stmt in block or []:
            if not isinstance(stmt, tuple) or not stmt:
                continue
            kind = stmt[0]
            if kind in _SYMBOL_KINDS and depth <= 2:
                from .ast_utils import stmt_line
                out.append({"name": str(name_of(stmt)),
                            "kind": _SYMBOL_KINDS[kind],
                            "line": stmt_line(stmt) or 1,
                            "detail": detail_of(stmt)})
            # النزول جوه التطبيق/الصفحة/الصنف بس (مش كل كتلة)
            if kind in ("app", "page", "class") and depth < 2:
                for part in stmt[1:]:
                    if isinstance(part, list) and part and \
                            isinstance(part[0], tuple):
                        visit(part, depth + 1)

    visit(stmts)
    return out


_SYMBOL_FALLBACK_RE = re.compile(
    r"^\s*(دالة|fun|function|صنف|class|واجهة|تعداد|متغير|ثابت|let|var|const"
    r"|صفحة|page)\s+([^\s({:،,]+)")


def _symbols_fallback(source):
    kinds = {"دالة": "function", "fun": "function", "function": "function",
             "صنف": "class", "class": "class", "واجهة": "class",
             "تعداد": "class", "صفحة": "page", "page": "page"}
    out = []
    for lineno, raw in enumerate(source.split("\n"), 1):
        m = _SYMBOL_FALLBACK_RE.match(raw)
        if m:
            out.append({"name": m.group(2).strip("\"'"),
                        "kind": kinds.get(m.group(1), "variable"),
                        "line": lineno,
                        "detail": f"{m.group(1)} {m.group(2)}"})
    return out


def builtin_names():
    """أسماء الدوال المدمجة (عربي وإنجليزي) — من المفسر نفسه عشان
    تشمل واجهة 1.0 التفاعلية (تفاعلي/منطقة_تفاعلية/تنقل...) مش بس
    builtins.py."""
    import io as _io
    from .interpreter import Interpreter
    interp = Interpreter(out=_io.StringIO())
    return sorted(name for name, value in interp.globals.vars.items()
                  if isinstance(value, tuple) and value
                  and value[0] == "builtin")


def completion_items(source=""):
    """عناصر إكمال للمحرر: كلمات محجوزة + مدمجات + مكتبات + رموز الملف.

    [{label, kind, detail, documentation}] — kind بصيغة LSP-ish
    (keyword/function/module/variable/class).
    """
    from .keywords import KEYWORDS
    from .stdlib_registry import (FUNCTION_DOCS, MODULE_DOCS,
                                  STDLIB_MODULES, make_modules)
    items, seen = [], set()

    def add(label, kind, detail="", documentation=""):
        if label and label not in seen:
            seen.add(label)
            items.append({"label": label, "kind": kind, "detail": detail,
                          "documentation": documentation})

    for word in sorted(KEYWORDS):
        add(word, "keyword", "كلمة محجوزة", KEYWORD_DOCS.get(word, ""))
    for name in builtin_names():
        add(name, "function", "دالة مدمجة", BUILTIN_DOCS.get(name, ""))
    for mod in STDLIB_MODULES:
        add(mod, "module", "مكتبة قياسية (استورد " + mod + ")",
            MODULE_DOCS.get(mod, ""))
    for mod, fns in make_modules().items():
        for name in sorted(fns):
            add(name, "function", f"مكتبة {mod}",
                FUNCTION_DOCS.get(name, ""))
    for sym in document_symbols(source) if source else []:
        add(sym["name"], sym["kind"] if sym["kind"] in
            ("function", "class", "variable") else "variable",
            sym["detail"], f"معرف في سطر {sym['line']}")
    return items


def hover_doc(word, source=""):
    """توثيق مختصر لكلمة (كلمة محجوزة/مدمجة/مكتبة/رمز في الملف) أو None."""
    if not word:
        return None
    from .stdlib_registry import FUNCTION_DOCS, MODULE_DOCS, make_modules
    if word in KEYWORD_DOCS:
        return KEYWORD_DOCS[word]
    if word in BUILTIN_DOCS:
        return BUILTIN_DOCS[word]
    if word in FUNCTION_DOCS:
        return FUNCTION_DOCS[word]
    if word in MODULE_DOCS:
        return f"مكتبة «{word}» — {MODULE_DOCS[word]}\nاستخدمها: استورد {word}"
    for mod, fns in make_modules().items():
        if word in fns:
            return f"دالة من مكتبة «{mod}» (استورد {mod} الأول)"
    if word in builtin_names():
        return "دالة مدمجة في سهل"
    for sym in document_symbols(source) if source else []:
        if sym["name"] == word:
            return f"{sym['detail']} — معرف في سطر {sym['line']}"
    return None
