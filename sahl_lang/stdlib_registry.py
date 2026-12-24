"""سجل المكتبة القياسية: رياضيات/نصوص/قوائم/وقت/تصميم/محادثة
+ (1.0) جيسون/تعبيرات/تشفير/شبكة ووقت أغنى. بتتفعل بـ «استورد».

كل دالة بتاخد (args, line) وبترمي SahlError برسالة عربية واضحة
عند غلط في عدد القيم أو نوعها أو قيمتها — مفيش استثناءات بايثون
بتتسرب للمستخدم في الوحدات الجديدة.
"""
import base64
import binascii
import datetime
import hashlib
import hmac
import json as _json
import math
import random
import re
import secrets
import urllib.parse
import uuid

from .builtins import to_text


def _ai_network():
    # كسول (موجة 19): عميل الذكاء/المقبس مش تمن بدء كل تشغيلة
    from . import ai_network
    return ai_network
from .errors import SahlError
from .stdlib_wave7 import (WAVE7_ALIASES, WAVE7_FUNCTION_DOCS,
                           WAVE7_MODULE_DOCS, WAVE7_MODULES,
                           make_wave7_modules)
from .stdlib_wave8 import (WAVE8_ALIASES, WAVE8_FUNCTION_DOCS,
                           WAVE8_MODULE_DOCS, WAVE8_MODULES, is_result,
                           make_result, make_wave8_modules)

MODULE_ALIASES = {"math": "رياضيات", "strings": "نصوص",
                  "lists": "قوائم", "time": "وقت",
                  "design": "تصميم", "chat": "محادثة",
                  "json": "جيسون", "regex": "تعبيرات",
                  "crypto": "تشفير", "http": "شبكة",
                  "network": "شبكة", "datetime": "وقت", "date": "وقت",
                  "ai": "ذكاء_اصطناعي", "ذكاء": "ذكاء_اصطناعي",
                  **WAVE7_ALIASES, **WAVE8_ALIASES}
STDLIB_MODULES = ("رياضيات", "نصوص", "قوائم", "وقت", "تصميم", "محادثة",
                  "جيسون", "تعبيرات", "تشفير", "شبكة", "ذكاء_اصطناعي",
                  *WAVE7_MODULES, *WAVE8_MODULES)
# موجة BP: وحدات «المقدمة» — أسماؤها كلها متاحة من غير
# «استورد» في المترجم (جداول BUILTINS/STD_ARITY/موجات
# codegen بتربطها بـSahlRT/SahlStd/SahlAI على طول) فالمفسر
# بيحملها من البداية بنفس الشكل، وإلا البرنامج يشتغل APK
# ويقع في المفسر (فجوة تفاضلية من BD/BL: 216 اسم من 315
# كانوا ناقصين). تشديد المترجم بدل كده كان هيكسر مئات
# البرامج القائمة اللي بتستخدم الأسماء من غير استيراد.
# «استورد» بيضل صالح وموثق كأسلوب واضح، بس مش شرط تشغيل.
# اختبار BP بيحرس إن كل اسم وحدة موجود في جداول المترجم
# وفي globals المفسر عشان مايحصلش انحراف لما تتضاف أسماء.
PRELUDE_MODULES = STDLIB_MODULES


def canonical_module(name):
    return MODULE_ALIASES.get(name, name)


def is_stdlib_module(name):
    return canonical_module(name) in STDLIB_MODULES


