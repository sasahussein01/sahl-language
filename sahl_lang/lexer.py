"""المحلل اللفظي: نص المصدر -> رموز (tokens) بسطر وعمود."""
import re
import unicodedata

from .errors import SahlError
from .keywords import KEYWORDS

# علامة داخلية لـ \$ جوه النص (دولار حرفي مش تضمين). الترميز
# ببادئة (موجة D): \$ بتتخزن ESCAPED_DOLLAR+"$" والحرف الحرفي
# U+E000 نفسه (مكتوب في المصدر أو بـ\uE000) بيتخزن مضاعف
# ESCAPED_DOLLAR*2 — قبل كده الاتنين كانوا نفس العلامة فالنص
# الحرفي U+E000 كان بيتحول لـ$ بصمت. فك الترميز في
# parser._string_node.
ESCAPED_DOLLAR = "\ue000"

def decode_string_sentinels(text):
    """يفك ترميز ESCAPED_DOLLAR لنص مش هيعدي على تضمين $ (زي
    مسار استورد): علامة+"$" دولار حرفي، علامة مضاعفة U+E000."""
    if ESCAPED_DOLLAR not in text:
        return text
    out, i, n = [], 0, len(text)
    while i < n:
        if text[i] == ESCAPED_DOLLAR:
            nxt = text[i + 1] if i + 1 < n else ""
            if nxt == "$":
                out.append("$"); i += 2
            elif nxt == ESCAPED_DOLLAR:
                out.append(ESCAPED_DOLLAR); i += 2
            else:
                out.append("$"); i += 1
        else:
            out.append(text[i]); i += 1
    return "".join(out)


# تشكيل عربي (موجة EA): الحركات/التنوين/الشدة/السكون والألف
# الخنجرية نطق مش هوية — «سَلام» و«سلام» نفس الاسم، وكلمة
# مشكّلة «اِطْبَع» هي «اطبع». قبل كده أي تشكيل في اسم كان
# «حرف مش مفهوم». التجريد في الأسماء بس، النصوص زي ما هي.
_TASHKEEL = frozenset(
    [chr(c) for c in range(0x064B, 0x0653)] + ["\u0670"])


def _ascii_fold(ch):
    """حرف ASCII بعرض كامل (من نسخ وورد/موبايل: ＋（）＂) -> ASCII.
    بيستخدم بره النصوص والتعليقات بس، فمحتواها مبيتغيرش."""
    code = ord(ch)
    return chr(code - 0xFEE0) if 0xFF01 <= code <= 0xFF5E else ch


def normalize_ident(word):
    """هوية الاسم: NFC (همزة مركبة = حرفها، café المفككة =
    المركبة) وبعدين تجريد التشكيل العربي. حروف/أرقام العرض
    الكامل (ａｂ) هي نفسها ASCII (موجة EE)."""
    word = "".join(_ascii_fold(ch) for ch in word)
    word = unicodedata.normalize("NFC", word)
    if any(ch in _TASHKEEL for ch in word):
        word = "".join(ch for ch in word if ch not in _TASHKEEL)
    return word


def is_ident_part(ch):
    """حرف يكمل اسماً بعد أول حرف: حرف/رقم/_ أو علامة دمج
    (تشكيل، حركات لغات تانية) أو رابط/فاصل صفري العرض
    (ZWJ/ZWNJ جوه أسماء عربية/فارسية)."""
    return (ch in "_\uff3f" or ch in "\u200c\u200d" or ch.isalnum()
            or unicodedata.category(ch) in ("Mn", "Mc", "Me"))


# أقصى أرقام لعدد صحيح حرفي: أطول من كده مالوش معنى عملي
# (أكبر من 2^63 بمراحل) وبيفتح باب استنزاف ذاكرة/وقت في
# التحويل (hex طويل كان بيعدي حد Python ويرمي ValueError خام)
_MAX_INT_DIGITS = 512

