"""موجة M — مراجعة/مترجم/قلب اللغة.

ثلاث طبقات فوق AST الحالي من غير تغيير دلالات أي برنامج سليم:

1. مراجعة ثابتة (review): تشخيصات مرقمة M001.. بأخطاء مؤكدة
   (مفتاح قاموس مكرر، حالة طابق مكررة/مش هتتوصل، عملية حرفية مستحيلة، رجوع حرفي مخالف
   للنوع المعلن) وتحذيرات (اسم مش معروف مع اقتراح، متغير
   محلي مش مستخدم، تعيين لنفسه، شرط ثابت غير منطقي، تعيين
   لمتغير الحلقة، كتلة امسك فاضية...) ومعلومات صيانة (تداخل
   عميق، دالة طويلة، معاملات كتير). الأخطاء المؤكدة بس هي
   اللي بتدخل semantic.analyze عن طريق check_wave_m؛ الباقي
   للمراجعة/المحرر (sahlc review) فمبيكسرش بناء قائم.

2. محسن تعبيرات (optimizer): طي ثوابت حرفية بنفس دلالات
   المفسر بالظبط (قسمة صفر و** المستحيلة مابتتطويش فالخطأ
   بيظهر وقت التشغيل بسطرها، و/او بقصر الدائرة، إلفيس/ثلاثي
   حرفي، دمج أجزاء تضمين حرفية). اختياري: fold_stmts بيرجع
   AST جديد ومبيعدلش الأصلي.

3. مقاييس (metrics): عدّادات جمل/دوال/أصناف وأعمق تداخل
   وأطول دالة وتعقيد تقريبي لكل دالة — لتقارير المراجعة.
"""
import math
from dataclasses import dataclass, field

from .ast_utils import child_blocks, stmt_exprs, stmt_extras, stmt_line
from .errors import SahlError, did_you_mean

# أكواد التشخيص (ثابتة: متغيرش معنى كود منشور)
CODES = {
    "M001": "مفتاح مكرر في قاموس حرفي",
    "M002": "حالة طابق حرفية مكررة",
    "M003": "حالة طابق مش هتتوصل أبداً",
    "M004": "تعيين المتغير لنفسه",
    "M005": "قسمة/باقي على صفر حرفي",
    "M006": "انتظر على قيمة حرفية",
    "M007": "عملية حرفية مستحيلة النوع",
    "M008": "رجوع حرفي مخالف للنوع المعلن",
    "M009": "تجاوز دالة بعدد معاملات مختلف",
    "M010": "اسم مش معروف",
    "M011": "شرط ثابت غير منطقي",
    "M012": "كتلة امسك/اخيرا فاضية",
    "M013": "ارمي قيمة حرفية غريبة",
    "M014": "تداخل عميق",
    "M015": "تعيين لمتغير الحلقة جوه الحلقة",
    "M016": "إعلان بيغطي دالة مدمجة",
    "M017": "هدف مكرر في تفكيك تعيين",
    "M018": "مقارنة متسلسلة ملتبسة",
    "M019": "مقارنة بفاضي بـ ==/!=",
    "M020": "كود مش هيتوصل له بعد خروج",
    "M021": "متغير محلي مش مستخدم",
    "M022": "دالة طويلة/معاملات كتير",
    "M023": "شرط ثابت دايماً",
}

# الأخطاء المؤكدة اللي بتمنع البناء (semantic.analyze)
_ERROR_CODES = frozenset(
    ("M001", "M002", "M003", "M005", "M007", "M008"))


@dataclass
class Diagnostic:
    code: str
    severity: str            # error | warning | info
    line: int
    message: str
    hint: str = ""
    column: int = None
    filename: str = None

    def to_dict(self):
        return {"code": self.code, "severity": self.severity,
                "line": self.line, "column": self.column,
                "file": self.filename, "message": self.message,
                "hint": self.hint, "title": CODES.get(self.code, "")}

    def __str__(self):
        where = f"{self.filename}:" if self.filename else ""
        text = f"{where}سطر {self.line}: [{self.code}] {self.message}"
        return text + (f" — {self.hint}" if self.hint else "")


def format_diagnostic(source, diag):
    """تشخيص مع سطر المصدر وسهم تحت الموضع (للطرفية/المحرر).

    diag ممكن يكون Diagnostic أو SahlError. السهم بيتحسب بعدد
    الحروف قبل العمود (تقريبي مع العربي RTL لكنه ثابت ومفهوم).
    """
    line = getattr(diag, "line", None) or 1
    column = getattr(diag, "column", None)
    lines = (source or "").splitlines()
    text = str(diag)
    if 1 <= line <= len(lines):
        src_line = lines[line - 1].rstrip()
        out = [text, f"  {line} | {src_line}"]
        if column and column > 1:
            out.append("  " + " " * len(str(line)) + " | "
                       + " " * (column - 1) + "^")
        return "\n".join(out)
    return text


# ---------------- قيم حرفية ----------------

def literal_value(node):
    """قيمة Python لعقدة حرفية قياسية أو (False, None) لو مش حرفية.
    يرجع (True, قيمة) للحرفي — عشان فاضي نفسه قيمة صالحة."""
    if type(node) is not tuple or not node:
        return (False, None)
    kind = node[0]
    if kind == "num":
        return (True, node[1])
    if kind == "str":
        return (True, node[1])
    if kind == "bool":
        return (True, bool(node[1]))
    if kind == "null":
        return (True, None)
    if kind == "unary" and node[1] == "-":
        ok, value = literal_value(node[2])
        if ok and isinstance(value, (int, float)) \
                and not isinstance(value, bool):
            return (True, -value)
    return (False, None)


