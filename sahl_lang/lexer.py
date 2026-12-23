"""المحلل اللفظي: نص المصدر -> رموز (tokens) بسطر وعمود."""
import re

from .errors import SahlError
from .keywords import KEYWORDS

# علامة داخلية لـ \$ جوه النص (دولار حرفي مش تضمين)
ESCAPED_DOLLAR = "\ue000"

_MULTI = {
    "..<": "..<", "?.": "?.", "?:": "?:", "..": "..", "=>": "=>",
    "؟.": "?.", "؟:": "?:",
    "==": "==", "!=": "!=", "<=": "<=", ">=": ">=", "+=": "+=",
    "-=": "-=", "**=": "**=", "**": "**", "*=": "*=", "/=": "/=",
    "//": "//", "&&": "&&", "||": "||",
    # موجة 14: انتشار/زيادة/بتات وإزاحة وتعيينات مركبة ناقصة
    "...": "...", "<<=": "<<=", ">>=": ">>=",
    "%=": "%=", "//=": "//=", "&=": "&=", "|=": "|=", "^=": "^=",
    "<<": "<<", ">>": ">>", "++": "++", "--": "--",
}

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
        if c == "\n":
            line += 1; i += 1; line_start = i; continue
        if c in " \t\r;؛﻿":
            i += 1; continue
        if c == "،":  # Arabic comma acts as ,
            tokens.append(Token(",", ",", line, col(i))); i += 1; continue
        if c == "#":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c == "." and i + 1 < n and src[i + 1].isdigit():
            # رقم يبدأ بنقطة: .5 (النقطة اللي بعدها رقم بس، عشان
            # عضو ق.طول ومدى 1..3 مايتلخبطوش)
            start = i
            j = i + 1
            while j < n and (src[j].isdigit() or
                             (src[j] == "_" and j + 1 < n
                              and src[j + 1].isdigit())):
                j += 1
            if j < n and src[j] in "eE":
                k = j + 1
                if k < n and src[k] in "+-":
                    k += 1
                if k < n and src[k].isdigit():
                    j = k
                    while j < n and src[j].isdigit():
                        j += 1
            tokens.append(Token("NUMBER", float(src[i:j].replace("_", "")),
                                line, col(start)))
            i = j; continue
        if c.isdigit():
            start = i
            # أنظمة عد: 0xFF ست عشري، 0b1010 ثنائي، 0o17 ثماني
            # (مع _ فاصلة: 0xFF_FF) — خطأ عربي لو الرقم مش صالح
            if c == "0" and i + 1 < n and src[i + 1] in "xXbBoO":
                kind = src[i + 1].lower()
                digits = {"x": "0123456789abcdefABCDEF",
                          "b": "01", "o": "01234567"}[kind]
                j = i + 2
                while j < n and (src[j] in digits or
                                 (src[j] == "_" and j + 1 < n
                                  and src[j + 1] in digits)):
                    j += 1
                text = src[i + 2:j].replace("_", "")
                if not text:
                    raise SahlError(
                        f"رقم مش كامل بعد 0{kind}: اكتب أرقام صالحة، "
                        f"مثال {'0xFF' if kind == 'x' else '0b1010' if kind == 'b' else '0o17'}",
                        line, column=col(start))
                if j < n and (src[j].isalnum() or src[j] == "_"):
                    raise SahlError(
                        f"رقم غلط: {src[i:j + 1]} — الحرف «{src[j]}» "
                        f"مش صالح في نظام العد ده", line, column=col(start))
                base = {"x": 16, "b": 2, "o": 8}[kind]
                tokens.append(Token("NUMBER", int(text, base),
                                    line, col(start)))
                i = j; continue
            j = i
            while j < n and (src[j].isdigit() or
                             (src[j] == "_" and j + 1 < n
                              and src[j + 1].isdigit())):
                j += 1
            # نقطة عشرية بس لو بعدها رقم (عشان 1..3 مدى مش رقم)
            if j + 1 < n and src[j] == "." and src[j + 1].isdigit():
                j += 1
                while j < n and (src[j].isdigit() or
                                 (src[j] == "_" and j + 1 < n
                                  and src[j + 1].isdigit())):
                    j += 1
            # ترميز علمي: 1e3 و 1.5e-2 (بس لو بعد e رقم أو إشارة ورقم)
            if j < n and src[j] in "eE":
                k = j + 1
                if k < n and src[k] in "+-":
                    k += 1
                if k < n and src[k].isdigit():
                    j = k
                    while j < n and src[j].isdigit():
                        j += 1
            text = src[i:j]
            try:
                clean = text.replace("_", "")
                val = float(clean) if any(ch in clean for ch in ".eE") \
                    else int(clean)
            except ValueError:
                raise SahlError(f"رقم غلط: {text}", line, column=col(start))
            tokens.append(Token("NUMBER", val, line, col(start)))
            i = j; continue
        if c in "\"'":
            start, start_line = i, line
            # نص ثلاثي التنصيص: """...""" أو \'\'\'...\'\'\' متعدد
            # الأسطر (قبل كده كان بيتحلل نص فاضي + نص تاني بصمت)
            triple = src[i:i + 3] == c * 3
            quote = c * 3 if triple else c
            j, buf = i + len(quote), []
            closed = False
            while j < n:
                if src[j:j + len(quote)] == quote:
                    closed = True
                    break
                if src[j] == "\\" and j + 1 < n:
                    esc = src[j + 1]
                    if esc == "u" and j + 5 < n + 1 and \
                            all(ch in "0123456789abcdefABCDEF"
                                for ch in src[j + 2:j + 6]) and \
                            len(src[j + 2:j + 6]) == 4:
                        buf.append(chr(int(src[j + 2:j + 6], 16)))
                        j += 6
                        continue
                    if esc == "u":
                        raise SahlError(
                            "هروب يونيكود ناقص: اكتب \\u وبعده 4 أرقام "
                            "ست عشرية، مثال \\u0041", line,
                            column=col(j))
                    buf.append({"n": "\n", "t": "\t", "r": "\r",
                                "0": "\0", "b": "\b", "f": "\f",
                                "\\": "\\", '"': '"',
                                "'": "'", "$": ESCAPED_DOLLAR}.get(esc, esc))
                    j += 2
                else:
                    if src[j] == "\n":
                        line += 1; line_start = j + 1
                    buf.append(src[j]); j += 1
            if not closed:
                raise SahlError(
                    "نص ثلاثي التنصيص مش مقفول بـ " + quote
                    if triple else "نص مش مقفول بعلامة تنصيص", start_line,
                    column=col(start) if start_line == line
                    else start - (src.rfind("\n", 0, start)))
            tokens.append(Token("STRING", "".join(buf), start_line,
                                start - (src.rfind("\n", 0, start))))
            i = j + len(quote); continue
        if c.isalpha() or c == "_":
            start = i
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            tokens.append(Token(KEYWORDS.get(word, "IDENT"), word, line,
                                col(start)))
            i = j; continue
        three = src[i:i + 3]
        if three in _MULTI:
            tokens.append(Token(_MULTI[three], three, line, col(i)))
            i += 3; continue
        two = src[i:i + 2]
        if two in _MULTI:
            tokens.append(Token(_MULTI[two], two, line, col(i)))
            i += 2; continue
        if c in "+-*/%(){}[],:=<>!.؟?@&|^~":
            # ؟ العربية = ? (نوع قابل للفراغ: نص؟)
            tokens.append(Token("?" if c == "؟" else c, c, line, col(i)))
            i += 1; continue
        raise SahlError(f"حرف مش مفهوم: {c!r}", line, column=col(i))
    tokens.append(Token("EOF", None, line, col(i)))
    return tokens
