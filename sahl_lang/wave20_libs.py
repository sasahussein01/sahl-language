"""موجة 20 — مكتبات وتبعيات أعمق (wave7 of 12h mission).

- تداخل جافا مكتوب النوع: نداء أي صنف عام في مكتبة مربوطة
  (Maven/AAR) أو أندرويد/JDK من سهل بس، بصورة استنتاج وصورة
  مكتوبة بأنواع صريحة (runtime SahlJava.java بالانعكاس).
- المفسر: بيتحقق من الأسماء/الأنواع حرفياً ويرجع حالة صريحة
  «غير_متاح_في_المفسر» للنداءات (مفيش JVM جوه المفسر، ومفيش
  نجاح متفبرك)؛ صنف_جافا بيرجع مقبض متحقق منه.
- فحص دلالي: اسم صنف/دالة/أنواع حرفية غلط = خطأ عربي وقت
  الفحص قبل البناء، مش خطأ انعكاس وقت التشغيل.
موجة 33: دالة سهل بتتحول callback لأي واجهة SAM (دالة مجردة
واحدة) بـProxy — رد_جافا صراحة أو تلقائياً مكان معامل/حقل
واجهة SAM. حدود: الأصناف العامة بس، الواجهات متعددة الدوال
المجردة مرفوضة، وأصناف تنفيذ العمليات/الانعكاس ممنوعة.
"""
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE20_ARITY", "make_wave20_builtins", "check_wave20",
           "validate_class_name", "validate_type_name",
           "validate_method_name", "JAVA_TYPE_NAMES"]

_CLASS_RE = re.compile(
    r"^[A-Za-z_$][A-Za-z0-9_$]*(\.[A-Za-z_$][A-Za-z0-9_$]*)+$")
_METHOD_RE = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")
JAVA_TYPE_NAMES = (
    "long", "int", "double", "float", "boolean", "byte", "short",
    "char", "void", "نص", "string", "رقم", "number", "منطقي",
    "bool", "قائمة", "list", "قاموس", "map", "كائن", "object")


def _err(msg, line=None):
    raise SahlError(msg, line)


def validate_class_name(name, line=None):
    """اسم صنف كامل بالحزمة (java.lang.Math) أو اسم نوع مختصر."""
    if not isinstance(name, str) or not name.strip():
        _err("اسم صنف جافا لازم نص مش فاضي، مثال \"java.lang.Math\"",
             line)
    n = name.strip()
    if n in JAVA_TYPE_NAMES:
        return n
    if not _CLASS_RE.match(n):
        _err(f"اسم صنف جافا غلط «{name}» — لازم الاسم الكامل بالحزمة "
             "مثال \"java.lang.Math\" أو "
             "\"androidx.work.WorkManager\"", line)
    if n.startswith("java.lang.reflect.") or n in (
            "java.lang.Runtime", "java.lang.ProcessBuilder",
            "java.lang.System", "java.lang.ClassLoader",
            "java.lang.Thread"):
        _err(f"الصنف «{n}» ممنوع من تداخل سهل (تنفيذ عمليات/"
             "انعكاس) — استخدم واجهة سهل", line)
    return n


def validate_type_name(name, line=None):
    """نوع في موقّع مكتوب: بدائي/مختصر/صنف كامل/مصفوفة [] ."""
    if not isinstance(name, str) or not name.strip():
        _err("نوع الموقّع لازم نص، مثال \"long\" أو "
             "\"java.lang.String\"", line)
    n = name.strip()
    if n.endswith("[]"):
        validate_type_name(n[:-2], line)
        return n
    return validate_class_name(n, line)


def validate_method_name(name, line=None):
    if not isinstance(name, str) or not _METHOD_RE.match(name.strip()):
        _err(f"اسم دالة جافا غلط «{name}» — حروف لاتينية وأرقام و_ بس",
             line)
    return name.strip()


def _validate_types(types, line=None):
    if not isinstance(types, list):
        _err("أنواع الموقّع المكتوب قائمة نصوص، مثال "
             "[\"long\", \"long\"]", line)
    return [validate_type_name(t, line) for t in types]