_MULTI = {
    "..<": "..<", "?.": "?.", "?:": "?:", "..": "..", "=>": "=>",
    "؟.": "?.", "؟:": "?:",
    # موجة 42: أنبوب |> وبديل إلفيس ?? / ؟؟ وتعيينه ??= / ؟؟=
    "|>": "|>", "??=": "??=", "؟؟=": "??=", "??": "?:", "؟؟": "?:",
    "==": "==", "!=": "!=", "<=": "<=", ">=": ">=", "+=": "+=",
    "-=": "-=", "**=": "**=", "**": "**", "*=": "*=", "/=": "/=",
    "//": "//", "&&": "&&", "||": "||",
    # موجة 14: انتشار/زيادة/بتات وإزاحة وتعيينات مركبة ناقصة
    "...": "...", "<<=": "<<=", ">>=": ">>=",
    "%=": "%=", "//=": "//=", "&=": "&=", "|=": "|=", "^=": "^=",
    "<<": "<<", ">>": ">>", "++": "++", "--": "--",
}

# موجة EE — نسخ ولصق من موبايل/وورد/ويب: الكود المنسوخ بييجي
# بمسافات يونيكود وعلامات تنصيص ذكية ورموز رياضية وعرض كامل،
# وكلها كانت «حرف مش مفهوم». التطبيع بره النصوص والتعليقات بس
# (محتواها حرفي)، والرموز بتتطبع قبل المحول فالـAPK زي المفسر.
_LINE_ENDS = "\n\r\u0085\u2028\u2029"  # CRLF نهاية واحدة
# مسافات غير مرئية شائعة في النسخ العربي (ZWSP وعلامات اتجاه
# مفردة) — فاصل بره النص، مش جزء من اسم (عكس ZWJ/ZWNJ موجة EA)
_INVISIBLE_SPACE = "\u200b\u200e\u200f\u061c\u2060\ufeff"
# تضمين/تجاوز/عزل اتجاه (Trojan Source): بيخفي كود حقيقي ورا
# شكل معروض مختلف، فبيترفض بره النصوص (جواها عرض مشروع)
# وفي التعليقات، برسالة عربية بدل «حرف مش مفهوم: \u202e»
_BIDI_CONTROLS = frozenset(
    [chr(c) for c in range(0x202A, 0x202F)]
    + [chr(c) for c in range(0x2066, 0x206A)])
_SMART_QUOTES = {"\u201c": "\u201d", "\u201d": "\u201d",
                 "\u2018": "\u2019", "\u2019": "\u2019",
                 "\u00ab": "\u00bb", "\u00bb": "\u00bb",
                 "\u201e": "\u201c", "\u201a": "\u2018"}
_SYMBOL_TOKENS = {"\u00d7": "*", "\u2715": "*", "\u00f7": "/",
                  "\u2212": "-", "\u2013": "-", "\u2014": "-",
                  "\u066a": "%", "\u2264": "<=", "\u2265": ">=",
                  "\u2260": "!=", "\u2026": "..."}
_UNKNOWN_HINTS = {
    "\u221a": "√ مش عامل في سهل — اكتب جذر(الرقم)",
    "\u2248": "≈ مش عامل في سهل — اكتب == أو قارن الفرق برقم صغير",
    "\u221e": "∞ مش قيمة حرفية في سهل — اكتب رقماً كبيراً صريحاً",
}


def _col_at(src, pos):
    """عمود 1-مبني عند pos مع أي نهاية سطر (مش \\n بس)."""
    start = max(src.rfind(ch, 0, pos) for ch in _LINE_ENDS)
    return pos - start


# توجيه الوضع الصارم: تعليق #صارم (أو # صارم / #strict) في أول الملف
_STRICT_RE = re.compile(r"^\s*#\s*(صارم|وضع_صارم|strict)\b")


def source_is_strict(src):
    """هل المصدر مفعّل الوضع الصارم بتعليق #صارم في أول أسطره؟"""
    for raw in (src or "").splitlines()[:10]:
        line = raw.strip()
        if not line:
            continue
        if _STRICT_RE.match(line):
            return True
        if not line.startswith("#"):
            return False
    return False


class Token:
    def __init__(self, type_, value, line, column=1):
        self.type, self.value, self.line = type_, value, line
        self.column = column

    def __repr__(self):
        return f"Token({self.type},{self.value!r},L{self.line}:C{self.column})"