def _type_name(value):
    if value is None:
        return "فاضي"
    if isinstance(value, bool):
        return "منطقي"
    if isinstance(value, (int, float)):
        return "رقم"
    if isinstance(value, str):
        return "نص"
    if isinstance(value, list):
        return "قائمة"
    if isinstance(value, dict):
        return "قاموس"
    return "اي"


def truthy_value(value):
    """حقيقة سهل: غلط/فاضي/صفر/نص فاضي/قائمة فاضية بس كاذبة
    (قاموس فاضي صادق — زي المفسر بالظبط)."""
    if value is None or value is False:
        return False
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value != 0
    if isinstance(value, (str, list)):
        return len(value) > 0
    return True


def _fmt_scalar(value):
    """نص قيمة قياسية زي fmt المفسر (لدمج نص + حرفي)."""
    if value is None:
        return "فاضي"
    if value is True:
        return "صح"
    if value is False:
        return "غلط"
    if isinstance(value, float) and value.is_integer() \
            and abs(value) < 1e16:
        return str(int(value))
    return str(value)


def _literal_node(value, line):
    if value is None:
        return ("null", line)
    if isinstance(value, bool):
        return ("bool", value, line)
    if isinstance(value, (int, float)):
        return ("num", value, line)
    if isinstance(value, str):
        return ("str", value, line)
    return None


# ---------------- المحسن: طي الثوابت ----------------

_MAX_FOLD_SEQ = 10000     # سقف تكرار/دمج حرفي (ذاكرة وقت التحليل)
_MAX_FOLD_POW_BITS = 1024