def _validate_args(args, line=None):
    if args is None:
        return []
    if not isinstance(args, list):
        _err("وسائط نداء جافا قائمة، مثال جافا_ثابت(\"java.lang.Math\", "
             "\"max\", [3, 7])", line)
    return args


# (عربي, إنجليزي, دالة Java, أدنى, أقصى, نوع التحقق)
_SPECS = [
    ("صنف_جافا", "java_class", "classHandle", 1, 1, "class"),
    ("جافا_ثابت", "java_static", "callStatic", 2, 3, "static"),
    ("جافا_ثابت_مكتوب", "java_static_typed", "callStaticTyped",
     3, 4, "static_typed"),
    ("جافا_نادي", "java_call", "callInstance", 2, 3, "call"),
    ("جافا_نادي_مكتوب", "java_call_typed", "callInstanceTyped",
     3, 4, "call_typed"),
    ("جافا_انشئ", "java_new", "construct", 1, 2, "new"),
    ("جافا_انشئ_مكتوب", "java_new_typed", "constructTyped",
     2, 3, "new_typed"),
    ("جافا_حقل", "java_field", "getField", 2, 2, "field"),
    ("جافا_عين_حقل", "java_set_field", "setField", 3, 3, "set_field"),
    ("جافا_نوع", "java_type", "typeName", 1, 1, "any"),
    ("جافا_هل_من", "java_is", "isInstance", 2, 2, "is"),
    ("كتالوج_جافا", "java_catalog", "catalog", 1, 1, "class"),
    ("رد_جافا", "java_callback", "callback", 2, 2, "callback"),
    ("معلومات_رد_جافا", "java_sam_info", "samInfo", 1, 1, "sam_info"),
]

WAVE20_ARITY = {}
for _ar, _en, _java, _lo, _hi, _kind in _SPECS:
    WAVE20_ARITY[_ar] = (_lo, _hi, f"SahlJava.{_java}")
    WAVE20_ARITY[_en] = (_lo, _hi, f"SahlJava.{_java}")

_KIND = {ar: kind for ar, _e, _j, _l, _h, kind in _SPECS}
_KIND.update({en: kind for _a, en, _j, _l, _h, kind in _SPECS})


def _validate_call(kind, a, line):
    """تحقق مشترك مفسر/دلالي على قيم فعلية (مش عقد AST)."""
    if kind == "class":
        validate_class_name(a[0], line)
    elif kind in ("static", "call"):
        if kind == "static" and isinstance(a[0], str):
            validate_class_name(a[0], line)
        validate_method_name(a[1], line)
        if len(a) > 2:
            _validate_args(a[2], line)
    elif kind in ("static_typed", "call_typed"):
        if kind == "static_typed" and isinstance(a[0], str):
            validate_class_name(a[0], line)
        validate_method_name(a[1], line)
        _validate_types(a[2], line)
        if len(a) > 3:
            args = _validate_args(a[3], line)
            if len(args) != len(a[2]):
                _err(f"الموقّع المكتوب فيه {len(a[2])} نوع والوسائط "
                     f"{len(args)} — لازم يتطابقوا", line)
    elif kind == "new":
        if isinstance(a[0], str):
            validate_class_name(a[0], line)
        if len(a) > 1:
            _validate_args(a[1], line)
    elif kind == "new_typed":
        if isinstance(a[0], str):
            validate_class_name(a[0], line)
        _validate_types(a[1], line)
        if len(a) > 2:
            args = _validate_args(a[2], line)
            if len(args) != len(a[1]):
                _err(f"الموقّع المكتوب فيه {len(a[1])} نوع والوسائط "
                     f"{len(args)} — لازم يتطابقوا", line)
    elif kind in ("field", "set_field"):
        if isinstance(a[0], str):
            validate_class_name(a[0], line)
        validate_method_name(a[1], line)
    elif kind == "is":
        validate_class_name(a[1], line)
    elif kind in ("callback", "sam_info"):
        validate_class_name(a[0], line)


