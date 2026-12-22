"""الدوال المدمجة في سهل + تحويل القيم لنص (to_text/truthy)."""
import datetime

from .errors import SahlError


def check_arity(args, n, name, line):
    if len(args) != n:
        raise SahlError(f"الدالة «{name}» بتاخد {n} قيمة، جالها {len(args)}", line)


def to_text(v):
    if v is None:
        return "فاضي"
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, list):
        return "[" + "، ".join(to_text(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + "، ".join(f"{to_text(k)}: {to_text(val)}" for k, val in v.items()) + "}"
    if type(v).__name__ == "SahlFunction":
        return f"<دالة {v.name}>"
    if type(v).__name__ == "SahlInstance":
        inner = "، ".join(f"{k}: {to_text(val)}" for k, val in v.fields.items())
        return f"<{v.cls.name} {inner}>"
    if type(v).__name__ == "SahlClass":
        return f"<صنف {v.name}>"
    return str(v)


def truthy(v):
    return not (v is None or v is False or v == 0 or v == "" or v == [])


def make_builtins(out, after, background):
    """يبني قاموس الدوال المدمجة؛ after/background من المفسر (خيوط)."""
    def b_len(a, line):
        check_arity(a, 1, "طول", line); return len(a[0])
    def b_append(a, line):
        check_arity(a, 2, "ضيف", line); a[0].append(a[1]); return a[0]
    def b_str(a, line):
        check_arity(a, 1, "نص", line); return to_text(a[0])
    def b_num(a, line):
        check_arity(a, 1, "رقم", line)
        try:
            f = float(a[0]); return int(f) if f.is_integer() else f
        except (TypeError, ValueError):
            raise SahlError(f"مش قادر أحول {a[0]!r} لرقم", line)
    def b_type(a, line):
        check_arity(a, 1, "نوع", line)
        return {int: "رقم", float: "رقم", str: "نص", bool: "منطقي",
                list: "قائمة", dict: "قاموس", type(None): "فاضي"}.get(type(a[0]), "دالة")
    def b_input(a, line):
        return input(to_text(a[0]) if a else "")
    def b_range(a, line):
        return list(range(*[int(x) for x in a]))
    builtins = {
        "طول": b_len, "len": b_len,
        "ضيف": b_append, "append": b_append,
        "نص": b_str, "str": b_str,
        "رقم": b_num, "num": b_num,
        "نوع": b_type, "type": b_type,
        "ادخال": b_input, "input": b_input,
        "مدى": b_range, "range": b_range,
    }
    def b_textview(a, line):
        return {"__text": to_text(a[0]) if a else ""}
    def b_settext(a, line):
        if isinstance(a[0], dict): a[0]["__text"] = to_text(a[1])
        print(to_text(a[1]), file=out); return a[1]
    def b_noop(name):
        def f(a, line):
            print(f"[{name}]", file=out); return None
        return f
    builtins.update({
        "نص_عرض": b_textview, "حدث": b_settext,
        "حقل_ادخال": lambda a, line: {"__text": ""},
        "بحث": lambda a, line: {"__text": "", "__hint": a[0] if a else ""},
        "search": lambda a, line: {"__text": "", "__hint": a[0] if a else ""},
        "قيمة_الحقل": lambda a, line: a[0].get("__text", "") if isinstance(a[0], dict) else "",
        "اهتز": b_noop("اهتزاز"), "اشعار": b_noop("إشعار"),
        "معلومات_الجهاز": lambda a, line: "جهاز تجريبي (المفسر)",
        "اطلب_اذن": lambda a, line: True,
        "احفظ": b_noop("حفظ"), "اقرا": lambda a, line: a[1] if len(a) > 1 else "",
        "شارك": b_noop("مشاركة"), "افتح_رابط": b_noop("رابط"),
    })
    builtins.update({
        "محرر_كود": lambda a, line: {"__editor": a[0] if a else ""},
        "ترمينال": lambda a, line: {"__terminal": ""},
        "نص_المحرر": lambda a, line: a[0].get("__editor", "") if isinstance(a[0], dict) else "",
        "عين_نص_المحرر": lambda a, line: a[1] if len(a) > 1 else "",
        "خط_المحرر": lambda a, line: a[1] if len(a) > 1 else 14,
        "ارقام_الاسطر": lambda a, line: a[1] if len(a) > 1 else True,
        "نفذ_امر": b_noop("أمر ترمينال"),
        "مسح_الترمينال": b_noop("مسح ترمينال"),
        "اطبع_ترمينال": lambda a, line: print(to_text(a[1]), file=out) if len(a) > 1 else None,
        "شغل_كود_سهل": b_noop("تشغيل كود"),
        "بدل_السمة": lambda a, line: a[0] if a else "",
        "السمة_الحالية": lambda a, line: "mono-light",
    })
    builtins.update({
        "شريط_تقدم": lambda a, line: {"__progress": a[0] if a else 0},
        "عين_تقدم": lambda a, line: a[1] if len(a) > 1 else 0,
        "مفتاح": lambda a, line: {"__toggle": False, "__label": a[0] if a else ""},
        "قيمة_المفتاح": lambda a, line: a[0].get("__toggle", False) if isinstance(a[0], dict) else False,
        "الان": lambda a, line: int(datetime.datetime.now().timestamp() * 1000),
        "تاريخ": lambda a, line: datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "بعد": lambda a, line: after(a, line),
        "خلفية": lambda a, line: background(a, line),
    })
    # ---- تصميم مخصص ومحادثة (0.5) — المفسر: قيم رمزية ----
    builtins.update({
        "توكن_تصميم": lambda a, line: a[1] if len(a) > 1 else None,
        "design_token": lambda a, line: a[1] if len(a) > 1 else None,
        "وضع_غامر": lambda a, line: True,
        "حشوة_صفحة": lambda a, line: a[0] if a else 20,
        "خط_مخصص": lambda a, line: a[0] if a else "",
        "نوع_خط": lambda a, line: a[0] if a else "",
        "صورة": lambda a, line: {"__image": a[0] if a else ""},
        "ايقونة_ملف": lambda a, line: {"__icon_file": a[0] if a else ""},
        "شكل": lambda a, line: {"__shape": a[0] if a else ""},
        "شعار_متدرج": lambda a, line: {"__logo": a[0] if a else ""},
        "شبكة": lambda a, line: {"__grid": a[0] if a else 2},
        "مطلق": lambda a, line: {"__absolute": a[0] if a else 220},
        "وضع_مطلق": lambda a, line: a[0] if a else None,
        "وزن": lambda a, line: a[0] if a else None,
        "خصص": lambda a, line: a[0] if a else None,
        "حرك_عنصر": lambda a, line: a[0] if a else None,
        "صف_اعداد": lambda a, line: print(
            f"[إعداد: {to_text(a[1]) if len(a) > 1 else ''}]", file=out),
        "صف_مفتاح": lambda a, line: print(
            f"[مفتاح: {to_text(a[1]) if len(a) > 1 else ''}]", file=out),
        "منتقي_خيارات": lambda a, line: print(
            f"[منتقي: {to_text(a[0]) if a else ''}]", file=out),
        "مجموعة_اعدادات": lambda a, line: {"__group": a[0] if a else ""},
        "شاشة_محادثة": lambda a, line: {"__chat": a[0] if a else "نور",
                                        "__messages": []},
        "عند_ارسال": lambda a, line: a[1] if len(a) > 1 else None,
        "عند_زر_محادثة": lambda a, line: a[2] if len(a) > 2 else None,
        "اضف_رسالة": lambda a, line: print(
            f"[{to_text(a[1]) if len(a) > 1 else ''}] "
            f"{to_text(a[2]) if len(a) > 2 else ''}", file=out),
        "مؤشر_كتابة": lambda a, line: a[1] if len(a) > 1 else False,
        "اقتراحات_محادثة": lambda a, line: a[1] if len(a) > 1 else [],
        "عين_نموذج": lambda a, line: a[1] if len(a) > 1 else "",
        "امسح_محادثة": lambda a, line: a[0] if a else None,
    })
    # ---- تكاملات: شبكة/طقس/حساسات/قاعدة بيانات (المفسر) ----
    _db = {}

    def _fetch(url):
        import urllib.request
        req = urllib.request.Request(to_text(url),
                                     headers={"User-Agent": "Sahl/0.4"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", "replace")

    def b_fetch(a, line):
        # اجلب_رابط(رابط) -> نص، أو اجلب_رابط(رابط، دالة) تنادي الدالة بالنتيجة
        try:
            text = _fetch(a[0])
        except Exception as e:
            raise SahlError(f"مش قادر أجلب الرابط: {e}", line)
        if len(a) > 1:
            return _call_value(a[1], [text], line)
        return text

    def b_weather(a, line):
        city = to_text(a[0]) if a else ""
        try:
            text = _fetch("https://wttr.in/" + city + "?format=3").strip()
        except Exception as e:
            raise SahlError(f"مش قادر أجيب الطقس: {e}", line)
        if len(a) > 1:
            return _call_value(a[1], [text], line)
        return text

    def _call_value(fn, args, line):
        # الدالة المجهولة في سهل بتتنفذ عن طريق المفسر؛ هنا بنرجع علامة
        # والمفسر بيعالجها (شوف Interpreter._call_function عبر builtin خاص)
        return ("__sahl_call__", fn, args, line)

    builtins.update({
        "اجلب_رابط": b_fetch, "fetch": b_fetch,
        "طقس": b_weather, "weather": b_weather,
        "حساسات": lambda a, line: {"__sensor": a[0] if a else "", "__value": 0},
        "sensors": lambda a, line: {"__sensor": a[0] if a else "", "__value": 0},
        "احفظ_في_قاعدة": lambda a, line: _db.__setitem__(to_text(a[0]), a[1]) or a[1],
        "اقرا_من_قاعدة": lambda a, line: _db.get(to_text(a[0]), a[1] if len(a) > 1 else ""),
    })
    # ---- متصفح وميديا (0.7) — المفسر: قيم رمزية ----
    _web = {"__browser": "", "__tabs": 1, "__history": [], "__bookmarks": [],
            "__extensions": []}
    def _browser(a, line):
        b = dict(_web); b["__browser"] = a[0] if a else ""
        b["__history"] = []; b["__bookmarks"] = []; b["__extensions"] = []
        return b
    builtins.update({
        "متصفح": _browser, "عارض_ويب": _browser, "webview": _browser,
        "browser": _browser,
        "افتح_في_المتصفح": lambda a, line: a[0].__setitem__("__browser", a[1]) or a[1] if isinstance(a[0], dict) else a[1],
        "رجوع_متصفح": lambda a, line: True, "تقدم_متصفح": lambda a, line: True,
        "حدث_المتصفح": lambda a, line: True, "اوقف_المتصفح": lambda a, line: True,
        "رابط_الحالي": lambda a, line: a[0].get("__browser", "") if isinstance(a[0], dict) else "",
        "عنوان_الصفحة": lambda a, line: "",
        "تبويب_جديد": lambda a, line: a[0].__setitem__("__tabs", a[0].get("__tabs", 1) + 1) or a[0]["__tabs"] if isinstance(a[0], dict) else 1,
        "اقفل_تبويب": lambda a, line: 1, "بدل_تبويب": lambda a, line: a[1] if len(a) > 1 else 0,
        "عدد_التبويبات": lambda a, line: a[0].get("__tabs", 1) if isinstance(a[0], dict) else 1,
        "سجل_المتصفح": lambda a, line: a[0].get("__history", []) if isinstance(a[0], dict) else [],
        "امسح_السجل": lambda a, line: True,
        "ضيف_مفضلة": lambda a, line: a[0]["__bookmarks"].append(f"{a[1]}\t{a[2]}") or True if isinstance(a[0], dict) else True,
        "المفضلة": lambda a, line: a[0].get("__bookmarks", []) if isinstance(a[0], dict) else [],
        "نزل_رابط": b_noop("تنزيل"), "اعداد_متصفح": lambda a, line: True,
        "ابحث_في_الصفحة": lambda a, line: True,
        "امسح_بيانات_المتصفح": lambda a, line: True,
        "عند_تحميل_صفحة": lambda a, line: a[1] if len(a) > 1 else None,
        "اضافة_متصفح": lambda a, line: a[0]["__extensions"].append(a[1]) or True if isinstance(a[0], dict) else True,
        "بدل_اضافة": lambda a, line: True,
        "اضافات_المتصفح": lambda a, line: a[0].get("__extensions", []) if isinstance(a[0], dict) else [],
        "شغل_جافاسكربت": b_noop("جافاسكربت"),
        "فيديو": lambda a, line: {"__video": a[0] if a else ""},
        "video": lambda a, line: {"__video": a[0] if a else ""},
        "شغل_فيديو": lambda a, line: True, "اوقف_فيديو": lambda a, line: True,
        "شغل_صوت": b_noop("صوت"), "اوقف_صوت": lambda a, line: True,
        "خريطة": lambda a, line: {"__map": a[:3]}, "map": lambda a, line: {"__map": a[:3]},
        "افتح_خرائط": b_noop("خرائط"), "اتجاهات": b_noop("اتجاهات"),
        "افتح_كاميرا": b_noop("كاميرا"), "اختر_ملف": b_noop("ملف"),
        "اختر_صورة": b_noop("صورة"), "شارك_ملف": b_noop("مشاركة ملف"),
        "عند_حساس": lambda a, line: True, "اوقف_حساس": lambda a, line: True,
        "اشعار_بعد": b_noop("إشعار مجدول"),
        "رسم_بياني": lambda a, line: {"__chart": a[0] if a else "", "__values": a[1] if len(a) > 1 else []},
        "chart": lambda a, line: {"__chart": a[0] if a else "", "__values": a[1] if len(a) > 1 else []},
        "حدث_رسم": lambda a, line: a[0] if a else None,
        "بطارية": lambda a, line: 100, "انسخ": b_noop("نسخ"),
        "اتصل": b_noop("اتصال"), "ابعت_رسالة": b_noop("رسالة"),
        "ابعت_ايميل": b_noop("إيميل"),
    })
    return builtins
