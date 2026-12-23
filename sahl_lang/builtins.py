"""الدوال المدمجة في سهل + تحويل القيم لنص (to_text/truthy).

فيه كمان بدائيات التزامن النقية (قناة/تدفق) اللي المفسر ومولد الكود
بيبنوا عليها: قناة بذاكرة مؤقتة اختيارية وإغلاق، وتدفق بارد
(المُنتج بيشتغل مع كل اجمع) بتحويلات حول/صفي الكسولة.
"""
import datetime
import queue
import threading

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
    if type(v).__name__ in ("SahlChannel", "SahlFlow", "SahlTask",
                            "SahlFuture"):
        return {"SahlChannel": "<قناة>", "SahlFlow": "<تدفق>",
                "SahlTask": "<مهمة>", "SahlFuture": "<مستقبل>"}[type(v).__name__]
    return str(v)


def truthy(v):
    # نفس الدلالات بالضبط: فاضي/غلط/صفر/نص فاضي/قائمة فاضية = غلط،
    # وأي حاجة تانية (قاموس فاضي، كائن، مدى) = صح. التفريع بالنوع
    # بيجنب مقارنات == المتسلسلة في المسار الساخن.
    if v is True:
        return True
    if v is None or v is False:
        return False
    t = type(v)
    if t is int or t is float:
        return v != 0
    if t is str or t is list:
        return len(v) != 0
    return not (v == 0 or v == "" or v == [])


class SahlCancelled(Exception):
    """إلغاء تعاوني: مش بيتمسك بـ حاول/امسك، بس اخيرا بتشتغل."""


_CLOSED = object()


class SahlChannel:
    """قناة: ابعت/استقبل بين مهام. سعة 0/من غير = بلا حد، >0 = ممتلئة تحجب."""

    def __init__(self, capacity=0):
        if capacity is None:
            capacity = 0
        if not isinstance(capacity, (int, float)) or isinstance(capacity, bool) \
                or capacity < 0:
            raise SahlError("سعة القناة لازم تكون رقم صفر أو أكتر")
        self.capacity = int(capacity)
        self._queue = queue.Queue(maxsize=self.capacity)
        self._closed = threading.Event()
        self._lock = threading.Lock()

    @property
    def closed(self):
        return self._closed.is_set()

    def send(self, value, line=None, cancel_check=None):
        while True:
            if self.closed:
                raise SahlError("القناة مقفولة — ماينفعش تبعت عليها", line)
            if cancel_check:
                cancel_check(line)
            try:
                self._queue.put(value, timeout=0.005)
                return value
            except queue.Full:
                continue

    def try_send(self, value, line=None):
        if self.closed:
            raise SahlError("القناة مقفولة — ماينفعش تبعت عليها", line)
        try:
            self._queue.put_nowait(value)
            return True
        except queue.Full:
            return False

    def receive(self, line=None, cancel_check=None):
        """يستنى قيمة؛ قناة مقفولة وفاضية ترجع فاضي (None)."""
        value = self._receive(line, cancel_check)
        return None if value is _CLOSED else value

    def _receive(self, line=None, cancel_check=None):
        while True:
            if cancel_check:
                cancel_check(line)
            try:
                return self._queue.get(timeout=0.005)
            except queue.Empty:
                if self.closed and self._queue.empty():
                    return _CLOSED

    def try_receive(self, line=None):
        try:
            return self._queue.get_nowait()
        except queue.Empty:
            return None

    def close(self):
        with self._lock:
            self._closed.set()
        return True

    def __len__(self):
        return self._queue.qsize()


class SahlEmitter:
    """باث التدفق: باث(قيمة) أو باث.ابث(قيمة) جوه مُنتج تدفق."""

    def __init__(self, emit):
        self._emit = emit

    def emit(self, value, line=None):
        return self._emit(value, line)