def make_wave20_builtins():
    """المفسر بيتحقق ويرجع حالة صريحة؛ التنفيذ الحقيقي في APK/JVM."""
    def unavailable(action):
        return {"ناجح": False, "ok": False,
                "سبب": "غير_متاح_في_المفسر",
                "reason": "unavailable_in_interpreter",
                "إجراء": action, "action": action,
                "بيئة": "مفسر", "environment": "interpreter",
                "ملحوظة": "تداخل جافا بيشتغل في الـAPK (انعكاس على "
                          "المكتبة المربوطة) — المفسر اتأكد من "
                          "الأسماء والأنواع بس"}

    builtins = {}
    for ar, en, _java, _lo, _hi, kind in _SPECS:
        def make(ar=ar, kind=kind):
            def builtin(a, line):
                _validate_call(kind, a, line)
                if kind == "class" and ar in ("صنف_جافا",):
                    return {"__java_class__":
                            validate_class_name(a[0], line)}
                if ar in ("رد_جافا",):
                    name = validate_class_name(a[0], line)
                    fn = a[1]
                    callable_fn = type(fn).__name__ in (
                        "SahlFunction", "BoundMethod", "SahlClass") or (
                        isinstance(fn, tuple) and bool(fn)
                        and fn[0] == "builtin")
                    if not callable_fn:
                        _err("رد_جافا بياخد دالة سهل كقيمة تانية، "
                             "مثال رد_جافا(\"java.lang.Runnable\"، "
                             "دالة() { اطبع \"تمام\" })", line)
                    return {"__java_callback__": name, "واجهة": name,
                            "interface": name,
                            "بيئة": "مفسر", "environment": "interpreter",
                            "ملحوظة": "المقبض اتحقق منه؛ التنفيذ "
                                      "الحقيقي Proxy في APK"}
                if ar in ("جافا_نوع",):
                    v = a[0]
                    if isinstance(v, dict) and "__java_class__" in v:
                        return v["__java_class__"]
                    if isinstance(v, str):
                        return "java.lang.String"
                    if isinstance(v, bool):
                        return "java.lang.Boolean"
                    if isinstance(v, int):
                        return "java.lang.Long"
                    if isinstance(v, float):
                        return "java.lang.Double"
                    if isinstance(v, list):
                        return "java.util.ArrayList"
                    if isinstance(v, dict):
                        return "java.util.LinkedHashMap"
                    return "لا"
                return unavailable(ar)
            return builtin
        builtins[ar] = make()
        builtins[en] = make()
    return builtins


def _literal(node):
    """قيمة حرفية بسيطة من عقدة AST أو None لو مش حرفية."""
    if not isinstance(node, tuple) or not node:
        return None
    if node[0] == "str":
        return node[1]
    if node[0] == "list":
        out = []
        for item in node[1]:
            v = _literal(item)
            if v is None and item[0] not in ("str",):
                # عنصر مش نص حرفي: القائمة كلها مش حرفية للأنواع
                return None
            out.append(v)
        return out
    return None


def check_wave20(stmts, errors):
    """فحص دلالي: أسماء أصناف/دوال وأنواع موقّعات حرفية."""
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                kind = _KIND.get(name)
                if kind is None:
                    continue
                line = node[3] if len(node) > 3 else None
                try:
                    vals = [_literal(a) for a in args]
                    # نتحقق بس من اللي حرفي فعلاً
                    if kind in ("class", "callback", "sam_info") \
                            and vals and vals[0] is not None:
                        validate_class_name(vals[0], line)
                    elif kind in ("static", "call", "static_typed",
                                  "call_typed", "field", "set_field"):
                        if kind.startswith("static") or \
                                kind in ("field", "set_field"):
                            if vals and isinstance(vals[0], str):
                                validate_class_name(vals[0], line)
                        if len(vals) > 1 and isinstance(vals[1], str):
                            validate_method_name(vals[1], line)
                        if kind.endswith("_typed") and len(vals) > 2 \
                                and isinstance(vals[2], list):
                            _validate_types(vals[2], line)
                    elif kind in ("new", "new_typed"):
                        if vals and isinstance(vals[0], str):
                            validate_class_name(vals[0], line)
                        if kind == "new_typed" and len(vals) > 1 \
                                and isinstance(vals[1], list):
                            _validate_types(vals[1], line)
                    elif kind == "is" and len(vals) > 1 \
                            and isinstance(vals[1], str):
                        validate_class_name(vals[1], line)
                except SahlError as e:
                    errors.append(e)
