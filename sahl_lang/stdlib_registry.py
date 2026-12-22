"""سجل المكتبة القياسية: رياضيات/نصوص/قوائم/وقت (بتتفعل بـ «استورد»)."""
import datetime
import math
import random

from .builtins import to_text

MODULE_ALIASES = {"math": "رياضيات", "strings": "نصوص",
                  "lists": "قوائم", "time": "وقت"}
STDLIB_MODULES = ("رياضيات", "نصوص", "قوائم", "وقت")


def canonical_module(name):
    return MODULE_ALIASES.get(name, name)


def is_stdlib_module(name):
    return canonical_module(name) in STDLIB_MODULES


def make_modules():
    """قاموس {اسم المكتبة: {اسم الدالة: callable(args, line)}}."""
    def num1(f):
        return lambda a, line: f(float(a[0]))
    return {
        "رياضيات": {
            "جذر": num1(math.sqrt), "مطلق": num1(abs),
            "ارضية": num1(math.floor), "سقف": num1(math.ceil),
            "تقريب": lambda a, line: round(float(a[0])),
            "قوة": lambda a, line: float(a[0]) ** float(a[1]),
            "اكبر": lambda a, line: max(a), "اصغر": lambda a, line: min(a),
            "عشوائي": lambda a, line: random.randint(int(a[0]), int(a[1])) if len(a) > 1 else random.random(),
        },
        "نصوص": {
            "قسم": lambda a, line: to_text(a[0]).split(to_text(a[1])) if len(a) > 1 else to_text(a[0]).split(),
            "وصل": lambda a, line: to_text(a[1] if len(a) > 1 else "").join(to_text(x) for x in a[0]),
            "كبير": lambda a, line: to_text(a[0]).upper(),
            "صغير": lambda a, line: to_text(a[0]).lower(),
            "قص": lambda a, line: to_text(a[0]).strip(),
            "يحتوي": lambda a, line: to_text(a[1]) in to_text(a[0]),
            "استبدل": lambda a, line: to_text(a[0]).replace(to_text(a[1]), to_text(a[2])),
            "يبدأ_ب": lambda a, line: to_text(a[0]).startswith(to_text(a[1])),
            "ينتهي_ب": lambda a, line: to_text(a[0]).endswith(to_text(a[1])),
        },
        "قوائم": {
            "رتب": lambda a, line: sorted(a[0]),
            "اعكس": lambda a, line: list(reversed(a[0])),
            "مجموع": lambda a, line: sum(a[0]),
            "متوسط": lambda a, line: sum(a[0]) / len(a[0]) if a[0] else 0,
            "اول": lambda a, line: a[0][0] if a[0] else None,
            "اخر": lambda a, line: a[0][-1] if a[0] else None,
            "شيل": lambda a, line: [x for x in a[0] if x != a[1]],
            "فيه": lambda a, line: a[1] in a[0],
        },
        "وقت": {
            "الان": lambda a, line: int(datetime.datetime.now().timestamp() * 1000),
            "تاريخ": lambda a, line: datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "سنة": lambda a, line: datetime.datetime.now().year,
            "شهر": lambda a, line: datetime.datetime.now().month,
            "يوم": lambda a, line: datetime.datetime.now().day,
        },
    }
