"""المحلل اللفظي: نص المصدر -> رموز (tokens)."""
from .errors import SahlError
from .keywords import KEYWORDS

# علامة داخلية لـ \$ جوه النص (دولار حرفي مش تضمين)
ESCAPED_DOLLAR = "\ue000"

_MULTI = {
    "..<": "..<", "?.": "?.", "?:": "?:", "..": "..", "=>": "=>",
    "؟.": "?.", "؟:": "?:",
    "==": "==", "!=": "!=", "<=": "<=", ">=": ">=", "+=": "+=",
    "-=": "-=", "*=": "*=", "/=": "/=", "//": "//", "&&": "&&", "||": "||",
}


class Token:
    def __init__(self, type_, value, line):
        self.type, self.value, self.line = type_, value, line

    def __repr__(self):
        return f"Token({self.type},{self.value!r},L{self.line})"


def tokenize(src):
    tokens, i, line, n = [], 0, 1, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1; i += 1; continue
        if c in " \t\r;":
            i += 1; continue
        if c == "،":  # Arabic comma acts as ,
            tokens.append(Token(",", ",", line)); i += 1; continue
        if c == "#":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            # نقطة عشرية بس لو بعدها رقم (عشان 1..3 مدى مش رقم)
            if j + 1 < n and src[j] == "." and src[j + 1].isdigit():
                j += 1
                while j < n and src[j].isdigit():
                    j += 1
            text = src[i:j]
            try:
                val = float(text) if "." in text else int(text)
            except ValueError:
                raise SahlError(f"رقم غلط: {text}", line)
            tokens.append(Token("NUMBER", val, line)); i = j; continue
        if c in "\"'":
            quote, j, buf = c, i + 1, []
            while j < n and src[j] != quote:
                if src[j] == "\\" and j + 1 < n:
                    esc = src[j + 1]
                    buf.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"',
                                "'": "'", "$": ESCAPED_DOLLAR}.get(esc, esc))
                    j += 2
                else:
                    if src[j] == "\n":
                        line += 1
                    buf.append(src[j]); j += 1
            if j >= n:
                raise SahlError("نص مش مقفول بعلامة تنصيص", line)
            tokens.append(Token("STRING", "".join(buf), line)); i = j + 1; continue
        if c.isalpha() or c == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            tokens.append(Token(KEYWORDS.get(word, "IDENT"), word, line)); i = j; continue
        three = src[i:i + 3]
        if three in _MULTI:
            tokens.append(Token(_MULTI[three], three, line)); i += 3; continue
        two = src[i:i + 2]
        if two in _MULTI:
            tokens.append(Token(_MULTI[two], two, line)); i += 2; continue
        if c in "+-*/%(){}[],:=<>!.؟?@":
            # ؟ العربية = ? (نوع قابل للفراغ: نص؟)
            tokens.append(Token("?" if c == "؟" else c, c, line))
            i += 1; continue
        raise SahlError(f"حرف مش مفهوم: {c!r}", line)
    tokens.append(Token("EOF", None, line))
    return tokens