class SahlFlow:
    """تدفق بارد: المُنتج (دالة بتاخد باث) بيشتغل من جديد مع كل اجمع.

    call_value(fn, args, line) من المفسر لنداء دوال سهل؛ التحويلات
    حول/صفي كسولة وبتتطبق وقت الجمع بس.
    """

    def __init__(self, producer=None, items=None, call_value=None,
                 transforms=()):
        self.producer = producer
        self.items = list(items) if items is not None else None
        self.call_value = call_value
        self.transforms = list(transforms)

    def _derive(self, op, fn):
        return SahlFlow(self.producer, self.items, self.call_value,
                        self.transforms + [(op, fn)])

    def map(self, fn):
        return self._derive("map", fn)

    def filter(self, fn):
        return self._derive("filter", fn)

    def collect(self, fn, line=None, cancel_check=None, on_emit=None):
        """يجمع: ينادي fn لكل قيمة (بعد التحويلات). يرجع عدد القيم."""
        count = 0

        def deliver(value):
            nonlocal count
            for op, transform in self.transforms:
                if cancel_check:
                    cancel_check(line)
                if op == "map":
                    value = self.call_value(transform, [value], line)
                elif not truthy(self.call_value(transform, [value], line)):
                    return None
            if cancel_check:
                cancel_check(line)
            count += 1
            if fn is not None:
                return self.call_value(fn, [value], line)
            return None

        if self.items is not None:
            for item in list(self.items):
                if cancel_check:
                    cancel_check(line)
                deliver(item)
            return count
        if self.producer is None:
            return count
        emitter = SahlEmitter(lambda v, ln=None: deliver(v))
        if on_emit is not None:
            on_emit(emitter)
        try:
            result = self.call_value(self.producer, [emitter], line)
            # مُنتج غير_متزامن: استنى مستقبله (المفسر بيمرر wait_future)
            wait = getattr(self, "wait_future", None)
            if wait is not None:
                wait(result, line)
        finally:
            if on_emit is not None:
                on_emit(None)
        return count

    def to_list(self, line=None, cancel_check=None, on_emit=None):
        out = []
        # دالة جمع بايثون ملفوفة كـ builtin؛ call_value المفسر بيفهمها،
        # ومن غير مفسر (قيم جاهزة) بنناديها مباشرة
        marker = ("builtin", lambda a, ln: out.append(a[0]))
        if self.call_value is None:
            proxy = SahlFlow(self.producer, self.items,
                             lambda fn, args, ln: fn[1](args, ln)
                             if isinstance(fn, tuple) else fn(args[0]),
                             self.transforms)
            proxy.wait_future = getattr(self, "wait_future", None)
            proxy.collect(marker, line, cancel_check, on_emit)
        else:
            self.collect(marker, line, cancel_check, on_emit)
        return out