def _fold_binop(op, a, b):
    """(True, قيمة) لو العملية الحرفية آمنة الطي بنفس دلالات
    _binop في المفسر؛ (False, None) لو هترمي وقت التشغيل أو
    ناتجها مش قياسي — الخطأ يفضل يظهر بسطره وقت التشغيل."""
    try:
        if op == "and":
            return (True, b if truthy_value(a) else a)
        if op == "or":
            return (True, a if truthy_value(a) else b)
        if op == "+":
            if isinstance(a, str) or isinstance(b, str):
                if isinstance(a, (list, dict)) or \
                        isinstance(b, (list, dict)):
                    return (False, None)
                text = _fmt_scalar(a) + _fmt_scalar(b)
                return (True, text) if len(text) <= _MAX_FOLD_SEQ \
                    else (False, None)
            if isinstance(a, bool) or isinstance(b, bool):
                return (True, a + b)
            if isinstance(a, (int, float)) and \
                    isinstance(b, (int, float)):
                return (True, a + b)
            return (False, None)
        if op in ("-", "*"):
            if isinstance(a, str) or isinstance(b, str):
                if op == "*" and isinstance(a, str) \
                        and type(b) is int and 0 <= b \
                        and len(a) * b <= _MAX_FOLD_SEQ:
                    return (True, a * b)
                if op == "*" and isinstance(b, str) \
                        and type(a) is int and 0 <= a \
                        and len(b) * a <= _MAX_FOLD_SEQ:
                    return (True, b * a)
                return (False, None)
            if isinstance(a, (int, float)) and \
                    isinstance(b, (int, float)):
                return (True, a - b if op == "-" else a * b)
            return (False, None)
        if op == "**":
            if isinstance(a, bool) or isinstance(b, bool) or \
                    not isinstance(a, (int, float)) or \
                    not isinstance(b, (int, float)):
                return (False, None)
            if a == 0 and b < 0:
                return (False, None)
            if a < 0 and isinstance(b, float) and not b.is_integer():
                return (False, None)
            if abs(a) > 1 and b > 0 and \
                    b * math.log2(abs(a)) > _MAX_FOLD_POW_BITS:
                return (False, None)
            r = a ** b
            if isinstance(r, complex):
                return (False, None)
            return (True, int(r) if isinstance(r, float)
                    and r.is_integer() else r)
        if op in ("/", "//", "%"):
            if not isinstance(a, (int, float)) or \
                    not isinstance(b, (int, float)) or b == 0:
                return (False, None)
            if op == "/":
                r = a / b
                return (True, int(r) if isinstance(r, float)
                        and r.is_integer() else r)
            return (True, a // b if op == "//" else a % b)
        if op in ("==", "!="):
            # مساواة سهل صارمة النوع: 1 مش صح، بس 1 == 1.0
            if isinstance(a, bool) != isinstance(b, bool):
                eq = False
            elif type(a) is not type(b) and not (
                    isinstance(a, (int, float))
                    and isinstance(b, (int, float))):
                eq = False
            else:
                eq = a == b
            return (True, eq if op == "==" else not eq)
        if op in ("<", ">", "<=", ">="):
            if isinstance(a, bool) or isinstance(b, bool):
                return (False, None)
            if not (isinstance(a, (int, float))
                    and isinstance(b, (int, float))) and not (
                    isinstance(a, str) and isinstance(b, str)):
                return (False, None)
            return (True, {"<": a < b, ">": a > b,
                           "<=": a <= b, ">=": a >= b}[op])
        if op in ("&", "|", "^", "<<", ">>"):
            def _int(v):
                if isinstance(v, bool):
                    return int(v)
                if isinstance(v, int):
                    return v
                if isinstance(v, float) and v.is_integer():
                    return int(v)
                return None
            x, y = _int(a), _int(b)
            if x is None or y is None:
                return (False, None)
            if op in ("&", "|", "^") and isinstance(a, bool) \
                    and isinstance(b, bool):
                # منطقي ^ منطقي = منطقي في المفسر، مش رقم
                return (True, {"&": a & b, "|": a | b, "^": a ^ b}[op])
            if op in ("<<", ">>") and not 0 <= y <= 4096:
                return (False, None)
            return (True, {"&": x & y, "|": x | y, "^": x ^ y,
                           "<<": x << y, ">>": x >> y}[op])
        if op == "in":
            if isinstance(a, str) and isinstance(b, str):
                return (True, a in b)
            return (False, None)
    except (ArithmeticError, ValueError, OverflowError):
        return (False, None)
    return (False, None)


def _fold_expr(node, stats):
    """يطوي عقدة تعبير واحدة (أولادها مطويين قبلها)."""
    if type(node) is not tuple or not node:
        return node
    kind = node[0]
    line = node[-1] if isinstance(node[-1], int) else 1
    if kind == "bin" and len(node) >= 4:
        op, left, right = node[1], node[2], node[3]
        # قصر دائرة: الطرف التاني مايتقييمش أصلاً لو الأول حسم
        if op in ("and", "or"):
            ok, value = literal_value(left)
            if ok:
                decided = truthy_value(value)
                if (op == "and" and not decided) or \
                        (op == "or" and decided):
                    stats[0] += 1
                    return left
                stats[0] += 1
                return right
            return node
        ok_a, a = literal_value(left)
        ok_b, b = literal_value(right)
        if ok_a and ok_b:
            ok, value = _fold_binop(op, a, b)
            if ok:
                folded = _literal_node(value, line)
                if folded is not None:
                    stats[0] += 1
                    return folded
        # قائمة حرفية + قائمة حرفية = قائمة واحدة (عناصرها
        # تعبيراتها مطوية، وكل تقييم بيبني قائمة جديدة زي الأصل)
        if op == "+" and left[0] == "list" and right[0] == "list" \
                and len(left[1]) + len(right[1]) <= _MAX_FOLD_SEQ:
            stats[0] += 1
            return ("list", list(left[1]) + list(right[1]), line)
        if op == "in" and ok_a and right[0] == "list":
            values = [literal_value(item) for item in right[1]]
            if all(ok for ok, _v in values):
                stats[0] += 1
                found = any(_fold_binop("==", a, v)[1]
                            for _ok, v in values)
                return ("bool", found, line)
        return node
    if kind == "unary" and len(node) >= 3:
        ok, value = literal_value(node[2])
        if not ok:
            # مش مش س = حقيقة س... مفيش عقدة تحويل منطقي، فلا طي
            return node
        op = node[1]
        if op == "NOT" or op == "!":
            stats[0] += 1
            return ("bool", not truthy_value(value), line)
        if op == "-" and isinstance(value, (int, float)):
            stats[0] += 1
            return ("num", -value, line)
        if op == "~" and isinstance(value, (int, bool)):
            stats[0] += 1
            return ("num", ~int(value), line)
        return node
    if kind == "ternary" and len(node) >= 4:
        ok, value = literal_value(node[1])
        if ok:
            stats[0] += 1
            return node[2] if truthy_value(value) else node[3]
        return node
    if kind == "elvis" and len(node) >= 3:
        ok, value = literal_value(node[1])
        if ok:
            stats[0] += 1
            return node[2] if value is None else node[1]
        return node
    if kind == "interp" and len(node) >= 2:
        parts, merged, changed = [], [], False
        for part in node[1]:
            if isinstance(part, str):
                merged.append(part)
                continue
            ok, value = literal_value(part)
            if ok and not isinstance(value, (list, dict)):
                merged.append(_fmt_scalar(value))
                changed = True
                continue
            if merged:
                parts.append("".join(merged)); merged = []
            parts.append(part)
        if merged:
            parts.append("".join(merged))
        if not changed:
            return node
        stats[0] += 1
        if all(isinstance(p, str) for p in parts):
            return ("str", "".join(parts), line)
        return ("interp", parts, line)
    if kind == "index" and len(node) >= 3:
        # نص حرفي[رقم حرفي] و قائمة حرفية[رقم] — بس لو العنصر
        # نفسه حرفي (غير كده التقييم الجانبي للعناصر بيضيع)
        ok_key, key = literal_value(node[2])
        if type(key) is int:
            ok_obj, obj = literal_value(node[1])
            if ok_obj and isinstance(obj, str) \
                    and -len(obj) <= key < len(obj):
                stats[0] += 1
                return ("str", obj[key], line)
            if node[1][0] == "list":
                items = node[1][1]
                if -len(items) <= key < len(items) and all(
                        literal_value(item)[0] for item in items):
                    stats[0] += 1
                    return items[key]
    return node


def _transform(node, stats):
    if type(node) is list:
        return [_transform(item, stats) for item in node]
    if type(node) is dict:
        return {k: _transform(v, stats) for k, v in node.items()}
    if type(node) is tuple:
        rebuilt = tuple(_transform(part, stats) for part in node)
        return _fold_expr(rebuilt, stats)
    return node


def fold_stmts(stmts):
    """(AST جديد مطوي الثوابت، عدد الطيات). الأصلي مبيتلمسش.

    الطي تعبيرات بس: مفيش حذف جمل/فروع (تعريفات جوه فرع ميت
    ممكن تكون مرجعية في codegen)، ومفيش طي لعملية هترمي.
    """
    stats = [0]
    folded = [_transform(stmt, stats) for stmt in stmts]
    result = type(stmts)(folded) if isinstance(stmts, list) else folded
    if hasattr(stmts, "strict"):
        result.strict = stmts.strict
    return result, stats[0]


def fold_expr(node):
    """يطوي تعبيراً واحداً ويرجع (العقدة الجديدة، عدد الطيات)."""
    stats = [0]
    return _transform(node, stats), stats[0]


# ---------------- المراجعة الثابتة ----------------

_KNOWN_CACHE = None
_BUILTIN_CACHE = None


def _builtin_only_names():
    """المدمجات الحقيقية بس (لـM016 تغطية مدمجة) — مش أسماء
    المكتبات، فمتغير «أ» مش بيغطي حاجة."""
    global _BUILTIN_CACHE
    if _BUILTIN_CACHE is None:
        try:
            from .tools import builtin_names
            _BUILTIN_CACHE = frozenset(builtin_names())
        except Exception:
            _BUILTIN_CACHE = frozenset()
    return _BUILTIN_CACHE


def _known_names():
    """أسماء معروفة عالمياً: مدمجات المفسر + دوال المكتبة
    القياسية + وحداتها. متكاشة (بناء مفسر مرة واحدة)."""
    global _KNOWN_CACHE
    if _KNOWN_CACHE is None:
        names = {"نفسه", "this", "الأب", "فوق", "super", "_"}
        try:
            from .tools import builtin_names
            names.update(builtin_names())
        except Exception:
            pass
        try:
            from .stdlib_registry import (FUNCTION_DOCS, STDLIB_MODULES,
                                          make_modules)
            names.update(FUNCTION_DOCS)
            names.update(STDLIB_MODULES)
            for module in make_modules().values():
                if isinstance(module, dict):
                    names.update(module)
        except Exception:
            pass
        # مكتبات stdlib/*.sahl (موجات 37+): أسماؤها بتيجي
        # بالاستيراد، فمن غيرها فحص المجهول بيصرخ على كل نداء
        try:
            import glob
            import os
            import re
            root = os.path.dirname(os.path.dirname(
                os.path.abspath(__file__)))
            decl = re.compile(
                r"^\s*(?:غير_متزامن\s+)?(?:دالة|fun|function|صنف|"
                r"class|واجهة|تعداد|صنف_بيانات|متغير|ثابت|let|"
                r"const)\s+([^\s=:(،,]+)", re.M)
            for path in glob.glob(os.path.join(root, "stdlib",
                                               "*.sahl")):
                with open(path, encoding="utf-8") as fh:
                    names.update(decl.findall(fh.read()))
                names.add(os.path.splitext(
                    os.path.basename(path))[0])
        except Exception:
            pass
        _KNOWN_CACHE = frozenset(names)
    return _KNOWN_CACHE


def _declared_names(stmts):
    """كل اسم معلن في أي حتة في الملف (متغير/دالة/صنف/معامل/
    حلقة/امسك/ربط نمط/حقل) — أساس فحص الاسم المجهول من غير
    إيجابيات كاذبة من نطاقات الواجهة الديناميكية."""
    names = set()

    def walk(node):
        if type(node) is list:
            for item in node:
                walk(item)
            return
        if type(node) is dict:
            for value in node.values():
                walk(value)
            return
        if type(node) is not tuple or not node:
            return
        kind = node[0]
        if kind in ("let", "fun", "class", "type_alias") \
                and len(node) > 1 and isinstance(node[1], str):
            names.add(node[1])
        if kind == "fun" and len(node) > 2:
            names.update(p for p in node[2] if isinstance(p, str))
        if kind == "lambda" and len(node) > 1:
            names.update(p for p in node[1] if isinstance(p, str))
        if kind in ("for_in", "for_range") and len(node) > 1:
            names.add(node[1])
        if kind == "try" and len(node) > 2 and node[2]:
            names.add(node[2])
        if kind == "let_multi":
            names.update(t[0] for t in node[2] if t[0])
        if kind == "class":
            for member in node[2]:
                if isinstance(member, tuple) and len(member) > 1 \
                        and member[0] in ("let", "fun"):
                    names.add(member[1])
            for mname, _v in stmt_extras(node).get("enum_members", []):
                names.add(mname)
        if kind == "match":
            for patterns, _guard, _body in node[2]:
                for pattern in patterns:
                    _pattern_binds(pattern, names)
        for part in node[1:]:
            walk(part)

    walk(list(stmts))
    return names


def _pattern_binds(pattern, out):
    if type(pattern) is not tuple or not pattern:
        return
    if pattern[0] == "bind" and len(pattern) > 1:
        out.add(pattern[1])
    for part in pattern[1:]:
        if type(part) is list:
            for item in part:
                _pattern_binds(item, out)
        elif type(part) is tuple:
            _pattern_binds(part, out)


def _var_uses(node, out):
    if type(node) is list:
        for item in node:
            _var_uses(item, out)
    elif type(node) is dict:
        for value in node.values():
            _var_uses(value, out)
    elif type(node) is tuple and node:
        if node[0] == "var" and len(node) > 1:
            out.add(node[1])
        for part in node[1:]:
            _var_uses(part, out)


def _pattern_targets(pattern):
    targets = []
    for target, _key, _rest in pattern[2]:
        if target is None:
            continue
        if target[0] == "ptarget":
            targets += _pattern_targets(target)
        else:
            targets.append(target)
    return targets


class _Reviewer:
    def __init__(self, stmts, filename=None):
        self.stmts = stmts
        self.filename = filename
        self.diags = []
        self.declared = _declared_names(stmts)
        self.known = _known_names() | self.declared
        self._unknown_seen = set()
        self._fun_class_names = {
            s[1] for s in _all_stmts(stmts)
            if s[0] in ("fun", "class") and len(s) > 1}
        self._classes = {s[1]: s for s in _all_stmts(stmts)
                         if s[0] == "class"}

    def add(self, code, severity, line, message, hint=""):
        self.diags.append(Diagnostic(
            code, severity, int(line or 1), message, hint,
            filename=self.filename))

    # ---- تعبيرات ----
    def expr(self, node, ctx):
        if type(node) is list:
            for item in node:
                self.expr(item, ctx)
            return
        if type(node) is dict:
            for value in node.values():
                self.expr(value, ctx)
            return
        if type(node) is not tuple or not node:
            return
        kind = node[0]
        line = node[-1] if isinstance(node[-1], int) else ctx["line"]
        if kind == "lambda":
            extras = stmt_extras(node)
            for default in extras.get("param_defaults", {}).values():
                self.expr(default, ctx)
            inner = dict(ctx, loop_vars=(), return_type=None,
                         in_function=True)
            self.block(node[2], inner)
            return
        if kind == "scope_expr":
            self.block(node[1], dict(ctx))
            return
        if kind == "var":
            name = node[1]
            if name not in self.known \
                    and not name.startswith("__") \
                    and name not in self._unknown_seen:
                self._unknown_seen.add(name)
                self.add("M010", "warning", line,
                         f"الاسم «{name}» مش معروف — مش معلن في "
                         f"الملف ولا دالة مدمجة"
                         + did_you_mean(name, self.known),
                         "عرفه بـ «متغير»/«دالة» أو صحح الاسم")
            return
        if kind == "await":
            ok, _v = literal_value(node[1])
            if ok:
                self.add("M006", "warning", line,
                         "«انتظر» على قيمة حرفية مالوش لازمة — "
                         "القيمة جاهزة أصلاً")
        if kind == "dict":
            seen = {}
            for key_node, _value in node[1]:
                ok, key = literal_value(key_node)
                if not ok or isinstance(key, (list, dict)):
                    continue
                norm = ("num", float(key)) if isinstance(
                    key, (int, float)) and not isinstance(key, bool) \
                    else (_type_name(key), key)
                if norm in seen:
                    self.add("M001", "error", line,
                             f"مفتاح «{key}» مكرر في القاموس "
                             f"(الأول في سطر {seen[norm]}) — "
                             f"القيمة الأخيرة هي اللي هتفضل")
                else:
                    seen[norm] = line
        if kind == "bin" and len(node) >= 4:
            self._bin_checks(node, ctx, line)
        if kind == "unary" and len(node) >= 3:
            ok, value = literal_value(node[2])
            if ok and node[1] == "-" and not isinstance(
                    value, (int, float)):
                self.add("M007", "error", line,
                         f"عكس إشارة «{_type_name(value)}» حرفي "
                         f"مستحيل — «-» للأرقام بس")
            if ok and node[1] == "~" and not isinstance(
                    value, (int, bool)):
                self.add("M007", "error", line,
                         f"«~» على «{_type_name(value)}» حرفي "
                         f"مستحيل — لعدد صحيح بس")
        if kind == "ternary" and len(node) >= 4:
            ok, value = literal_value(node[1])
            if ok and not isinstance(value, bool):
                self.add("M011", "warning", line,
                         f"شرط الثلاثي ثابت «{_type_name(value)}» "
                         f"مش منطقي — اكتب صح/غلط أو شرط حقيقي")
        for part in node[1:]:
            self.expr(part, ctx)

    def _bin_checks(self, node, ctx, line):
        op, left, right = node[1], node[2], node[3]
        ok_a, a = literal_value(left)
        ok_b, b = literal_value(right)
        if op in ("/", "//", "%") and ok_b and b == 0 \
                and isinstance(b, (int, float)):
            self.add("M005", "error", line,
                     f"«{op}» على صفر حرفي — هتقع وقت التشغيل أكيد",
                     "احمِ المقام بشرط أو قيمة بديلة بـ ؟:")
            return
        if op in ("==", "!=") and (ok_a and a is None
                                    or ok_b and b is None):
            self.add("M019", "info", line,
                     f"مقارنة بفاضي بـ «{op}» — أوضح وأأمن "
                     f"بـ «؟:» أو «؟.» حسب قصدك")
        if op in ("<", ">", "<=", ">="):
            if isinstance(left, tuple) and left[0] == "bin" \
                    and left[1] in ("<", ">", "<=", ">=", "==", "!="):
                self.add("M018", "info", line,
                         "مقارنة متسلسلة ملتبسة — الناتج المنطقي "
                         "بيتقارن تاني؛ اكتبها بـ «و» صريحة")
            if ok_a and ok_b:
                comparable = (
                    isinstance(a, (int, float))
                    and isinstance(b, (int, float))
                    and not isinstance(a, bool)
                    and not isinstance(b, bool)) or (
                    isinstance(a, str) and isinstance(b, str))
                if not comparable:
                    self.add("M007", "error", line,
                             f"مقارنة «{_type_name(a)}» بـ "
                             f"«{_type_name(b)}» حرفياً مستحيلة "
                             f"— «{op}» لرقمين أو نصين")
        if ok_a and ok_b:
            if op == "-" and (isinstance(a, str)
                              or isinstance(b, str)):
                self.add("M007", "error", line,
                         "طرح نص حرفي مستحيل — «-» للأرقام "
                         "(الدمج بـ «+»)")
            if op == "%" and (isinstance(a, str)
                              or isinstance(b, str)):
                self.add("M007", "error", line,
                         "«%» باقي قسمة للأرقام بس، مش للنصوص")
            if op == "in" and not isinstance(b, (str, list, dict)):
                self.add("M007", "error", line,
                         f"«في» على «{_type_name(b)}» حرفي "
                         f"مستحيلة — محتاجة نص/قائمة/قاموس")
            if op == "**" and isinstance(a, (int, float)) \
                    and isinstance(b, (int, float)) \
                    and not isinstance(a, bool) \
                    and not isinstance(b, bool):
                if a == 0 and b < 0:
                    self.add("M007", "error", line,
                             "صفر بأس سالب مالوش ناتج حرفياً")
                elif a < 0 and isinstance(b, float) \
                        and not b.is_integer():
                    self.add("M007", "error", line,
                             "عدد سالب بأس كسري مالوش ناتج حقيقي")

    # ---- جمل ----
    def block(self, stmts, ctx):
        dead = None
        for stmt in stmts or []:
            if type(stmt) is not tuple or not stmt:
                continue
            if dead is not None:
                self.add("M020", "warning", stmt_line(stmt),
                         f"كود مش هيتوصل له أبداً (بعد «{dead}» "
                         f"في نفس الكتلة)")
                dead = None
            if stmt[0] in ("return", "throw", "break", "continue"):
                dead = {"return": "رجع", "throw": "ارمي",
                        "break": "اقطع", "continue": "كمل"}[stmt[0]]
            self.stmt(stmt, ctx)

    def stmt(self, stmt, ctx):
        kind, line = stmt[0], stmt_line(stmt)
        ctx = dict(ctx, line=line)
        extras = stmt_extras(stmt)
        if kind == "fun":
            params = [p for p in stmt[2] if isinstance(p, str)]
            if len(params) > 7:
                self.add("M022", "info", line,
                         f"دالة «{stmt[1]}» ليها {len(params)} "
                         f"معامل — فكر تجمعهم في قاموس/صنف بيانات")
            body_len = len(stmt[3] or [])
            if body_len > 80:
                self.add("M022", "info", line,
                         f"دالة «{stmt[1]}» طويلة ({body_len} جملة "
                         f"مباشرة) — قسمها دوال أصغر")
            for default in extras.get("param_defaults", {}).values():
                self.expr(default, ctx)
            inner = dict(ctx, loop_vars=(), in_function=True,
                         return_type=extras.get("return_type"),
                         depth=0)
            self._unused_locals(stmt, line)
            self.block(stmt[3], inner)
            return
        if kind == "class":
            self._override_checks(stmt, line)
            for member in stmt[2]:
                self.stmt(member, dict(ctx, depth=0))
            for _name, value in extras.get("enum_members", []):
                if value is not None:
                    self.expr(value, ctx)
            return
        if kind == "match":
            self.expr(stmt[1], ctx)
            seen_lits, wildcard_line = {}, None
            for patterns, guard, body in stmt[2]:
                if wildcard_line is not None:
                    self.add("M003", "error", line,
                             f"حالة طابق بعد حالة شاملة في سطر "
                             f"{wildcard_line} — مش هتتوصل أبداً، "
                             f"انقل الشاملة آخر حاجة")
                for pattern in patterns:
                    if pattern[0] == "lit":
                        ok, value = literal_value(pattern[1])
                        if ok:
                            norm = (_type_name(value), value) \
                                if not isinstance(value, (int, float)) \
                                or isinstance(value, bool) else \
                                ("num", float(value))
                            if norm in seen_lits and guard is None:
                                self.add(
                                    "M002", "error", line,
                                    f"حالة «{value}» مكررة في "
                                    f"الطابق (الأولى في سطر "
                                    f"{seen_lits[norm]}) — التانية "
                                    f"مش هتتنفذ")
                            seen_lits.setdefault(norm, line)
                    elif pattern[0] in ("wildcard", "bind") \
                            and guard is None:
                        wildcard_line = line
                if guard is not None:
                    self.expr(guard, ctx)
                self.block(body, dict(ctx, depth=ctx["depth"] + 1))
            return
        if kind in ("if", "while"):
            ok, value = literal_value(stmt[1])
            if ok:
                if isinstance(value, bool):
                    self.add("M023", "warning", line,
                             "شرط ثابت دايماً "
                             + ("صح" if value else "غلط")
                             + " — الفرع التاني مش هيتنفذ أبداً")
                else:
                    self.add("M011", "warning", line,
                             f"شرط ثابت «{_type_name(value)}» مش "
                             f"منطقي — اكتب صح/غلط أو شرط حقيقي")
        if kind == "try":
            if stmt[3] is not None and not stmt[3]:
                self.add("M012", "warning", line,
                         "كتلة «امسك» فاضية — الخطأ بيتبتلع بصمت؛ "
                         "سجله أو عالجه أو شيل الحاول")
            if stmt[4] is not None and not stmt[4]:
                self.add("M012", "info", line,
                         "كتلة «اخيرا» فاضية — شيلها")
        if kind == "throw":
            ok, value = literal_value(stmt[1])
            if ok and (value is None or isinstance(value, bool)):
                self.add("M013", "info", line,
                         f"«ارمي» {_type_name(value)} حرفي — "
                         f"رسالة نصية أوضح للي هيمسك الخطأ")
        if kind == "return" and ctx.get("return_type") \
                and stmt[1] is not None:
            self._return_type_check(stmt, ctx, line)
        if kind == "assign":
            target, op, value = stmt[1], stmt[2], stmt[3]
            if op == "=" and target[0] == "var" \
                    and isinstance(value, tuple) \
                    and value[0] == "var" and value[1] == target[1]:
                self.add("M004", "warning", line,
                         f"«{target[1]} = {target[1]}» تعيين "
                         f"لنفسه مالوش أثر")
            if target[0] == "var" and target[1] in ctx["loop_vars"]:
                self.add("M015", "warning", line,
                         f"تعيين لمتغير الحلقة «{target[1]}» جوه "
                         f"الحلقة — مش بيأثر على التكرار الجاي؛ "
                         f"استخدم متغير تاني لو ده قصدك")
        if kind == "assign_pattern":
            names = [t[1] for t in _pattern_targets(stmt[1])
                     if t[0] == "var"]
            for name in sorted({n for n in names
                                if names.count(n) > 1}):
                self.add("M017", "warning", line,
                         f"الهدف «{name}» مكرر في التفكيك — "
                         f"القيمة الأخيرة هي اللي هتفضل")
        if kind == "let" and stmt[1] in _builtin_only_names() \
                and stmt[1] not in self.declared - {stmt[1]}:
            # إعلان بيغطي مدمجة (بس لو الاسم مش معلن كدالة/صنف
            # في حتة تانية أصلاً — ده تكرار بيتمسك دلالياً)
            if stmt[1] not in self._fun_class_names:
                self.add("M016", "warning", line,
                         f"«{stmt[1]}» اسم دالة مدمجة — الإعلان "
                         f"ده بيغطيها في الملف كله")
        depth = ctx["depth"] + (1 if child_blocks(stmt) else 0)
        if depth > 6 and child_blocks(stmt):
            self.add("M014", "info", line,
                     f"تداخل عميق ({depth} مستويات) — استخرج "
                     f"دالة أو اعكس الشرط واخرج بدري")
        for expr in stmt_exprs(stmt):
            self.expr(expr, ctx)
        for child in child_blocks(stmt):
            inner = dict(ctx, depth=depth)
            if kind in ("for_in", "for_range"):
                inner["loop_vars"] = ctx["loop_vars"] + (stmt[1],)
            self.block(child, inner)

    def _return_type_check(self, stmt, ctx, line):
        hint = str(ctx["return_type"])
        nullable = hint.rstrip().endswith(("؟", "?"))
        bases = [part.strip().split("<")[0].rstrip("؟?").strip()
                 for part in hint.replace("،", "|").split("|")]
        ok, value = literal_value(stmt[1])
        if not ok:
            if isinstance(stmt[1], tuple) and stmt[1][0] == "list":
                value, ok = [], True
            elif isinstance(stmt[1], tuple) and stmt[1][0] == "dict":
                value, ok = {}, True
            else:
                return
        if value is None:
            if not nullable and "فاضي" not in bases \
                    and "اي" not in bases:
                self.add("M008", "error", line,
                         f"الدالة معلنة بترجع «{hint}» مش قابل "
                         f"للفراغ، بس بترجع فاضي حرفياً — اكتب "
                         f"{hint}؟ لو ممكن ترجع فاضي")
            return
        actual = _type_name(value)
        if actual not in bases and "اي" not in bases:
            self.add("M008", "error", line,
                     f"الدالة معلنة بترجع «{hint}» بس بترجع "
                     f"«{actual}» حرفياً")

    def _unused_locals(self, fun_stmt, line):
        used = set()
        _var_uses(fun_stmt[3], used)
        for stmt in _all_stmts(fun_stmt[3]):
            if stmt[0] == "let" and isinstance(stmt[1], str) \
                    and not stmt[1].startswith("_") \
                    and stmt[1] not in used:
                self.add("M021", "warning", stmt_line(stmt),
                         f"المتغير المحلي «{stmt[1]}» في دالة "
                         f"«{fun_stmt[1]}» معلن ومش مستخدم")

    def _override_checks(self, class_stmt, line):
        parent = stmt_extras(class_stmt).get("parent")
        if not parent:
            return
        classes = self._classes
        seen, ancestor = set(), classes.get(parent)
        parent_methods = {}
        while ancestor is not None and ancestor[1] not in seen:
            seen.add(ancestor[1])
            for member in ancestor[2]:
                if member[0] == "fun":
                    parent_methods.setdefault(member[1], member)
            ancestor = classes.get(
                stmt_extras(ancestor).get("parent"))
        for member in class_stmt[2]:
            if member[0] != "fun" or member[1] not in parent_methods:
                continue
            base = parent_methods[member[1]]
            mine = [p for p in member[2] if isinstance(p, str)]
            theirs = [p for p in base[2] if isinstance(p, str)]
            my_defaults = stmt_extras(member).get(
                "param_defaults", {})
            base_defaults = stmt_extras(base).get(
                "param_defaults", {})
            my_required = len(mine) - len(my_defaults)
            base_required = len(theirs) - len(base_defaults)
            if not (my_required <= base_required
                    and len(mine) >= len(theirs)):
                self.add("M009", "warning", stmt_line(member),
                         f"«{member[1]}» في «{class_stmt[1]}» "
                         f"بتاخد {len(mine)} معامل بينما الأصل "
                         f"في «{parent}» بياخد {len(theirs)} — "
                         f"نداءات الأب ممكن تقع على الابن")


def _all_stmts(stmts):
    out = []
    for stmt in stmts or []:
        if type(stmt) is not tuple or not stmt:
            continue
        out.append(stmt)
        for child in child_blocks(stmt):
            out += _all_stmts(child)
    return out


def review_stmts(stmts, filename=None):
    """كل تشخيصات المراجعة مرتبة بالسطر ثم الكود."""
    reviewer = _Reviewer(stmts, filename=filename)
    reviewer.block(list(stmts), {"loop_vars": (), "return_type": None,
                                 "in_function": False, "depth": 0,
                                 "line": 1})
    return sorted(reviewer.diags, key=lambda d: (d.line, d.code))


def review_source(source, filename=None):
    """مراجعة مصدر نصي: أخطاء تحليل متعددة (استرداد) + مراجعة.

    يرجع قائمة Diagnostic. خطأ التحليل كوده M000 وشدة error.
    """
    from .lexer import tokenize
    from .parser import Parser
    try:
        tokens = tokenize(source)
    except SahlError as exc:
        return [Diagnostic("M000", "error", exc.line or 1, exc.msg,
                           column=exc.column, filename=filename)]
    stmts, errors = Parser(tokens).parse_recover()
    diags = [Diagnostic("M000", "error", e.line or 1, e.msg,
                        column=e.column, filename=filename)
             for e in errors]
    diags += review_stmts(stmts, filename=filename)
    return sorted(diags, key=lambda d: (d.line, d.code))


def check_wave_m(stmts, errors):
    """الأخطاء المؤكدة بس لطبقة الدلالة (semantic.analyze)."""
    for diag in review_stmts(stmts):
        if diag.code in _ERROR_CODES and diag.severity == "error":
            errors.append(SahlError(diag.message, diag.line))


def review_report(source, filename=None):
    """تقرير مراجعة كامل JSON-قابل: تشخيصات + مقاييس + عدّادات."""
    diags = review_source(source, filename=filename)
    counts = {"error": 0, "warning": 0, "info": 0}
    for diag in diags:
        counts[diag.severity] = counts.get(diag.severity, 0) + 1
    return {"file": filename, "ok": counts["error"] == 0,
            "counts": counts,
            "diagnostics": [d.to_dict() for d in diags],
            "metrics": source_metrics(source)}


# ---------------- مقاييس ----------------

_BRANCH_KINDS = ("if", "while", "for_in", "for_range", "match",
                 "try", "ternary", "elvis")


def _complexity(stmts):
    """تعقيد تقريبي: 1 + فروع/حلقات/حالات/و-او في الجسم."""
    score = 1
    for stmt in _all_stmts(stmts):
        if stmt[0] in _BRANCH_KINDS:
            score += 1
        if stmt[0] == "match":
            score += len(stmt[2])
        for expr in stmt_exprs(stmt):
            stack = [expr]
            while stack:
                node = stack.pop()
                if type(node) is list:
                    stack += node
                elif type(node) is tuple and node:
                    if node[0] == "bin" and node[1] in ("and", "or"):
                        score += 1
                    if node[0] in ("ternary", "elvis"):
                        score += 1
                    stack += [p for p in node[1:]
                              if type(p) in (tuple, list)]
    return score


def stmts_metrics(stmts):
    """مقاييس AST: عدّادات وأعمق تداخل وأطول/أعقد دالة."""
    all_stmts = _all_stmts(stmts)
    functions = []
    for stmt in all_stmts:
        if stmt[0] == "fun":
            functions.append({
                "name": stmt[1], "line": stmt_line(stmt),
                "params": len([p for p in stmt[2]
                               if isinstance(p, str)]),
                "statements": len(_all_stmts(stmt[3])),
                "complexity": _complexity(stmt[3]),
            })

    def depth(block, level=0):
        best = level
        for stmt in block or []:
            if type(stmt) is tuple and stmt:
                for child in child_blocks(stmt):
                    best = max(best, depth(child, level + 1))
        return best

    return {
        "statements": len(all_stmts),
        "functions": len(functions),
        "classes": sum(1 for s in all_stmts if s[0] == "class"),
        "apps": sum(1 for s in all_stmts if s[0] == "app"),
        "imports": sum(1 for s in all_stmts if s[0] == "import"),
        "max_depth": depth(list(stmts)),
        "longest_function": max(functions,
                                key=lambda f: f["statements"],
                                default=None),
        "most_complex_function": max(functions,
                                     key=lambda f: f["complexity"],
                                     default=None),
        "function_details": sorted(
            functions, key=lambda f: -f["complexity"])[:20],
    }


def source_metrics(source):
    """مقاييس مصدر نصي (خطأ تحليل = مقاييس صفرية + علم)."""
    from .lexer import tokenize
    from .parser import Parser
    lines = (source or "").splitlines()
    base = {"lines": len(lines),
            "code_lines": sum(1 for ln in lines
                              if ln.strip()
                              and not ln.strip().startswith("#"))}
    try:
        stmts = Parser(tokenize(source)).parse()
    except Exception:
        return {**base, "parse_ok": False, "statements": 0,
                "functions": 0, "classes": 0, "apps": 0,
                "imports": 0, "max_depth": 0,
                "longest_function": None,
                "most_complex_function": None,
                "function_details": []}
    return {**base, "parse_ok": True, **stmts_metrics(stmts)}