class TokenList(list):
    """قائمة رموز شايلة علم الوضع الصارم من توجيه #صارم."""
    strict = False


def tokenize(src):
    tokens, i, line, n = TokenList(), 0, 1, len(src)
    tokens.strict = source_is_strict(src)
    line_start = 0

    def col(pos):
        return pos - line_start + 1

    while i < n:
        c = src[i]
        if c in _LINE_ENDS:
            # CR لوحده/LS/NEL نهايات سطر حقيقية (ملفات قديمة ونسخ):
            # قبل EE التعليق # كان بيبلع باقي البرنامج بصمت بعدها
            i += 2 if c == "\r" and src[i + 1:i + 2] == "\n" else 1
            line += 1; line_start = i; continue
        if c in " \t\v\f;؛" or c in _INVISIBLE_SPACE \
                or unicodedata.category(c) == "Zs":
            i += 1; continue
        if c in _BIDI_CONTROLS:
            raise SahlError(
                f"حرف تحكم في الاتجاه مش مرئي (U+{ord(c):04X}) بره "
                "نص — شيله؛ بيخلي الكود يبان غير ما بيتنفذ",
                line, column=col(i))
        c0 = _ascii_fold(c)
        if c == "،" or (c0 == "," and c != c0):
            tokens.append(Token(",", ",", line, col(i))); i += 1; continue
        if c0 == "#":
            while i < n and src[i] not in _LINE_ENDS:
                if src[i] in _BIDI_CONTROLS:
                    raise SahlError(
                        "حرف تحكم في الاتجاه مش مرئي "
                        f"(U+{ord(src[i]):04X}) في تعليق — شيله؛ "
                        "بيخلي الكود يبان غير ما بيتنفذ",
                        line, column=col(i))
                i += 1
            continue
        if c0 == "/" and _ascii_fold(src[i + 1:i + 2] or " ") == "*":
            # تعليق كتلة (موجة M): /* ... */ متداخل، وبيعدي أسطر.
            # آمن لأن /* في سهل مالهاش معنى تعبيري تاني (مفيش
            # إلغاء مرجع): «أ /* ب» كانت خطأ تحليل قبل كده.
            start, start_line = i, line
            depth, i = 1, i + 2
            while i < n and depth:
                pair = "".join(_ascii_fold(ch) for ch in src[i:i + 2])
                if pair == "/*":
                    depth += 1; i += 2
                elif pair == "*/":
                    depth -= 1; i += 2
                else:
                    if src[i] in _BIDI_CONTROLS:
                        raise SahlError(
                            "حرف تحكم في الاتجاه مش مرئي "
                            f"(U+{ord(src[i]):04X}) في تعليق — شيله؛ "
                            "بيخلي الكود يبان غير ما بيتنفذ",
                            line, column=col(i))
                    if src[i] in _LINE_ENDS and not (
                            src[i] == "\r"
                            and src[i + 1:i + 2] == "\n"):
                        line += 1; line_start = i + 1
                    i += 1
            if depth:
                raise SahlError(
                    "تعليق كتلة /* مش مقفول بـ */ — اقفله أو شيله",
                    start_line, column=_col_at(src, start))
            continue
        if (c in ".\u066b" or c0 == ".") and i + 1 < n and src[i + 1].isdigit():
            # رقم يبدأ بنقطة: .5 (النقطة اللي بعدها رقم بس، عشان
            # عضو ق.طول ومدى 1..3 مايتلخبطوش)
            start = i
            j = i + 1
            while j < n and (src[j].isdigit() or
                             (src[j] in "_\uff3f\u066c" and j + 1 < n
                              and src[j + 1].isdigit())):
                j += 1
            if j < n and _ascii_fold(src[j]) in "eE":
                k = j + 1
                if k < n and _ascii_fold(src[k]) in "+-":
                    k += 1
                if k < n and src[k].isdigit():
                    j = k
                    while j < n and src[j].isdigit():
                        j += 1
            tokens.append(Token("NUMBER", float("0." + "".join(_ascii_fold(ch) for ch in src[i + 1:j]).replace("_", "").replace("\u066c", "")),
                                line, col(start)))
            i = j; continue
        if c.isdigit():
            start = i
            # أنظمة عد: 0xFF ست عشري، 0b1010 ثنائي، 0o17 ثماني
            # (مع _ فاصلة: 0xFF_FF) — خطأ عربي لو الرقم مش صالح
            if _ascii_fold(c) == "0" and i + 1 < n and _ascii_fold(src[i + 1]) in "xXbBoO":
                kind = _ascii_fold(src[i + 1]).lower()
                digits = {"x": "0123456789abcdefABCDEF",
                          "b": "01", "o": "01234567"}[kind]
                j = i + 2
                while j < n and (_ascii_fold(src[j]) in digits or
                                 (src[j] in "_\uff3f" and j + 1 < n
                                  and _ascii_fold(src[j + 1]) in digits)):
                    j += 1
                text = "".join(_ascii_fold(ch) for ch in src[i + 2:j]).replace("_", "")
                if not text:
                    raise SahlError(
                        f"رقم مش كامل بعد 0{kind}: اكتب أرقام صالحة، "
                        f"مثال {'0xFF' if kind == 'x' else '0b1010' if kind == 'b' else '0o17'}",
                        line, column=col(start))
                if j < n and (src[j].isalnum() or src[j] == "_"):
                    raise SahlError(
                        f"رقم غلط: {src[i:j + 1][:32]} — الحرف «{src[j]}» "
                        f"مش صالح في نظام العد ده", line, column=col(start))
                if len(text) > _MAX_INT_DIGITS:
                    raise SahlError(
                        f"رقم صحيح طويل قوي ({len(text)} رقم، الحد "
                        f"{_MAX_INT_DIGITS}) — قلله أو استخدم نص/عشري",
                        line, column=col(start))
                base = {"x": 16, "b": 2, "o": 8}[kind]
                tokens.append(Token("NUMBER", int(text, base),
                                    line, col(start)))
                i = j; continue
            j = i
            while j < n and (src[j].isdigit() or
                             (src[j] in "_\uff3f\u066c" and j + 1 < n
                              and src[j + 1].isdigit())):
                j += 1
            # نقطة عشرية بس لو بعدها رقم (عشان 1..3 مدى مش رقم)
            if j + 1 < n and (src[j] in ".\u066b" or _ascii_fold(src[j]) == ".") and src[j + 1].isdigit():
                j += 1
                while j < n and (src[j].isdigit() or
                                 (src[j] in "_\uff3f\u066c" and j + 1 < n
                                  and src[j + 1].isdigit())):
                    j += 1
            # ترميز علمي: 1e3 و 1.5e-2 (بس لو بعد e رقم أو إشارة ورقم)
            if j < n and _ascii_fold(src[j]) in "eE":
                k = j + 1
                if k < n and _ascii_fold(src[k]) in "+-":
                    k += 1
                if k < n and src[k].isdigit():
                    j = k
                    while j < n and src[j].isdigit():
                        j += 1
            text = src[i:j]
            clean = "".join(_ascii_fold(ch) for ch in text) \
                .replace("_", "").replace("\u066c", "") \
                .replace("\u066b", ".")
            if not any(ch in clean for ch in ".eE") and \
                    len(clean.lstrip("0")) > _MAX_INT_DIGITS:
                raise SahlError(
                    f"رقم صحيح طويل قوي ({len(clean)} رقم، الحد "
                    f"{_MAX_INT_DIGITS}) — قلله أو استخدم نص/عشري",
                    line, column=col(start))
            try:
                val = float(clean) if any(ch in clean for ch in ".eE") \
                    else int(clean)
            except ValueError:
                raise SahlError(f"رقم غلط: {text[:32]}", line,
                                column=col(start))
            tokens.append(Token("NUMBER", val, line, col(start)))
            i = j; continue
        def _is_quote(ch):
            return ch in "\"'" or ch in _SMART_QUOTES \
                or _ascii_fold(ch) in "\"'"

        raw_prefix = 0
        if _ascii_fold(c) in "rR" and i + 1 < n and _is_quote(src[i + 1]):
            raw_prefix = 1
        elif src[i:i + 3] == "خام" and i + 3 < n and _is_quote(src[i + 3]):
            raw_prefix = 3
        if raw_prefix or _is_quote(c):
            # نص خام (موجة M): r"..." أو خام"..." — مفيش هروب
            # ولا تضمين $؛ مفيد للمسارات والتعابير النمطية.
            # الدولار بيترمز بعلامة الدولار الحرفي عشان المحلل
            # مايفسرهوش تضميناً.
            if raw_prefix:
                i += raw_prefix
                c = src[i]
            start, start_line = i, line
            # نص ثلاثي التنصيص: """...""" أو \'\'\'...\'\'\' متعدد
            # الأسطر (قبل كده كان بيتحلل نص فاضي + نص تاني بصمت)
            triple = c in "\"'" and src[i:i + 3] == c * 3
            quote = c * 3 if triple else c
            # تنصيص ذكي/عرض كامل (EE): نفس دلالة النص العادي
            # (هروب وتضمين)، والمحتوى حرفي زي ما هو
            if c in _SMART_QUOTES:
                close_set = {_SMART_QUOTES[c]}
            elif _ascii_fold(c) != c:
                close_set = {c, _ascii_fold(c)}
            else:
                close_set = {c}
            j, buf = i + len(quote), []
            closed = False
            while j < n:
                if (src[j:j + 3] == quote if triple
                        else src[j] in close_set):
                    closed = True
                    break
                if not raw_prefix and src[j] in (
                        "\\\uff3c" if _ascii_fold(c) != c else "\\") \
                        and j + 1 < n:
                    esc = src[j + 1]
                    if src[j] == "\uff3c":
                        esc = _ascii_fold(esc)
                    if esc in "xU":
                        # \xHH و \UHHHHHHHH (موجة M)
                        width = 2 if esc == "x" else 8
                        digits = src[j + 2:j + 2 + width]
                        if len(digits) != width or not all(
                                ch in "0123456789abcdefABCDEF"
                                for ch in digits):
                            raise SahlError(
                                f"هروب ناقص: اكتب \\{esc} وبعده "
                                f"{width} أرقام ست عشرية، مثال "
                                + ("\\x41" if esc == "x"
                                   else "\\U0001F600"),
                                line, column=col(j))
                        code = int(digits, 16)
                        if code > 0x10FFFF or 0xD800 <= code <= 0xDFFF:
                            raise SahlError(
                                "هروب يونيكود بره نطاق الحروف "
                                "الصالح (لحد U+10FFFF ومن غير "
                                "بدائل وحيدة)", line, column=col(j))
                        ch = chr(code)
                        buf.append(ESCAPED_DOLLAR * 2
                                   if ch == ESCAPED_DOLLAR else ch)
                        j += 2 + width
                        continue
                    if esc == "u" and j + 5 < n + 1 and \
                            all(ch in "0123456789abcdefABCDEF"
                                for ch in src[j + 2:j + 6]) and \
                            len(src[j + 2:j + 6]) == 4:
                        code = int(src[j + 2:j + 6], 16)
                        j += 6
                        if 0xD800 <= code <= 0xDBFF:
                            # زوج بديل (surrogate pair) زي إيموجي
                            # \ud83d\ude00: ادمجه لحرف واحد حقيقي،
                            # وإلا بيبقى بديلين وحيدين بيكسروا طباعة
                            # المفسر وكتابة ملف Java المولد (UTF-8)
                            pair = src[j:j + 6]
                            if len(pair) == 6 and pair[:2] == "\\u" and \
                                    all(ch in "0123456789abcdefABCDEF"
                                        for ch in pair[2:]):
                                low = int(pair[2:], 16)
                                if 0xDC00 <= low <= 0xDFFF:
                                    code = 0x10000 + \
                                        ((code - 0xD800) << 10) + \
                                        (low - 0xDC00)
                                    j += 6
                                    buf.append(chr(code))
                                    continue
                            raise SahlError(
                                "هروب يونيكود بديل وحيد (surrogate) "
                                "مش حرف كامل — اكتب الحرف نفسه أو "
                                "زوج كامل زي \\ud83d\\ude00", line,
                                column=col(j - 6))
                        if 0xDC00 <= code <= 0xDFFF:
                            raise SahlError(
                                "هروب يونيكود بديل وحيد (surrogate) "
                                "مش حرف كامل — اكتب الحرف نفسه أو "
                                "زوج كامل زي \\ud83d\\ude00", line,
                                column=col(j - 6))
                        ch = chr(code)
                        buf.append(ESCAPED_DOLLAR * 2
                                   if ch == ESCAPED_DOLLAR else ch)
                        continue
                    if esc == "u":
                        raise SahlError(
                            "هروب يونيكود ناقص: اكتب \\u وبعده 4 أرقام "
                            "ست عشرية، مثال \\u0041", line,
                            column=col(j))
                    if esc == "$":
                        buf.append(ESCAPED_DOLLAR + "$")
                    else:
                        ch = {"n": "\n", "t": "\t", "r": "\r",
                              "0": "\0", "b": "\b", "f": "\f",
                              "\\": "\\", '"': '"',
                              "'": "'"}.get(esc, esc)
                        buf.append(ESCAPED_DOLLAR * 2
                                   if ch == ESCAPED_DOLLAR else ch)
                    j += 2
                else:
                    if src[j] in _LINE_ENDS and not (
                            src[j] == "\r"
                            and src[j + 1:j + 2] == "\n"):
                        line += 1; line_start = j + 1
                    if raw_prefix and src[j] == "$":
                        buf.append(ESCAPED_DOLLAR + "$")
                    else:
                        buf.append(ESCAPED_DOLLAR * 2
                                   if src[j] == ESCAPED_DOLLAR
                                   else src[j])
                    j += 1
            if not closed:
                raise SahlError(
                    "نص ثلاثي التنصيص مش مقفول بـ " + quote
                    if triple else "نص مش مقفول بـ "
                    + next(iter(close_set)), start_line,
                    column=_col_at(src, start))
            tokens.append(Token("STRING", "".join(buf), start_line,
                                _col_at(src, start)))
            i = j + len(quote); continue
        if c.isalpha() or c0 == "_":
            start = i
            j = i
            while j < n and is_ident_part(src[j]):
                j += 1
            word = normalize_ident(src[i:j])
            tokens.append(Token(KEYWORDS.get(word, "IDENT"), word, line,
                                col(start)))
            i = j; continue
        if c in _SYMBOL_TOKENS:
            kind = _SYMBOL_TOKENS[c]
            tokens.append(Token(kind, kind, line, col(i)))
            i += 1; continue
        three = "".join(_ascii_fold(ch) for ch in src[i:i + 3])
        if three in _MULTI:
            tokens.append(Token(_MULTI[three], src[i:i + 3],
                                line, col(i)))
            i += 3; continue
        two = "".join(_ascii_fold(ch) for ch in src[i:i + 2])
        if two in _MULTI:
            tokens.append(Token(_MULTI[two], src[i:i + 2],
                                line, col(i)))
            i += 2; continue
        if c0 in "+-*/%(){}[],:=<>!.؟?@&|^~":
            # ؟ العربية = ? (نوع قابل للفراغ: نص؟)
            tokens.append(Token("?" if c == "؟" else c0, c0,
                                line, col(i)))
            i += 1; continue
        if unicodedata.category(c) in ("Mn", "Mc", "Me"):
            raise SahlError(
                "علامة تشكيل/دمج لوحدها من غير حرف قبلها — "
                "التشكيل بيتحط على حرف جوه الاسم، زي «سَلام»",
                line, column=col(i))
        if c in _UNKNOWN_HINTS:
            raise SahlError(_UNKNOWN_HINTS[c], line, column=col(i))
        if unicodedata.category(c) in ("Cc", "Cf"):
            raise SahlError(
                f"حرف تحكم/تنسيق مش مرئي (U+{ord(c):04X}) بره نص "
                "— شيله من الكود", line, column=col(i))
        raise SahlError(f"حرف مش مفهوم: {c!r}", line, column=col(i))
    tokens.append(Token("EOF", None, line, col(i)))
    return tokens