def _sahl_equal(a, b):
    """مساواة سهل (صح != 1) لقوائم المكتبة — بايثون بتساويهم."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(
            _sahl_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return len(a) == len(b) and all(
            k in b and _sahl_equal(v, b[k]) for k, v in a.items())
    from .builtins import SahlSet
    if isinstance(a, SahlSet) and isinstance(b, SahlSet):
        return len(a.items) == len(b.items) and all(
            any(_sahl_equal(x, y) for y in b.items) for x in a.items)
    return a == b


def _list_items(args, name, line):
    _need(args, 1, 2, name, line)
    if not isinstance(args[0], (list, str)):
        raise SahlError(f"الدالة «{name}» بتاخد قائمة، جالها "
                        f"{type(args[0]).__name__}", line)
    return list(args[0])


def _list_sum(args, name, line):
    # زي SahlRT.sum في APK وزي صح + 1 في اللغة: المنطقي بيتحسب
    # 1/0، وغير الأرقام خطأ عربي (مش تسرب TypeError)
    total = 0
    for item in _list_items(args, name, line):
        if not isinstance(item, (int, float)):
            raise SahlError(f"«{name}» بيجمع أرقام بس", line)
        total += item
    return total


def _sort_key(value):
    # نفس مفتاح المفسر بالضبط: NaN آخر الأرقام زي
    # Double.compare في Java (موجة CC)
    if isinstance(value, bool):
        return (2, 0, int(value))
    if isinstance(value, (int, float)):
        if isinstance(value, float) and math.isnan(value):
            return (0, 1, 0)
        return (0, 0, value)
    return (1, 0, to_text(value))


_MAX_TEXT = 10_000_000  # نفس سقف المفسر/Java (موجة CH)


def _replace_text(args, line):
    _need(args, 3, 3, "استبدل", line)
    s, old, new = (to_text(args[0]), to_text(args[1]),
                   to_text(args[2]))
    hits = s.count(old) if old else len(s) + 1
    if len(s) + hits * (len(new) - len(old)) > _MAX_TEXT:
        raise SahlError(
            "النص الناتج كبير قوي (أكتر من 10 مليون حرف)", line)
    return s.replace(old, new)


def _split_text(args, line):
    _need(args, 1, 2, "قسم", line)
    if len(args) == 1:
        return to_text(args[0]).split()
    sep = to_text(args[1])
    if sep == "":
        raise SahlError("«قسم» الفاصل ماينفعش يكون نص فاضي — "
                        "قسم(نص) من غير فاصل بتقسم على المسافات", line)
    return to_text(args[0]).split(sep)


def _chat_title(value):
    s = " ".join(to_text(value).split())
    return s[:42].rstrip() + "…" if len(s) > 42 else s


# ---------------- مساعدات تحقق (الوحدات الجديدة) ----------------

def _need(args, lo, hi, name, line):
    if not lo <= len(args) <= hi:
        want = str(lo) if lo == hi else f"من {lo} لـ {hi}"
        raise SahlError(f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                        line)


def _text(args, i, name, line):
    if not isinstance(args[i], str):
        raise SahlError(f"الدالة «{name}» مستنية نص في القيمة رقم {i + 1}، "
                        f"جالها {type(args[i]).__name__}", line)
    return args[i]


def _num(args, i, name, line):
    v = args[i]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SahlError(f"الدالة «{name}» مستنية رقم في القيمة رقم {i + 1}",
                        line)
    return v


def _both(fn, *names):
    """نفس الدالة بأسماء عربي وإنجليزي."""
    return {name: fn for name in names}


# ---------------- جيسون (JSON) ----------------

# موجة CY (أمان/تفاضلي): حدود الجيسون واحدة في المفسر وJava —
# عمق 512، وعدد صحيح 308 رقم بالكتير (أكبر من كده Java بيحوله
# inf بصمت وبايثون بيوقع ValueError إنجليزي من حد التحويل النصي)،
# وNaN/Infinity مش جيسون صالح (Java كان بيرفضهم وبايثون بيقبلهم).
_JSON_MAX_DEPTH = 512
_JSON_MAX_INT_DIGITS = 308


def _json_loads(text):
    depth = 0
    in_str = esc = False
    for c in text:
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c in "[{":
            depth += 1
            if depth > _JSON_MAX_DEPTH:
                raise ValueError("التداخل عميق قوي (أكتر من 512 مستوى)")
        elif c in "]}":
            depth -= 1

    def parse_int(tok):
        if len(tok.lstrip("-")) > _JSON_MAX_INT_DIGITS:
            raise ValueError(
                "رقم صحيح في الجيسون كبير قوي (أكتر من 308 رقم)")
        return int(tok)

    def parse_constant(tok):
        raise ValueError(f"قيمة «{tok}» مش جيسون صالح")

    return _json.loads(text, parse_int=parse_int,
                       parse_constant=parse_constant)


def _json_parse(a, line):
    _need(a, 1, 1, "حلل_جيسون", line)
    text = _text(a, 0, "حلل_جيسون", line)
    try:
        return _json_loads(text)
    except _json.JSONDecodeError as e:
        # من غير تسريب رسالة بايثون الإنجليزية
        raise SahlError(f"نص جيسون غلط عند حرف {e.pos}", line)
    except ValueError as e:
        raise SahlError(f"نص جيسون غلط: {e}", line)
    except RecursionError:
        raise SahlError("نص جيسون غلط: التداخل عميق قوي", line)


def _jsonable(value, line, name, _depth=0):
    if _depth > _JSON_MAX_DEPTH:
        raise SahlError(
            f"الدالة «{name}» التداخل عميق قوي (أكتر من 512 مستوى)",
            line)
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        return [_jsonable(v, line, name, _depth + 1) for v in value]
    from .builtins import SahlSet
    if isinstance(value, SahlSet):
        # طقم -> مصفوفة جيسون بترتيب أول ظهور (زي Java)
        return [_jsonable(v, line, name, _depth + 1)
                for v in value.items]
    if is_result(value):
        # نتيجة بتتسلسل نضيفة: {"ناجح": صح، "القيمة": ...}
        key = "القيمة" if value["ناجح"] else "الخطأ"
        return {"ناجح": value["ناجح"],
                key: _jsonable(value[key], line, name, _depth + 1)}
    if isinstance(value, dict):
        return {to_text(k): _jsonable(v, line, name, _depth + 1)
                for k, v in value.items()
                if not (isinstance(k, str) and k.startswith("__"))}
    if type(value).__name__ == "SahlEnumValue":
        return value.member
    if type(value).__name__ == "SahlInstance":
        # تسلسل تلقائي: حقول النسخة (صنف_بيانات أو صنف عادي) متداخلة
        return {k: _jsonable(v, line, name, _depth + 1)
                for k, v in value.fields.items()}
    raise SahlError(f"الدالة «{name}» مش قادرة تحول القيمة دي لجيسون "
                    f"({type(value).__name__})", line)


def _json_stringify(a, line):
    _need(a, 1, 2, "الى_جيسون", line)
    pretty = bool(a[1]) if len(a) > 1 else False
    try:
        return _json.dumps(_jsonable(a[0], line, "الى_جيسون"),
                           ensure_ascii=False, allow_nan=False,
                           indent=2 if pretty else None,
                           separators=None if pretty else (", ", ": "))
    except ValueError:
        # NaN/Infinity: Java بيرفضهم بنفس الرسالة — مش جيسون صالح
        raise SahlError(
            "الدالة «الى_جيسون» مش قادرة تحول الرقم ده لجيسون", line)


def _json_is(a, line):
    _need(a, 1, 1, "هل_جيسون", line)
    if not isinstance(a[0], str):
        return False
    try:
        _json_loads(a[0])
        return True
    except (ValueError, RecursionError):
        return False


def _json_get(a, line):
    _need(a, 2, 3, "قيمة_جيسون", line)
    path = _text(a, 1, "قيمة_جيسون", line)
    default = a[2] if len(a) > 2 else None
    cur = a[0]
    for part in path.split("."):
        if part == "":
            continue
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.lstrip("-").isdigit() \
                and -len(cur) <= int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return default
    return cur


# ---------------- تعبيرات نمطية (regex) ----------------

def _quantifier_at(pattern, i):
    """(أقصى تكرار, طول) لو فيه مكرر عند i وإلا (0, 0).
    أقصى تكرار 999 يعني بلا حد (* و+ و{m,})."""
    if i >= len(pattern):
        return 0, 0
    c = pattern[i]
    if c in "*+":
        adv = 1
        if i + 1 < len(pattern) and pattern[i + 1] in "?+":
            adv = 2  # كسول/متملك
        return 999, adv
    if c == "?":
        adv = 2 if i + 1 < len(pattern) and pattern[i + 1] in "?+" else 1
        return 1, adv
    if c == "{":
        end = pattern.find("}", i + 1, i + 12)
        if end > i + 1:
            body = pattern[i + 1:end]
            parts = body.split(",")
            if len(parts) <= 2 and all(
                    p.strip().isdigit() or p.strip() == ""
                    for p in parts) and parts[0].strip().isdigit():
                if len(parts) == 1:
                    reps = int(parts[0])
                elif parts[1].strip() == "":
                    reps = 999
                else:
                    reps = int(parts[1])
                adv = end - i + 1
                if end + 1 < len(pattern) and pattern[end + 1] in "?+":
                    adv += 1
                return reps, adv
    return 0, 0


# موجة CY: بدائل متداخلة جوه مجموعة مكررة — (a|a)+ و(a|aa)+
# و([a]|a)+ كانت بتعدي حارس BP وبتجمد على 30 حرف (اتقاس >3ث).
# فرعين غامضين = واحد بادئة التاني، أو فرع حرف واحد بيتداخل مع
# أول حرف في التاني. (a|b)+ و(ab|ac)+ بيعدوا. نفس المنطق Java.
def _branch_atoms(branch):
    atoms, i, n = [], 0, len(branch)
    while i < n:
        c = branch[i]
        if c in "^$":
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            e = branch[i + 1]
            i += 2
            if e in "bBAzZ":
                continue  # صفر عرض
            atoms.append("\\" + e if e in "wdsWDS" or e.isdigit()
                         else e)
        elif c == "[":
            j = i + 1
            if j < n and branch[j] == "^":
                j += 1
            if j < n and branch[j] == "]":
                j += 1
            while j < n and branch[j] != "]":
                if branch[j] == "\\":
                    j += 1
                j += 1
            body = branch[i + 1:j]
            atoms.append(body if len(body) == 1 else "[" + body + "]")
            i = j + 1
        elif c == "(":
            depth, j = 1, i + 1
            while j < n and depth:
                if branch[j] == "\\":
                    j += 1
                elif branch[j] == "(":
                    depth += 1
                elif branch[j] == ")":
                    depth -= 1
                j += 1
            atoms.append(branch[i:j])
            i = j
        elif c == "|":
            i += 1  # ما يوصلش هنا (تقسيم قبلها) — أمان بس
        else:
            atoms.append(c)
            i += 1
        reps, adv = _quantifier_at(branch, i)
        if reps and atoms:
            atoms[-1] += branch[i:i + adv]
            i += adv
    return atoms


def _atom_overlap(x, y):
    if x == y:
        return True
    if x == "." or y == ".":
        return True
    for cls, other in ((x, y), (y, x)):
        if cls == "\\w" and (len(other) == 1
                              and (other.isalnum() or other == "_")
                              or other in ("\\d",)):
            return True
        if cls == "\\d" and len(other) == 1 and other.isdigit():
            return True
        if cls == "\\s" and other in (" ", "\\t", "\\n"):
            return True
        if cls.startswith("[") and cls.endswith("]") \
                and len(other) == 1:
            body = cls[1:-1]
            neg = body.startswith("^")
            if neg:
                body = body[1:]
            inside, k = False, 0
            while k < len(body):
                if k + 2 < len(body) and body[k + 1] == "-":
                    inside = inside or body[k] <= other <= body[k + 2]
                    k += 3
                else:
                    inside = inside or body[k] == other
                    k += 1
            return inside != neg
    return False


def _ambiguous_alternation(text):
    """أي مجموعة بدائل (في أي عمق) جوه نص مجموعة مكررة فيها
    فرعين غامضين؟"""
    # جمع نصوص المجموعات المتداخلة + النص نفسه
    texts, stack, i, n = [text], [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "[":
            i += 1
            if i < n and text[i] == "^":
                i += 1
            if i < n and text[i] == "]":
                i += 1
            while i < n and text[i] != "]":
                if text[i] == "\\":
                    i += 1
                i += 1
            i += 1
            continue
        if c == "(":
            stack.append(i)
        elif c == ")" and stack:
            texts.append(text[stack.pop() + 1:i])
        i += 1
    for t in texts:
        # تقسيم على | في المستوى الأعلى بس
        branches, depth, cur, i, n = [], 0, [], 0, len(t)
        while i < n:
            c = t[i]
            if c == "\\" and i + 1 < n:
                cur.append(t[i:i + 2]); i += 2; continue
            if c == "[":
                j = i + 1
                if j < n and t[j] == "^":
                    j += 1
                if j < n and t[j] == "]":
                    j += 1
                while j < n and t[j] != "]":
                    if t[j] == "\\":
                        j += 1
                    j += 1
                cur.append(t[i:j + 1]); i = j + 1; continue
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            if c == "|" and depth == 0:
                branches.append("".join(cur)); cur = []
            else:
                cur.append(c)
            i += 1
        branches.append("".join(cur))
        if len(branches) < 2:
            continue
        # شيل بادئات المجموعات (?: (?i: (?P<اسم> من أول فرع
        b0 = branches[0]
        if b0.startswith("?"):
            if b0.startswith("?P<") and ">" in b0:
                branches[0] = b0[b0.index(">") + 1:]
            elif ":" in b0[:6]:
                branches[0] = b0[b0.index(":") + 1:]
            elif b0[1:2] in ("=", "!"):
                branches[0] = b0[2:]
        atomized = [_branch_atoms(b) for b in branches]
        for x in range(len(atomized)):
            for y in range(x + 1, len(atomized)):
                a, b = atomized[x], atomized[y]
                if not a or not b:
                    continue
                short, long = (a, b) if len(a) <= len(b) else (b, a)
                if len(a) == len(b) == 1 and _atom_overlap(a[0], b[0]):
                    return True
                if len(short) < len(long) and \
                        (long[:len(short)] == short
                         or (len(short) == 1
                             and _atom_overlap(short[0], long[0]))):
                    return True
    return False


def _catastrophic_pattern(pattern):
    """موجة BP (أمان): مجموعة مكررة جواها مكرر — (a+)+ وأخواتها
    — بتعمل تراجع أسي (ReDoS) بيجمد المفسر والـAPK على نص
    قصير (اتقاس: 40 حرف علق أكتر من 60 ثانية). مفيش مهلة
    آمنة في re بايثون ولا java.util.regex، فالنمط بيترفض
    قبل التشغيل برسالة عربية. نفس الخوارزمية في SahlStd.java.
    موجة CY: البدائل المتداخلة (a|a)+/(a|aa)+ بقت مرفوضة كمان.
    .*.* متجاورة لسه ممكنة (متعدد حدود مش أسي) — حد موثق."""
    stack = [[False, 0]]  # لكل مجموعة: [جواها مكرر؟, بداية المحتوى]
    i, n = 0, len(pattern)
    while i < n:
        c = pattern[i]
        if c == "\\":
            i += 2
            continue
        if c == "[":
            i += 1
            if i < n and pattern[i] == "^":
                i += 1
            if i < n and pattern[i] == "]":
                i += 1
            while i < n and pattern[i] != "]":
                if pattern[i] == "\\":
                    i += 1
                i += 1
            i += 1
            continue
        if c == "(":
            stack.append([False, i + 1])
            i += 1
            if pattern.startswith("?", i):
                # بادئات مجموعات (?: (?= (?P<اسم> (?#تعليق) (?i) —
                # الـ? هنا مش مكرر
                if pattern.startswith("?#", i):
                    end = pattern.find(")", i)
                    i = n if end < 0 else end  # القوس بيقفل تحت
                elif pattern.startswith("?P<", i):
                    end = pattern.find(">", i)
                    i = n if end < 0 else end + 1
                elif pattern.startswith("?<", i) and \
                        i + 2 < n and pattern[i + 2] in "=!":
                    i += 3
                elif pattern.startswith("?<", i):
                    end = pattern.find(">", i)
                    i = n if end < 0 else end + 1
                else:
                    # موجة CY: (?: (?= (?! (?i: — القديم كان بياكل
                    # محتوى (?:a+)+ كله كأنه أعلام فبيعدي الحارس
                    i += 1
                    while i < n and pattern[i] in "aiLmsux-":
                        i += 1
                    if i < n and pattern[i] in ":=!>" :
                        i += 1
                stack[-1][1] = i
            continue
        if c == ")":
            frame = stack.pop() if len(stack) > 1 else [False, 0]
            inner = frame[0]
            reps, adv = _quantifier_at(pattern, i + 1)
            if reps > 1 and (inner or _ambiguous_alternation(
                    pattern[frame[1]:i])):
                return True
            if inner or reps:
                stack[-1][0] = True
            i += 1 + adv
            continue
        reps, adv = _quantifier_at(pattern, i)
        if reps:
            stack[-1][0] = True
            i += adv
            continue
        i += 1
    return False


def _compile(a, i, name, line):
    pattern = _text(a, i, name, line)
    if _catastrophic_pattern(pattern):
        raise SahlError(
            f"النمط «{pattern}» فيه مجموعة مكررة جواها تكرار أو "
            f"بدائل متداخلة (زي (a+)+ أو (a|aa)+) — ده بيجمد "
            f"البرنامج على نصوص معينة (ReDoS) فمرفوض للأمان؛ "
            f"بسط النمط لمكرر واحد", line)
    try:
        return re.compile(pattern)
    except re.error as e:
        raise SahlError(f"نمط تعبيري غلط «{pattern}»: {e}", line)


def _match_dict(m):
    if m is None:
        return None
    return {"النص": m.group(0), "text": m.group(0),
            "البداية": m.start(), "start": m.start(),
            "النهاية": m.end(), "end": m.end(),
            "المجموعات": list(m.groups()), "groups": list(m.groups())}


def _re_search(a, line):
    _need(a, 2, 2, "ابحث_بنمط", line)
    return _match_dict(_compile(a, 0, "ابحث_بنمط", line)
                       .search(_text(a, 1, "ابحث_بنمط", line)))


def _re_match(a, line):
    _need(a, 2, 2, "طابق_نمط", line)
    return _compile(a, 0, "طابق_نمط", line).fullmatch(
        _text(a, 1, "طابق_نمط", line)) is not None


def _re_findall(a, line):
    _need(a, 2, 2, "كل_المطابقات", line)
    found = _compile(a, 0, "كل_المطابقات", line).findall(
        _text(a, 1, "كل_المطابقات", line))
    return [list(x) if isinstance(x, tuple) else x for x in found]


def _re_replace(a, line):
    _need(a, 3, 4, "استبدل_بنمط", line)
    count = int(_num(a, 3, "استبدل_بنمط", line)) if len(a) > 3 else 0
    if count < 0:
        raise SahlError("الدالة «استبدل_بنمط» عدد الاستبدالات مايكونش سالب",
                        line)
    return _compile(a, 0, "استبدل_بنمط", line).sub(
        _text(a, 2, "استبدل_بنمط", line),
        _text(a, 1, "استبدل_بنمط", line), count=count)


def _re_split(a, line):
    _need(a, 2, 2, "قسم_بنمط", line)
    return _compile(a, 0, "قسم_بنمط", line).split(
        _text(a, 1, "قسم_بنمط", line))


# ---------------- تشفير وبصمات (crypto) ----------------

_HASH_ALGOS = ("sha256", "sha512", "sha1", "md5")


def _hash(a, line):
    # بصمة(عنوان، دالة) / بصمة() = بصمة حيوية (wave4)؛
    # بصمة(نص، خوارزمية?) = هاش تشفير — الدلالة القديمة محفوظة.
    # المفسر مفيهوش بصمة جهاز: الدالة بتستلم (غلط، سبب) بصراحة.
    _fn = a[-1] if a else None
    if not a or type(_fn).__name__ == "SahlFunction" or \
            (isinstance(_fn, tuple) and _fn and _fn[0] == "builtin"):
        if _fn is not None and (type(_fn).__name__ == "SahlFunction" or
                                isinstance(_fn, tuple)):
            return ("__sahl_call__", _fn,
                    [False, "البصمة الحيوية بتشتغل في الـAPK بس "
                            "(المفسر مفيهوش بصمة جهاز)"], line)
        return False
    _need(a, 1, 2, "بصمة", line)
    text = _text(a, 0, "بصمة", line)
    algo = _text(a, 1, "بصمة", line).lower() if len(a) > 1 else "sha256"
    if algo not in _HASH_ALGOS:
        raise SahlError(f"خوارزمية بصمة مش مدعومة «{algo}» — "
                        f"المتاح: {'، '.join(_HASH_ALGOS)}", line)
    return hashlib.new(algo, text.encode("utf-8")).hexdigest()


def _hmac(a, line):
    _need(a, 2, 2, "توقيع", line)
    key = _text(a, 0, "توقيع", line).encode("utf-8")
    msg = _text(a, 1, "توقيع", line).encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def _hash_equals(a, line):
    _need(a, 2, 2, "قارن_بصمة", line)
    # compare_digest على str غير ASCII بيرمي TypeError إنجليزي
    return hmac.compare_digest(
        _text(a, 0, "قارن_بصمة", line).encode("utf-8"),
        _text(a, 1, "قارن_بصمة", line).encode("utf-8"))


def _b64_encode(a, line):
    _need(a, 1, 1, "الى_اساس64", line)
    return base64.b64encode(
        _text(a, 0, "الى_اساس64", line).encode("utf-8")).decode("ascii")


def _b64_decode(a, line):
    _need(a, 1, 1, "من_اساس64", line)
    text = _text(a, 0, "من_اساس64", line)
    try:
        return base64.b64decode(text, validate=True).decode("utf-8")
    except (binascii.Error, ValueError, UnicodeDecodeError):
        raise SahlError("نص أساس64 (base64) غلط ومش قابل للفك", line)


def _random_token(a, line):
    _need(a, 0, 1, "رمز_عشوائي", line)
    raw = _num(a, 0, "رمز_عشوائي", line) if a else 16
    if isinstance(raw, float) and not math.isfinite(raw):
        raise SahlError("الدالة «رمز_عشوائي» الطول لازم يكون من 1 لـ 512",
                        line)
    n = int(raw)
    if not 1 <= n <= 512:
        raise SahlError("الدالة «رمز_عشوائي» الطول لازم يكون من 1 لـ 512",
                        line)
    return secrets.token_hex(n)


def _uuid(a, line):
    _need(a, 0, 0, "معرف_فريد", line)
    return str(uuid.uuid4())


# ---------------- وقت أغنى ----------------

def _now():
    return datetime.datetime.now()


def _timestamp(a, line):
    _need(a, 0, 0, "طابع_زمني", line)
    return int(_now().timestamp())


def _from_timestamp(a, line):
    _need(a, 1, 1, "تاريخ_من_طابع", line)
    ts = _num(a, 0, "تاريخ_من_طابع", line)
    try:
        dt = datetime.datetime.fromtimestamp(ts)
    except (OverflowError, OSError, ValueError):
        raise SahlError(f"طابع زمني بره النطاق المعقول: {ts}", line)
    return {"سنة": dt.year, "شهر": dt.month, "يوم": dt.day,
            "ساعة": dt.hour, "دقيقة": dt.minute, "ثانية": dt.second,
            "يوم_الاسبوع": dt.weekday(),  # 0 = الاثنين (اتفاق بايثون)
            "year": dt.year, "month": dt.month, "day": dt.day,
            "hour": dt.hour, "minute": dt.minute, "second": dt.second}


def _format_timestamp(a, line):
    _need(a, 1, 2, "نسق_طابع", line)
    ts = _num(a, 0, "نسق_طابع", line)
    fmt = _text(a, 1, "نسق_طابع", line) if len(a) > 1 else "%Y-%m-%d %H:%M:%S"
    try:
        return datetime.datetime.fromtimestamp(ts).strftime(fmt)
    except (OverflowError, OSError, ValueError):
        raise SahlError(f"طابع زمني بره النطاق المعقول: {ts}", line)


def _parse_date(a, line):
    _need(a, 1, 2, "حلل_تاريخ", line)
    text = _text(a, 0, "حلل_تاريخ", line).strip()
    fmts = [_text(a, 1, "حلل_تاريخ", line)] if len(a) > 1 else [
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
        "%d/%m/%Y", "%d-%m-%Y"]
    for fmt in fmts:
        try:
            dt = datetime.datetime.strptime(text, fmt)
            return int(dt.timestamp())
        except ValueError:
            continue
    raise SahlError(f"مش قادر أحلل التاريخ «{text}» — جرب صيغة "
                    f"2026-12-23 أو 2026-12-23 10:30", line)


def _add_to_timestamp(a, line, seconds_per, name):
    _need(a, 2, 2, name, line)
    return int(_num(a, 0, name, line)
               + _num(a, 1, name, line) * seconds_per)


def _timestamp_diff(a, line):
    _need(a, 2, 2, "فرق_طابعين", line)
    return int(_num(a, 0, "فرق_طابعين", line)
               - _num(a, 1, "فرق_طابعين", line))


# ---------------- شبكة (HTTP helpers) ----------------

def _url_encode(a, line):
    _need(a, 1, 1, "شفر_رابط", line)
    return urllib.parse.quote(_text(a, 0, "شفر_رابط", line), safe="")


def _url_decode(a, line):
    _need(a, 1, 1, "فك_رابط", line)
    return urllib.parse.unquote(_text(a, 0, "فك_رابط", line))


def _parse_url(a, line):
    _need(a, 1, 1, "حلل_رابط", line)
    url = _text(a, 0, "حلل_رابط", line)
    parts = urllib.parse.urlparse(url)
    if not parts.scheme or not parts.netloc:
        raise SahlError(f"رابط غلط «{url}» — لازم يبدأ بـ https:// أو http://",
                        line)
    query = {k: v[0] if len(v) == 1 else v
             for k, v in urllib.parse.parse_qs(parts.query).items()}
    return {"المخطط": parts.scheme, "scheme": parts.scheme,
            "المضيف": parts.hostname or "", "host": parts.hostname or "",
            "المنفذ": parts.port, "port": parts.port,
            "المسار": parts.path, "path": parts.path,
            "الاستعلام": query, "query": query,
            "الجزء": parts.fragment, "fragment": parts.fragment}


def _query_string(a, line):
    _need(a, 1, 1, "سلسلة_استعلام", line)
    if not isinstance(a[0], dict):
        raise SahlError("الدالة «سلسلة_استعلام» مستنية قاموس معاملات", line)
    return urllib.parse.urlencode(
        {to_text(k): to_text(v) for k, v in a[0].items()})


def _build_url(a, line):
    _need(a, 1, 2, "ابن_رابط", line)
    base = _text(a, 0, "ابن_رابط", line)
    if not urllib.parse.urlparse(base).scheme:
        raise SahlError(f"رابط أساسي غلط «{base}» — لازم يبدأ بـ https://",
                        line)
    if len(a) > 1 and a[1]:
        qs = _query_string([a[1]], line)
        base += ("&" if "?" in base else "?") + qs
    return base


def _http_request(a, line):
    """طلب_ويب(طريقة، رابط، جسم؟، ترويسات؟) -> قاموس حالة/نص/ترويسات.

    أخطاء HTTP (404/500...) بترجع في القاموس مش بترمي؛ اللي بيرمي
    هو فشل الاتصال نفسه أو رابط/طريقة غلط.
    """
    _need(a, 2, 4, "طلب_ويب", line)
    method = _text(a, 0, "طلب_ويب", line).upper()
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"):
        raise SahlError(f"طريقة HTTP مش مدعومة «{method}»", line)
    url = _text(a, 1, "طلب_ويب", line)
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        raise SahlError(f"رابط غلط «{url}» — لازم http:// أو https://", line)
    body = a[2] if len(a) > 2 else None
    headers = {"User-Agent": "Sahl/1.0"}
    if len(a) > 3 and a[3] is not None:
        if not isinstance(a[3], dict):
            raise SahlError("الدالة «طلب_ويب» الترويسات لازم تكون قاموس",
                            line)
        headers.update({to_text(k): to_text(v) for k, v in a[3].items()})
    data = None
    if body is not None:
        if isinstance(body, (dict, list)):
            try:
                data = _json.dumps(_jsonable(body, line, "طلب_ويب"),
                                   ensure_ascii=False,
                                   allow_nan=False).encode("utf-8")
            except ValueError:
                raise SahlError(
                    "الدالة «طلب_ويب» مش قادرة تحول الرقم ده لجيسون",
                    line)
            headers.setdefault("Content-Type", "application/json")
        else:
            data = to_text(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            status, raw, resp_headers = resp.status, resp.read(), resp.headers
    except urllib.error.HTTPError as e:
        status, raw, resp_headers = e.code, e.read(), e.headers
    except (urllib.error.URLError, OSError) as e:
        raise SahlError(f"مش قادر أوصل للرابط «{url}»: {e}", line)
    text = raw.decode("utf-8", "replace")
    return {"الحالة": status, "status": status,
            "النص": text, "body": text,
            "ناجح": 200 <= status < 300, "ok": 200 <= status < 300,
            "الترويسات": dict(resp_headers.items()) if resp_headers else {},
            "headers": dict(resp_headers.items()) if resp_headers else {}}


def _http_get_json(a, line):
    _need(a, 1, 2, "اجلب_جيسون", line)
    resp = _http_request(["GET", a[0], None] + ([a[1]] if len(a) > 1 else []),
                         line)
    if not resp["ok"]:
        raise SahlError(f"طلب الجيسون فشل بحالة {resp['status']}", line)
    return _json_parse([resp["body"]], line)


def _http_post_json(a, line):
    _need(a, 2, 3, "ارسل_جيسون", line)
    resp = _http_request(["POST", a[0], a[1]]
                         + ([a[2]] if len(a) > 2 else []), line)
    if not resp["ok"]:
        raise SahlError(f"إرسال الجيسون فشل بحالة {resp['status']}", line)
    return _json_parse([resp["body"]], line) if resp["body"].strip() else None


# ---------------- توثيق مختصر (LSP hover/completion) ----------------

MODULE_DOCS = {
    "رياضيات": "مكتبة الرياضيات: جذر، قوة، جيب/جيب_تمام/ظل، "
                "لوغاريتم، اسي، وتر، عشوائي، ثابتا باي/أويلر…",
    "نصوص": "مكتبة النصوص: قسم، وصل، كبير، صغير، استبدل…",
    "قوائم": "مكتبة القوائم: رتب، اعكس، مجموع، متوسط…",
    "وقت": "مكتبة الوقت والتاريخ: الان، تاريخ، طابع_زمني، حلل_تاريخ…",
    "تصميم": "توكنات التصميم الهادي: مسافة_تصميم، حجم_خط، لون_هادي",
    "محادثة": "أدوات المحادثة: عنوان_محادثة، كلمات_مفتاحية",
    "جيسون": "JSON: حلل_جيسون، الى_جيسون، هل_جيسون، قيمة_جيسون",
    "تعبيرات": "تعبيرات نمطية (regex): ابحث_بنمط، طابق_نمط، كل_المطابقات…",
    "تشفير": "بصمات وتوقيع: بصمة، توقيع، الى_اساس64، رمز_عشوائي، معرف_فريد",
    "شبكة": "HTTP: طلب_ويب، اجلب_جيسون، ارسل_جيسون، حلل_رابط، ابن_رابط…",
    "ذكاء_اصطناعي": "عميل OpenAI-compatible: اعداد_ذكاء، محادثة_ذكاء، "
                    "محادثة_ذكاء_متدفقة، أداة_ذكاء + محادثة_ذكاء_بأدوات، "
                    "تضمين_ذكاء، نماذج_ذكاء، تقدير_رموز/قص_محادثة "
                    "(المفتاح من تخزين آمن/بيئة بس)",
}

FUNCTION_DOCS = {
    "جيب": "جيب(راديان) — جيب الزاوية sin (بالراديان، حول_لراديان للدرجات)",
    "جيب_تمام": "جيب_تمام(راديان) — جيب تمام الزاوية cos",
    "ظل": "ظل(راديان) — ظل الزاوية tan",
    "قوس_جيب": "قوس_جيب(قيمة -1..1) — الزاوية بالراديان asin",
    "قوس_جيب_تمام": "قوس_جيب_تمام(قيمة -1..1) — الزاوية بالراديان acos",
    "قوس_ظل": "قوس_ظل(قيمة) — الزاوية بالراديان atan",
    "قوس_ظل2": "قوس_ظل2(ص، س) — زاوية النقطة (س، ص) بالراديان atan2",
    "جيب_زائدي": "جيب_زائدي(قيمة) — sinh",
    "جيب_تمام_زائدي": "جيب_تمام_زائدي(قيمة) — cosh",
    "ظل_زائدي": "ظل_زائدي(قيمة) — tanh",
    "لوغاريتم": "لوغاريتم(قيمة، أساس؟) — طبيعي ln، أو بأساس: لوغاريتم(8، 2) = 3",
    "لوغاريتم10": "لوغاريتم10(قيمة) — لوغاريتم عشري log10",
    "لوغاريتم2": "لوغاريتم2(قيمة) — لوغاريتم ثنائي log2",
    "اسي": "اسي(قيمة) — الأس الطبيعي e^قيمة (أسي نفسها)",
    "جذر_تكعيبي": "جذر_تكعيبي(قيمة) — يقبل السالب: جذر_تكعيبي(-8) = -2",
    "وتر": "وتر(أ، ب) — طول الوتر sqrt(أ²+ب²) من غير فيض وسيط",
    "حول_لدرجات": "حول_لدرجات(راديان) — تحويل لدرجات",
    "حول_لراديان": "حول_لراديان(درجات) — تحويل لراديان",
    "حلل_جيسون": "حلل_جيسون(نص) — يحول نص JSON لقيمة سهل (قاموس/قائمة/…)",
    "json_parse": "json_parse(text) — parse JSON text into a Sahl value",
    "الى_جيسون": "الى_جيسون(قيمة، جميل؟) — يحول قيمة سهل لنص JSON",
    "json_stringify": "json_stringify(value, pretty?) — value to JSON text",
    "هل_جيسون": "هل_جيسون(نص) — صح لو النص JSON سليم",
    "قيمة_جيسون": "قيمة_جيسون(قيمة، \"أ.ب.0\"، افتراضي؟) — قيمة بمسار نقطي",
    "ابحث_بنمط": "ابحث_بنمط(نمط، نص) — أول مطابقة كقاموس أو فاضي",
    "طابق_نمط": "طابق_نمط(نمط، نص) — صح لو النص كله بيطابق النمط",
    "كل_المطابقات": "كل_المطابقات(نمط، نص) — قائمة كل المطابقات",
    "استبدل_بنمط": "استبدل_بنمط(نمط، نص، بديل، عدد؟) — استبدال بالنمط",
    "قسم_بنمط": "قسم_بنمط(نمط، نص) — تقسيم النص بالنمط",
    "بصمة": "بصمة(نص، خوارزمية؟) — بصمة sha256 (أو sha512/sha1/md5) كنص سداسي",
    "hash_text": "hash_text(text, algo?) — hex digest, sha256 by default",
    "توقيع": "توقيع(مفتاح، نص) — توقيع HMAC-SHA256 سداسي",
    "قارن_بصمة": "قارن_بصمة(أ، ب) — مقارنة آمنة زمنياً لبصمتين",
    "الى_اساس64": "الى_اساس64(نص) — ترميز base64",
    "من_اساس64": "من_اساس64(نص) — فك base64",
    "رمز_عشوائي": "رمز_عشوائي(بايتات؟) — رمز عشوائي آمن سداسي",
    "معرف_فريد": "معرف_فريد() — UUID4 كنص",
    "طابع_زمني": "طابع_زمني() — ثواني من 1970 لدلوقتي",
    "تاريخ_من_طابع": "تاريخ_من_طابع(طابع) — قاموس سنة/شهر/يوم/ساعة/دقيقة/ثانية",
    "نسق_طابع": "نسق_طابع(طابع، صيغة؟) — تنسيق طابع زمني كنص",
    "حلل_تاريخ": "حلل_تاريخ(نص، صيغة؟) — نص تاريخ (2026-12-23) لطابع زمني",
    "طلب_ويب": "طلب_ويب(طريقة، رابط، جسم؟، ترويسات؟) — قاموس حالة/نص/ناجح/ترويسات",
    "http_request": "http_request(method, url, body?, headers?) — status/body/ok/headers",
    "اجلب_جيسون": "اجلب_جيسون(رابط) — GET ويحلل الرد كـ JSON",
    "ارسل_جيسون": "ارسل_جيسون(رابط، قيمة) — POST JSON ويحلل الرد",
    "حلل_رابط": "حلل_رابط(رابط) — قاموس مخطط/مضيف/مسار/استعلام",
    "ابن_رابط": "ابن_رابط(أساس، معاملات؟) — رابط كامل بسلسلة استعلام",
    "شفر_رابط": "شفر_رابط(نص) — ترميز URL",
    "فك_رابط": "فك_رابط(نص) — فك ترميز URL",
    "اعداد_ذكاء": "اعداد_ذكاء({رابط_أساسي، نموذج، مفتاح_آمن؟، متغير_بيئة؟}) "
                   "— إعدادات مطبعة من غير المفتاح نفسه",
    "ai_config": "ai_config({base_url, model, secure_key?, env_var?}) — "
                 "normalized config, never contains the key",
    "محادثة_ذكاء": "محادثة_ذكاء(اعداد، رسائل) — رد كامل + استخدام رموز، "
                   "مع إعادة محاولة وتراجع أسي",
    "ai_chat": "ai_chat(config, messages) — completion + token usage",
    "محادثة_ذكاء_متدفقة": "محادثة_ذكاء_متدفقة(اعداد، رسائل، دالة(جزء)?) "
                          "— تدفق SSE جزء جزء",
    "ai_chat_stream": "ai_chat_stream(config, messages, on_chunk?) — SSE",
    "هل_ذكاء_جاهز": "هل_ذكاء_جاهز(اعداد?) — صح لو فيه نموذج ومفتاح محفوظ",
    "أداة_ذكاء": "أداة_ذكاء(اسم_لاتيني، وصف، معاملات؟، دالة؟) — تعريف "
                  "أداة يناديها النموذج وتنفذها سهل محلياً",
    "ai_tool": "ai_tool(name, description, params?, fn?) — tool spec",
    "محادثة_ذكاء_بأدوات": "محادثة_ذكاء_بأدوات(اعداد، رسائل، أدوات، "
                           "جولات؟) — حلقة نداء أدوات + سجل_أدوات",
    "ai_chat_tools": "ai_chat_tools(config, messages, tools, rounds?)",
    "تضمين_ذكاء": "تضمين_ذكاء(اعداد، نص/قائمة) — متجهات /embeddings "
                   "من المزود (نموذج_تضمين)",
    "ai_embed": "ai_embed(config, text|list) — provider embeddings",
    "نماذج_ذكاء": "نماذج_ذكاء(اعداد?) — نماذج المزود من /models",
    "ai_models": "ai_models(config?) — provider model list",
    "تقدير_رموز": "تقدير_رموز(نص/رسائل) — تقدير تقريبي مش عدّاد مزود",
    "estimate_tokens": "estimate_tokens(text|messages) — rough estimate",
    "قص_محادثة": "قص_محادثة(رسائل، حد_رموز) — نظام + أحدث ما يكفي",
    "trim_messages": "trim_messages(messages, max_tokens)",
    "تشابه_متجهات": "تشابه_متجهات(أ، ب) — جيب تمام -1..1",
    "cosine_similarity": "cosine_similarity(a, b) — -1..1",
    "نفذ_جافاسكربت": "نفذ_جافاسكربت(متصفح، كود، دالة_نتيجة؟) — تنفيذ "
                      "في الصفحة ونتيجة JSON راجعة (APK)",
    "eval_js": "eval_js(browser, js, on_result?) — WebView eval",
    "نص_الصفحة": "نص_الصفحة(متصفح، دالة(نص)) — نص الصفحة المقروء",
    "page_text": "page_text(browser, on_text) — extracted page text",
    "وضع_قراءة": "وضع_قراءة(متصفح، شغال؟) — عرض قراءة نظيف للنص",
    "reader_mode": "reader_mode(browser, on?) — clean reading view",
    "اذونات_ويب": "اذونات_ويب(متصفح، كاميرا/ميكروفون/موقع، سماح؟) — "
                   "الرفض هو الافتراضي",
    "web_permissions": "web_permissions(browser, kind, allow?) — "
                       "deny by default",
    "مقبس_ويب": "مقبس_ويب(رابط، خيارات/دالة_رسالة?) — عميل WebSocket "
                "(ابعت_مقبس/استقبل_مقبس/اقفل_مقبس/حالة_مقبس)",
    "websocket": "websocket(url, options/on_message?) — WebSocket client",
}


MODULE_DOCS.update(WAVE7_MODULE_DOCS)
FUNCTION_DOCS.update(WAVE7_FUNCTION_DOCS)
MODULE_DOCS.update(WAVE8_MODULE_DOCS)
FUNCTION_DOCS.update(WAVE8_FUNCTION_DOCS)


def make_modules(call_value=None):
    """قاموس {اسم المكتبة: {اسم الدالة: callable(args, line)}}."""
    # موجة BP: الدوال الأساسية القديمة (مطلق/ارضية/اكبر/استبدل…)
    # كانت lambdas من غير تحقق — عدد قيم غلط أو نوع غلط كان
    # بيطلع خطأ بايثون إنجليزي ملفوف، وتقريب كان تقريب مصرفي
    # (2.5 -> 2) عكس Math.round في APK (2.5 -> 3). دلوقتي
    # تحقق عربي ودلالات Java نفسها.
    def _core_num(v, name, line):
        if isinstance(v, bool):
            return 1.0 if v else 0.0
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            try:
                return float(v.strip())
            except ValueError:
                pass
        raise SahlError(f"الدالة «{name}» مستنية رقم، جالها "
                        f"{type(v).__name__}", line)

    def _finite_num(v, name, line):
        value = _core_num(v, name, line)
        if not math.isfinite(value):
            raise SahlError(f"«{name}» بتاخد رقم منتهي، "
                            f"مش لانهاية/مش رقم", line)
        return value

    def num1(name, f):
        def run(a, line):
            _need(a, 1, 1, name, line)
            v = _core_num(a[0], name, line)
            if not math.isfinite(v):
                raise SahlError(
                    f"«{name}» بتاخد رقم منتهي، مش لانهاية/مش رقم",
                    line)
            return f(v)
        return run

    def _round(a, line):
        # Math.round في Java: floor(x + 0.5) — مش تقريب مصرفي
        _need(a, 1, 1, "تقريب", line)
        v = _core_num(a[0], "تقريب", line)
        if not math.isfinite(v):
            raise SahlError("«تقريب» بتاخد رقم منتهي، مش لانهاية/مش رقم",
                            line)
        return math.floor(v + 0.5)

    def _extremum(name, f):
        def run(a, line):
            if not a:
                raise SahlError(
                    f"الدالة «{name}» بتاخد قيمة واحدة على الأقل: "
                    f"{name}(1، 2)", line)
            return f(_core_num(v, name, line) for v in a)
        return run

    def _random(a, line):
        _need(a, 0, 2, "عشوائي", line)
        if len(a) == 2:
            lo_v = _core_num(a[0], "عشوائي", line)
            hi_v = _core_num(a[1], "عشوائي", line)
            if not (math.isfinite(lo_v) and math.isfinite(hi_v)):
                raise SahlError("«عشوائي» الحدود لازم تكون أرقام منتهية",
                                line)
            if abs(lo_v) > 9e15 or abs(hi_v) > 9e15:
                # عشوائي(0, 1e100) كان بيطلع عدداً صحيحاً بمئة رقم
                # في المفسر وعدداً سالباً ضخماً في Java (لف hi-lo+1
                # على long) — حد واحد صريح في المسارين (موجة CS)
                raise SahlError(
                    "«عشوائي» الحدود كبيرة قوي (أكبر من 9e15)", line)
            lo, hi = int(lo_v), int(hi_v)
            if hi < lo:
                raise SahlError(
                    "«عشوائي» الحد الأعلى أصغر من الأدنى — "
                    "عشوائي(1، 6) مش عشوائي(6، 1)", line)
            return random.randint(lo, hi)
        return random.random()

    def _sqrt(a, line):
        if not a or not isinstance(a[0], (int, float)) or \
                isinstance(a[0], bool):
            raise SahlError("«جذر» بتاخد رقم واحد: جذر(9) = 3", line)
        if a[0] < 0:
            raise SahlError(
                "«جذر» لعدد سالب مالهاش ناتج حقيقي — جذر(-1) مش رقم "
                "حقيقي", line)
        return math.sqrt(float(a[0]))

    def _power(a, line):
        _need(a, 2, 2, "قوة", line)
        base = _core_num(a[0], "قوة", line)
        exp = _core_num(a[1], "قوة", line)
        if base == 0 and exp < 0:
            raise SahlError("«قوة» صفر بأس سالب مالوش ناتج "
                            "(قسمة على صفر)", line)
        if base < 0 and exp != math.floor(exp):
            raise SahlError(
                "«قوة» لعدد سالب بأس كسري مالهاش ناتج حقيقي", line)
        try:
            result = base ** exp
        except OverflowError:
            raise SahlError("«قوة» الناتج كبير قوي (أكبر من أكبر رقم)",
                            line)
        if isinstance(result, complex) or not math.isfinite(result):
            raise SahlError("«قوة» الناتج كبير قوي (أكبر من أكبر رقم)"
                            if not isinstance(result, complex) else
                            "«قوة» لعدد سالب بأس كسري مالهاش ناتج حقيقي",
                            line)
        return result

    def _text_fn(name, lo, hi, f):
        def run(a, line):
            _need(a, lo, hi, name, line)
            return f(a)
        return run

    def _arity_fn(name, lo, hi, f):
        def run(a, line):
            _need(a, lo, hi, name, line)
            return f(a, line)
        return run

    def _case_text(v, upper, line):
        # توسع ß->SS/İ->i̇ بيعدي سقف 10 مليون (موجة DL)
        s = to_text(v)
        if len(s) > 10_000_000:
            raise SahlError(
                "النص الناتج كبير قوي (أكتر من 10 مليون حرف)", line)
        out = s.upper() if upper else s.lower()
        if len(out) > 10_000_000:
            raise SahlError(
                "النص الناتج كبير قوي (أكتر من 10 مليون حرف)", line)
        return out

    def _join(a, line):
        _need(a, 1, 2, "وصل", line)
        if not isinstance(a[0], (list, tuple)):
            from .builtins import SahlSet
            if not isinstance(a[0], SahlSet):
                raise SahlError("الدالة «وصل» بتاخد قائمة أول قيمة: "
                                "وصل([\"أ\"، \"ب\"]، \"-\")", line)
            items = a[0].items
        else:
            items = a[0]
        sep = to_text(a[1]) if len(a) > 1 else ""
        parts = [to_text(x) for x in items]
        total = sum(len(p) for p in parts) + \
            len(sep) * max(0, len(parts) - 1)
        if total > _MAX_TEXT:  # سقف وصل (موجة CH)
            raise SahlError(
                "النص الناتج كبير قوي (أكتر من 10 مليون حرف)",
                line)
        return sep.join(parts)

    def _first_last(name, idx):
        def run(a, line):
            _need(a, 1, 1, name, line)
            items = _list_items(a, name, line)
            return items[idx] if items else None
        return run

    # موجة 40: مثلثات ولوغاريتمات (كانت فجوة جذرية — stdlib كانت
    # بتحسب لوغاريتم2 بالتنصيف وجيب بتقريب). نفس الدلالات ورسائل
    # الخطأ في SahlRT.java: رقم حقيقي منتهي بس (المنطقي والنص
    # مرفوضين)، ونطاق معرف، وناتج منتهي — مفيش NaN/Infinity
    # بيتسرب للمستخدم لا في المفسر ولا في APK.
    def _math(name, fn, lo=1, hi=1, domain=None):
        def run(a, line):
            if not lo <= len(a) <= hi or any(
                    not isinstance(v, (int, float))
                    or isinstance(v, bool) or not math.isfinite(v)
                    for v in a):
                raise SahlError(
                    f"«{name}» بتاخد "
                    + ("رقم واحد بس" if hi == 1 else
                       "رقم أو رقمين" if lo == 1 else "رقمين بس"),
                    line)
            if domain is not None:
                problem = domain([float(v) for v in a])
                if problem:
                    raise SahlError(problem, line)
            try:
                result = fn(*[float(v) for v in a])
            except OverflowError:
                raise SahlError(
                    f"«{name}» الناتج كبير قوي (أكبر من أكبر رقم)",
                    line)
            except ValueError:
                raise SahlError(
                    f"«{name}» مالهاش ناتج حقيقي للقيم دي", line)
            if not math.isfinite(result):
                raise SahlError(
                    f"«{name}» الناتج كبير قوي (أكبر من أكبر رقم)",
                    line)
            return result
        return run

    def _arc_domain(name):
        return lambda a: (
            f"«{name}» بتاخد رقم بين -1 و1 — بره النطاق ده مفيش "
            "زاوية حقيقية" if not -1 <= a[0] <= 1 else None)

    def _log_domain(name):
        def check(a):
            if a[0] <= 0:
                return (f"«{name}» لعدد صفر أو سالب مالهاش ناتج "
                        "حقيقي")
            if len(a) > 1 and (a[1] <= 0 or a[1] == 1):
                return "«لوغاريتم» الأساس لازم يكون موجب ومش 1"
            return None
        return check

    _exp = _math("اسي", math.exp)
    modules = {
        "رياضيات": {
            "جذر": _sqrt, "مطلق": num1("مطلق", abs),
            "ارضية": num1("ارضية", math.floor),
            "سقف": num1("سقف", math.ceil),
            "تقريب": _round,
            "قوة": _power,
            "اكبر": _extremum("اكبر", max),
            "اصغر": _extremum("اصغر", min),
            "عشوائي": _random,
            # مثلثات بالراديان (حول_لراديان/حول_لدرجات للتحويل)
            "جيب": _math("جيب", math.sin),
            "جيب_تمام": _math("جيب_تمام", math.cos),
            "ظل": _math("ظل", math.tan),
            "قوس_جيب": _math("قوس_جيب", math.asin,
                              domain=_arc_domain("قوس_جيب")),
            "قوس_جيب_تمام": _math(
                "قوس_جيب_تمام", math.acos,
                domain=_arc_domain("قوس_جيب_تمام")),
            "قوس_ظل": _math("قوس_ظل", math.atan),
            "قوس_ظل2": _math("قوس_ظل2", math.atan2, lo=2, hi=2),
            "جيب_زائدي": _math("جيب_زائدي", math.sinh),
            "جيب_تمام_زائدي": _math("جيب_تمام_زائدي", math.cosh),
            "ظل_زائدي": _math("ظل_زائدي", math.tanh),
            # لوغاريتم طبيعي، وبأساس اختياري: لوغاريتم(8، 2) = 3
            "لوغاريتم": _math(
                "لوغاريتم",
                lambda x, base=math.e: math.log(x, base),
                lo=1, hi=2, domain=_log_domain("لوغاريتم")),
            "لوغاريتم10": _math("لوغاريتم10", math.log10,
                                 domain=_log_domain("لوغاريتم10")),
            "لوغاريتم2": _math("لوغاريتم2", math.log2,
                                domain=_log_domain("لوغاريتم2")),
            "اسي": _exp, "أسي": _exp,
            "جذر_تكعيبي": _math(
                "جذر_تكعيبي",
                getattr(math, "cbrt", lambda x: (
                    math.copysign(abs(x) ** (1 / 3), x)))),
            "وتر": _math("وتر", math.hypot, lo=2, hi=2),
            "حول_لدرجات": _math("حول_لدرجات", math.degrees),
            "حول_لراديان": _math("حول_لراديان", math.radians),
        },
        "نصوص": {
            "قسم": _split_text,
            "وصل": _join,
            "كبير": _arity_fn("كبير", 1, 1,
                              lambda a, line: _case_text(a[0], True,
                                                         line)),
            "صغير": _arity_fn("صغير", 1, 1,
                              lambda a, line: _case_text(a[0], False,
                                                         line)),
            "قص": _text_fn("قص", 1, 1,
                           lambda a: to_text(a[0]).strip()),
            "يحتوي": _text_fn("يحتوي", 2, 2,
                              lambda a: to_text(a[1]) in to_text(a[0])),
            "استبدل": _replace_text,
            "يبدأ_ب": _text_fn(
                "يبدأ_ب", 2, 2,
                lambda a: to_text(a[0]).startswith(to_text(a[1]))),
            "ينتهي_ب": _text_fn(
                "ينتهي_ب", 2, 2,
                lambda a: to_text(a[0]).endswith(to_text(a[1]))),
        },
        "قوائم": {
            # نفس دلالات طرق المجموعات: فرز مختلط الأنواع بمفتاح
            # سهل، مجموع أرقام بس (صح مش 1)، ومساواة سهل في فيه/شيل
            "رتب": lambda a, line: sorted(
                _list_items(a, "رتب", line), key=_sort_key),
            "اعكس": lambda a, line: list(
                reversed(_list_items(a, "اعكس", line))),
            "مجموع": lambda a, line: _list_sum(a, "مجموع", line),
            "متوسط": _arity_fn(
                "متوسط", 1, 1,
                lambda a, line: _list_sum(a, "متوسط", line) / len(a[0])
                if a[0] else 0),
            "اول": _first_last("اول", 0),
            "اخر": _first_last("اخر", -1),
            "شيل": _arity_fn(
                "شيل", 2, 2,
                lambda a, line: [x for x in _list_items(a, "شيل", line)
                                 if not _sahl_equal(x, a[1])]),
            "فيه": _arity_fn(
                "فيه", 2, 2,
                lambda a, line: any(
                    _sahl_equal(x, a[1])
                    for x in _list_items(a, "فيه", line))),
        },

        "تصميم": {
            "مسافة_تصميم": _arity_fn(
                "مسافة_تصميم", 1, 1,
                lambda a, line: [4, 8, 12, 16, 24, 32][
                    max(1, min(6, int(_finite_num(
                        a[0], "مسافة_تصميم", line)))) - 1]),
            "حجم_خط": _text_fn(
                "حجم_خط", 1, 1,
                lambda a: {"صغير": 12, "caption": 12, "عنوان": 18,
                           "title": 18, "كبير": 23,
                           "display": 23}.get(to_text(a[0]), 15)),
            "لون_هادي": _text_fn("لون_هادي", 1, 2, lambda a: {
                ("خلفية", False): "#FBFBF9", ("خلفية", True): "#101010",
                ("سطح", False): "#FFFFFF", ("سطح", True): "#1A1A19",
                ("نص", False): "#1B1B19", ("نص", True): "#F2F2EF",
                ("خافت", False): "#6F6F6A", ("خافت", True): "#A6A6A0",
            }.get((to_text(a[0]), bool(a[1]) if len(a) > 1 else False),
                  "#8FC7B0" if len(a) > 1 and a[1] else "#256B57")),
        },
        "محادثة": {
            "عنوان_محادثة": _text_fn("عنوان_محادثة", 1, 1,
                                     lambda a: _chat_title(a[0])),
            "كلمات_مفتاحية": _text_fn(
                "كلمات_مفتاحية", 1, 1,
                lambda a: list(dict.fromkeys(
                    w for w in "".join(
                        c if c.isalnum() or c.isspace() else " "
                        for c in to_text(a[0])).split()
                    if len(w) > 2 and w not in
                    {"في", "من", "إلى", "على", "أن", "ما", "هو", "هي",
                     "أنا", "انت", "عايز", "عاوز", "لو", "مع", "ده",
                     "دي"}))[:6]),
        },
        "وقت": {
            "الان": lambda a, line: int(datetime.datetime.now().timestamp() * 1000),
            "تاريخ": lambda a, line: datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "سنة": lambda a, line: datetime.datetime.now().year,
            "شهر": lambda a, line: datetime.datetime.now().month,
            "يوم": lambda a, line: datetime.datetime.now().day,
            # ---- 1.0: وقت أغنى ----
            **_both(lambda a, line: _now().hour, "ساعة", "hour"),
            **_both(lambda a, line: _now().minute, "دقيقة", "minute"),
            **_both(lambda a, line: _now().second, "ثانية", "second"),
            **_both(_timestamp, "طابع_زمني", "timestamp"),
            **_both(_from_timestamp, "تاريخ_من_طابع", "from_timestamp"),
            **_both(_format_timestamp, "نسق_طابع", "format_timestamp"),
            **_both(_parse_date, "حلل_تاريخ", "parse_date"),
            **_both(lambda a, line: _add_to_timestamp(a, line, 1, "اضف_ثواني"),
                    "اضف_ثواني", "add_seconds"),
            **_both(lambda a, line: _add_to_timestamp(a, line, 86400, "اضف_ايام_لطابع"),
                    "اضف_ايام_لطابع", "add_days"),
            **_both(_timestamp_diff, "فرق_طابعين", "timestamp_diff"),
        },
        "جيسون": {
            **_both(_json_parse, "حلل_جيسون", "json_parse", "من_جيسون"),
            **_both(_json_stringify, "الى_جيسون", "json_stringify"),
            **_both(_json_is, "هل_جيسون", "is_json"),
            **_both(_json_get, "قيمة_جيسون", "json_get"),
        },
        "تعبيرات": {
            **_both(_re_search, "ابحث_بنمط", "regex_search"),
            **_both(_re_match, "طابق_نمط", "regex_match"),
            **_both(_re_findall, "كل_المطابقات", "regex_findall"),
            **_both(_re_replace, "استبدل_بنمط", "regex_replace"),
            **_both(_re_split, "قسم_بنمط", "regex_split"),
        },
        "تشفير": {
            **_both(_hash, "بصمة", "hash_text"),
            **_both(_hmac, "توقيع", "hmac_sign"),
            **_both(_hash_equals, "قارن_بصمة", "hash_equals"),
            **_both(_b64_encode, "الى_اساس64", "base64_encode"),
            **_both(_b64_decode, "من_اساس64", "base64_decode"),
            **_both(_random_token, "رمز_عشوائي", "random_token"),
            **_both(_uuid, "معرف_فريد", "uuid"),
        },
        "شبكة": {
            **_both(_http_request, "طلب_ويب", "http_request"),
            **_both(_http_get_json, "اجلب_جيسون", "http_get_json"),
            **_both(_http_post_json, "ارسل_جيسون", "http_post_json"),
            **_both(_parse_url, "حلل_رابط", "parse_url"),
            **_both(_build_url, "ابن_رابط", "build_url"),
            **_both(_query_string, "سلسلة_استعلام", "query_string"),
            **_both(_url_encode, "شفر_رابط", "url_encode"),
            **_both(_url_decode, "فك_رابط", "url_decode"),
        },
        "ذكاء_اصطناعي": {
            **_both(lambda a, line: _ai_network().normalize_ai_config(
                        a[0] if a else None, line)
                    if len(a) <= 1 else _need(a, 0, 1, "اعداد_ذكاء", line),
                    "اعداد_ذكاء", "ai_config"),
            **_both(lambda a, line: _ai_network().ai_chat(
                        a[0], a[1], line) if len(a) == 2
                    else _ai_network().ai_chat(None, a[0], line) if len(a) == 1
                    else _need(a, 1, 2, "محادثة_ذكاء", line),
                    "محادثة_ذكاء", "ai_chat"),
            **_both(lambda a, line: _ai_network().ai_chat_stream(
                        a[0], a[1], a[2] if len(a) > 2 else None,
                        line, call_value) if 2 <= len(a) <= 3
                    else _need(a, 2, 3, "محادثة_ذكاء_متدفقة", line),
                    "محادثة_ذكاء_متدفقة", "ai_chat_stream"),
            **_both(lambda a, line: _ai_network().ai_ready(a[0] if a else None, line)
                    if len(a) <= 1
                    else _need(a, 0, 1, "هل_ذكاء_جاهز", line),
                    "هل_ذكاء_جاهز", "ai_ready"),
            **_both(lambda a, line: _ai_network().make_ai_tool(
                        a[0], a[1], a[2] if len(a) > 2 else None,
                        a[3] if len(a) > 3 else None, line)
                    if 2 <= len(a) <= 4
                    else _need(a, 2, 4, "أداة_ذكاء", line),
                    "أداة_ذكاء", "ai_tool"),
            **_both(lambda a, line: _ai_network().ai_chat_tools(
                        a[0], a[1], a[2],
                        a[3] if len(a) > 3 else 5, line, call_value)
                    if 3 <= len(a) <= 4
                    else _need(a, 3, 4, "محادثة_ذكاء_بأدوات", line),
                    "محادثة_ذكاء_بأدوات", "ai_chat_tools"),
            **_both(lambda a, line: _ai_network().ai_embed(
                        a[0], a[1], line) if len(a) == 2
                    else _need(a, 2, 2, "تضمين_ذكاء", line),
                    "تضمين_ذكاء", "ai_embed"),
            **_both(lambda a, line: _ai_network().ai_models(
                        a[0] if a else None, line) if len(a) <= 1
                    else _need(a, 0, 1, "نماذج_ذكاء", line),
                    "نماذج_ذكاء", "ai_models"),
            **_both(lambda a, line: _ai_network().estimate_tokens(
                        a[0], line) if len(a) == 1
                    else _need(a, 1, 1, "تقدير_رموز", line),
                    "تقدير_رموز", "estimate_tokens"),
            **_both(lambda a, line: _ai_network().trim_messages(
                        a[0], a[1], line) if len(a) == 2
                    else _need(a, 2, 2, "قص_محادثة", line),
                    "قص_محادثة", "trim_messages"),
            **_both(lambda a, line: _ai_network().cosine_similarity(
                        a[0], a[1], line) if len(a) == 2
                    else _need(a, 2, 2, "تشابه_متجهات", line),
                    "تشابه_متجهات", "cosine_similarity"),
        },
    }
    # wave7: تقويم عربي يمتد «وقت» + ملفات/بيانات/صور/مستندات/حقن/حالة
    for mod_name, fns in make_wave7_modules(call_value).items():
        modules.setdefault(mod_name, {}).update(fns)
    # wave8: مناطق زمنية تمتد «وقت» + نتيجة/اختبار؛ انعكاس/تسلسل
    # بيكملهم المفسر ببيانات الأصناف (interpreter._install_wave8)
    for mod_name, fns in make_wave8_modules(call_value).items():
        modules.setdefault(mod_name, {}).update(fns)
    return modules