def make_builtins(out, after, background):
    """يبني قاموس الدوال المدمجة؛ after/background من المفسر (خيوط)."""
    def b_len(a, line):
        check_arity(a, 1, "طول", line)
        try:
            return len(a[0])  # قائمة/نص/قاموس/مدى
        except TypeError:
            raise SahlError(
                f"«طول» بتشتغل على قائمة أو نص أو قاموس أو مدى، "
                f"مش على {to_text(a[0])}", line)
    def b_append(a, line):
        check_arity(a, 2, "ضيف", line)
        if not isinstance(a[0], list):
            raise SahlError(
                f"«ضيف» بتضيف لقائمة بس، مش لـ {to_text(a[0])}", line)
        a[0].append(a[1]); return a[0]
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
        if not 1 <= len(a) <= 3:
            raise SahlError(
                f"الدالة «مدى» بتاخد من 1 لـ 3 قيم، جالها {len(a)}", line)
        if any(not isinstance(x, (int, float)) or isinstance(x, bool)
               for x in a):
            raise SahlError("«مدى» بتاخد أرقام بس", line)
        if len(a) == 3 and int(a[2]) == 0:
            raise SahlError("خطوة «مدى» ماينفعش تكون صفر", line)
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
    # ---- ناتيف + تخزين آمن (1.0) ----
    _secure = {}

    def b_native(a, line):
        name = to_text(a[0]) if a else "؟"
        raise SahlError(
            f"الدالة الناتيف «{name}» بتشتغل في الـAPK بس (كود C عبر "
            "JNI) — المفسر مش بيقدر يناديها. ابنِ APK بـ sahlc build "
            "واتأكد إن sahl.json فيه قسم native", line)

    def b_native_lib(a, line):
        raise SahlError(
            "«مكتبة_ناتيف» بتشتغل في الـAPK بس — المفسر مفيهوش مكتبة "
            "ناتيف محملة", line)

    builtins.update({
        "ناتيف": b_native, "native_call": b_native,
        "مكتبة_ناتيف": b_native_lib, "native_library": b_native_lib,
        # المفسر: ذاكرة مؤقتة بس (مش مشفرة) — التشفير الحقيقي في APK
        "احفظ_آمن": lambda a, line: _secure.__setitem__(
            to_text(a[0]), a[1]) or a[1],
        "secure_save": lambda a, line: _secure.__setitem__(
            to_text(a[0]), a[1]) or a[1],
        "اقرا_آمن": lambda a, line: _secure.get(
            to_text(a[0]), a[1] if len(a) > 1 else ""),
        "secure_load": lambda a, line: _secure.get(
            to_text(a[0]), a[1] if len(a) > 1 else ""),
        "امسح_آمن": lambda a, line: _secure.pop(to_text(a[0]), None) is not None,
        "secure_remove": lambda a, line: _secure.pop(
            to_text(a[0]), None) is not None,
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
        # جيكو في المفسر: قيمة رمزية (التشغيل الحقيقي في الـAPK بس)
        "متصفح_جيكو": lambda a, line: {"__gecko": a[0] if a else ""},
        "geckoview": lambda a, line: {"__gecko": a[0] if a else ""},
        "افتح_في_جيكو": lambda a, line: a[0].__setitem__("__gecko", a[1]) or a[1] if isinstance(a[0], dict) else a[1],
        "رجوع_جيكو": lambda a, line: True, "تقدم_جيكو": lambda a, line: True,
        "حدث_جيكو": lambda a, line: True,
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
    # ---- أندرويد متقدم (wave4) — المفسر: حالة رمزية + فحص حدود ----
    # الحقيقي في الـAPK (SahlAndroid): خدمة أمامية/JobScheduler/
    # إشعارات غنية/روابط عميقة/بصمة/SAF. هنا نفس الدلالات والحدود.
    _android = {"clipboard": "", "work": {}, "service": False,
                "notify_id": 0, "widget": {}}

    def _is_fn(v):
        return type(v).__name__ == "SahlFunction" or (
            isinstance(v, tuple) and bool(v) and v[0] == "builtin")

    def _call_marker(fn, args, line):
        return ("__sahl_call__", fn, args, line)

    def b_foreground(a, line):
        _android["service"] = True
        title = to_text(a[0]) if a and not isinstance(a[0], dict) else \
            to_text(a[0].get("عنوان", "سهل شغال")) if a else "سهل شغال"
        print(f"[خدمة خلفية: {title}]", file=out)
        fn = a[-1] if a and _is_fn(a[-1]) else None
        if fn is not None:
            return _call_marker(fn, [{"عنوان": title, "نص": ""}], line)
        return True

    def b_schedule_work(a, line):
        if not a:
            raise SahlError("عمل_مجدول(اسم، تأخير_ثواني، عنوان، نص)", line)
        name = to_text(a[0])
        delay, period = 0, 0
        title, body = name, ""
        if len(a) > 1 and isinstance(a[1], dict):
            o = a[1]
            delay = o.get("تأخير", o.get("delay", 0))
            period = o.get("تكرار_دقائق", o.get("period_minutes", 0))
            title = to_text(o.get("عنوان", name))
            body = to_text(o.get("نص", ""))
        else:
            if len(a) > 1 and not _is_fn(a[1]):
                delay = a[1]
            if len(a) > 2 and not _is_fn(a[2]):
                title = to_text(a[2])
            if len(a) > 3 and not _is_fn(a[3]):
                body = to_text(a[3])
        if not isinstance(delay, (int, float)) or isinstance(delay, bool) \
                or delay < 0:
            raise SahlError("تأخير العمل المجدول مايكونش سالب", line)
        if period and period < 15:
            raise SahlError(
                "العمل الدوري أقل فترة له 15 دقيقة (حد JobScheduler "
                f"نفسه) — جاله {period}", line)
        _android["work"][name] = {"اسم": name, "عنوان": title, "نص": body,
                                  "دوري": bool(period)}
        print(f"[عمل مجدول: {name}]", file=out)
        return {"اسم": name, "نجح": True, "دوري": bool(period),
                "name": name, "ok": True}

    def b_periodic_work(a, line):
        if len(a) < 2:
            raise SahlError("عمل_دوري(اسم، كل_دقائق، عنوان، نص)", line)
        if not isinstance(a[1], (int, float)) or isinstance(a[1], bool) \
                or a[1] < 15:
            raise SahlError(
                "العمل الدوري أقل فترة له 15 دقيقة (حد JobScheduler "
                f"نفسه، وWorkManager زيه) — جاله {a[1]!r}", line)
        return b_schedule_work(
            [a[0], {"تكرار_دقائق": a[1],
                    "عنوان": a[2] if len(a) > 2 else a[0],
                    "نص": a[3] if len(a) > 3 and not _is_fn(a[3]) else ""}],
            line)

    def b_rich_notify(a, line):
        if not a:
            raise SahlError("اشعار_غني(عنوان، نص، خيارات?)", line)
        o = a[1] if len(a) > 1 and isinstance(a[1], dict) else \
            a[2] if len(a) > 2 and isinstance(a[2], dict) else {}
        progress = o.get("تقدم", o.get("progress"))
        if progress is not None and (
                not isinstance(progress, (int, float))
                or isinstance(progress, bool)
                or progress < -1 or progress > 100):
            raise SahlError(
                "تقدم الإشعار من 0 لـ 100 (أو -1 لغير محدد)، "
                f"جاله {progress!r}", line)
        _android["notify_id"] += 1
        nid = o.get("معرف", o.get("id", _android["notify_id"]))
        print(f"[إشعار غني: {to_text(a[0])}]", file=out)
        return nid

    def b_biometric(a, line):
        fn = a[-1] if a and _is_fn(a[-1]) else None
        if fn is not None:
            return _call_marker(
                fn, [False, "البصمة الحيوية بتشتغل في الـAPK بس "
                            "(المفسر مفيهوش بصمة جهاز)"], line)
        return False

    def b_basma(a, line):
        # بصمة(نص) هاش / بصمة(عنوان، دالة) حيوية — من غير استورد تشفير
        if not a or _is_fn(a[-1]):
            return b_biometric(a, line)
        import hashlib
        algo = to_text(a[1]).lower() if len(a) > 1 else "sha256"
        if algo not in ("sha256", "sha512", "sha1", "md5"):
            raise SahlError(
                f"خوارزمية بصمة مش مدعومة «{algo}» — "
                "المتاح: sha256، sha512، sha1، md5", line)
        return hashlib.new(algo, to_text(a[0]).encode("utf-8")).hexdigest()

    def b_deep_link(a, line):
        if not a:
            raise SahlError(
                "رابط_عميق(مخطط، مضيف، مسار?) أو رابط_عميق(رابط_كامل)", line)
        first = to_text(a[0])
        if "://" in first:
            return first
        url = first + "://"
        if len(a) > 1:
            url += to_text(a[1])
        if len(a) > 2:
            path = to_text(a[2])
            url += path if path.startswith("/") else "/" + path
        return url

    def b_copy(a, line):
        if not a:
            raise SahlError("انسخ(نص)", line)
        _android["clipboard"] = to_text(a[0])
        return True

    def b_pick(a, line):
        fn = a[-1] if a and _is_fn(a[-1]) else None
        if fn is not None:
            return _call_marker(fn, [None], line)
        print("[اختيار ملف]", file=out)
        return True

    builtins.update({
        "خدمة_خلفية": b_foreground, "foreground_service": b_foreground,
        "اوقف_خدمة_خلفية": lambda a, line: _android.update(
            service=False) or True,
        "اوقف_الخدمة": lambda a, line: _android.update(
            service=False) or True,
        "خدمة_شغالة": lambda a, line: _android["service"],
        "عمل_مجدول": b_schedule_work, "schedule_work": b_schedule_work,
        "عمل_دوري": b_periodic_work, "periodic_work": b_periodic_work,
        "الغ_عمل": lambda a, line: _android["work"].pop(
            to_text(a[0]), None) is not None,
        "اعمال_مجدولة": lambda a, line: list(_android["work"].values()),
        "اشعار_غني": b_rich_notify, "rich_notify": b_rich_notify,
        "الغ_اشعار": lambda a, line: True,
        "عند_اجراء_اشعار": lambda a, line: True,
        "عند_رابط": lambda a, line: True,
        "on_deep_link": lambda a, line: True,
        "رابط_عميق": b_deep_link, "deep_link": b_deep_link,
        "رابط_الوارد": lambda a, line: None,
        "عند_مشاركة": lambda a, line: True,
        "on_share": lambda a, line: True,
        "مشاركة_واردة": lambda a, line: None,
        "حدث_ويدجت": lambda a, line: _android["widget"].update(
            {"عنوان": to_text(a[0]) if a else "",
             "نص": to_text(a[1]) if len(a) > 1 else ""}) or True,
        "update_widget": lambda a, line: True,
        "بصمة_حيوية": b_biometric, "biometric": b_biometric,
        "بصمة": b_basma,
        "بصمة_متاحة": lambda a, line: False,
        "حالة_البصمة": lambda a, line: {
            "متاحة": False,
            "سبب": "البصمة الحيوية بتشتغل في الـAPK بس",
            "available": False},
        "انسخ": b_copy,
        "الصق": lambda a, line: _android["clipboard"],
        "paste": lambda a, line: _android["clipboard"],
        "حافظة": lambda a, line: _android["clipboard"],
        "فيه_حافظة": lambda a, line: bool(_android["clipboard"]),
        "اختر_ملف": b_pick, "اختر_صورة": b_pick,
        "اختر_ملفات": lambda a, line: _call_marker(a[-1], [[]], line)
            if a and _is_fn(a[-1]) else True,
        "انشئ_ملف": b_pick, "احفظ_ملف_باسم": b_pick,
        "اقرا_ملف_رابط": lambda a, line: _call_marker(a[1], [None], line)
            if len(a) > 1 and _is_fn(a[1]) else None,
        "اكتب_ملف_رابط": lambda a, line: True,
        "معلومات_ملف": lambda a, line: {
            "رابط": to_text(a[0]) if a else "", "اسم": "", "نوع": "",
            "حجم": -1},
        "اذن_ملف_دائم": lambda a, line: True,
        "شارك_ملف": b_noop("مشاركة ملف"),
    })

    def b_channel(a, line):
        if len(a) > 1:
            raise SahlError("«قناة» بتاخد سعة اختيارية واحدة: قناة() أو قناة(2)", line)
        return SahlChannel(a[0] if a else 0)
    builtins.update({
        "قناة": b_channel, "channel": b_channel,
        "تدفق_من": lambda a, line: SahlFlow(items=a[0] if a else []),
        "flow_of": lambda a, line: SahlFlow(items=a[0] if a else []),
    })
    return builtins
