"""الدوال المدمجة في سهل + تحويل القيم لنص (to_text/truthy).

فيه كمان بدائيات التزامن النقية (قناة/تدفق) اللي المفسر ومولد الكود
بيبنوا عليها: قناة بذاكرة مؤقتة اختيارية وإغلاق، وتدفق بارد
(المُنتج بيشتغل مع كل اجمع) بتحويلات حول/صفي الكسولة.
"""
import datetime
import math
import queue
import threading
import time

from .errors import SahlError

# مخزن آمن المفسر (ذاكرة مؤقتة بس — التشفير الحقيقي في APK عبر
# AndroidKeyStore). ai_network بيستورد نفس القاموس من هنا عشان
# احفظ_آمن وعميل الذكاء يشوفوا نفس القيم، واستيراد ai_network
# نفسه كسول (موجة 19): urllib/ssl/socket مش تمن بدء كل تشغيلة.
SECURE_STORE = {}
MAX_SEQUENCE = 10_000_000  # سقف نمو قائمة/طقم/مولد (موجة DL)


def _ai_network():
    from . import ai_network
    return ai_network


def check_arity(args, n, name, line):
    if len(args) != n:
        raise SahlError(f"الدالة «{name}» بتاخد {n} قيمة، جالها {len(args)}", line)


def to_text(v, _seen=None):
    if v is None:
        return "فاضي"
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if type(v) is int and v.bit_length() > 14000:
        # شبكة أمان (موجة CW): عدد صحيح فوق حد تحويل Python
        # النصي (4300 رقم) كان بيوقع ValueError إنجليزي خام من
        # الطباعة نفسها. الحساب مسقوف قبل كده، وده لأي قيمة
        # ضخمة جاية من مكتبة: عرض عربي بعدد الأرقام التقريبي.
        digits = int(v.bit_length() * 0.30103) + 1
        return f"<رقم صحيح ضخم: حوالي {digits} رقم>"
    if isinstance(v, SahlSet) and not v.items:
        return "طقم()"
    if isinstance(v, (list, dict, SahlSet)) or type(v).__name__ == "SahlInstance":
        # قيم بتشير لنفسها (ق=[]؛ ضيف(ق، ق)) تتعرض بـ «...» بدل
        # تداخل لا نهائي يوقع المفسر برسالة مضللة
        if _seen is None:
            _seen = set()
        if id(v) in _seen:
            return "..."
        _seen = _seen | {id(v)}
        if isinstance(v, SahlSet):
            return "{" + "، ".join(to_text(x, _seen) for x in v.items) + "}"
        if isinstance(v, list):
            return "[" + "، ".join(to_text(x, _seen) for x in v) + "]"
        if isinstance(v, dict) and v.get("__result") is True:
            if v.get("ناجح"):
                return f"نجاح({to_text(v.get('القيمة'), _seen)})"
            return f"فشل({to_text(v.get('الخطأ'), _seen)})"
        if isinstance(v, dict):
            return "{" + "، ".join(
                f"{to_text(k, _seen)}: {to_text(val, _seen)}"
                for k, val in v.items()) + "}"
        inner = "، ".join(f"{k}: {to_text(val, _seen)}"
                           for k, val in v.fields.items())
        return f"<{v.cls.name} {inner}>"
    if isinstance(v, tuple) and len(v) == 2 and v[0] == "builtin":
        # دالة مدمجة كقيمة: من غير تسريب تمثيل بايثون وعنوانه
        # («('builtin', <function ... at 0x...>)») للمستخدم (موجة BD)
        return "<دالة مدمجة>"
    if type(v).__name__ == "SahlFunction":
        return f"<دالة {v.name}>"
    if type(v).__name__ == "SahlClass":
        return f"<صنف {v.name}>"
    if type(v).__name__ == "SahlWebSocket":
        return repr(v)
    if type(v).__name__ in ("SahlChannel", "SahlFlow", "SahlTask",
                            "SahlFuture"):
        return {"SahlChannel": "<قناة>", "SahlFlow": "<تدفق>",
                "SahlTask": "<مهمة>", "SahlFuture": "<مستقبل>"}[type(v).__name__]
    if type(v).__name__ == "SahlAsyncGenerator":
        return f"<مولد غير متزامن {v.name}>"
    if type(v).__name__ == "SahlGenerator":
        return f"<مولد {v.name}>"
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
    if t is SahlSet:
        return len(v.items) != 0
    return not (v == 0 or v == "" or v == [])


def _set_eq(a, b, _seen=None):
    """مساواة عناصر الطقم: صح != 1، 1 == 1.0، وقيم مركبة بعمق."""
    if isinstance(a, float) and a != a:
        return False
    if a is b:
        return True
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, (list, dict, SahlSet)) or \
            isinstance(b, (list, dict, SahlSet)):
        if _seen is None:
            _seen = set()
        pair = (id(a), id(b))
        if pair in _seen:
            return True
        _seen = _seen | {pair}
        if isinstance(a, list) and isinstance(b, list):
            return len(a) == len(b) and all(
                _set_eq(x, y, _seen) for x, y in zip(a, b))
        if isinstance(a, SahlSet) and isinstance(b, SahlSet):
            return len(a.items) == len(b.items) and all(
                any(_set_eq(x, y, _seen) for y in b.items)
                for x in a.items)
        if isinstance(a, dict) and isinstance(b, dict):
            if len(a) != len(b):
                return False
            rest = list(b.items())
            for key, value in a.items():
                for i, (bkey, bvalue) in enumerate(rest):
                    if _set_eq(key, bkey, _seen) and \
                            _set_eq(value, bvalue, _seen):
                        del rest[i]
                        break
                else:
                    return False
            return True
        return False
    if type(a).__name__ == "SahlInstance" or \
            type(b).__name__ == "SahlInstance":
        return (type(a).__name__ == type(b).__name__ == "SahlInstance"
                and a.cls is b.cls and a.cls.kind == "data"
                and a.fields.keys() == b.fields.keys()
                and all(_set_eq(a.fields[k], b.fields[k])
                        for k in a.fields))
    return a == b


class SahlSet:
    """طقم (موجة 30): قيم فريدة بترتيب أول ظهور، زي LinkedHashSet
    في Java. التكرار بمساواة سهل (صح و1 مختلفين، 1 و1.0 واحد).
    البحث خطي بمساواة عميقة — العناصر المركبة مسموحة."""

    __slots__ = ("items",)

    def __init__(self, values=()):
        self.items = []
        for value in values:
            self.add(value)

    def add(self, value):
        """يرجع صح لو اتضاف فعلاً (مكانش موجود)."""
        if any(_set_eq(value, item) for item in self.items):
            return False
        self.items.append(value)
        return True

    def discard(self, value):
        for i, item in enumerate(self.items):
            if _set_eq(value, item):
                del self.items[i]
                return True
        return False

    def __contains__(self, value):
        return any(_set_eq(value, item) for item in self.items)

    def __len__(self):
        return len(self.items)

    def __iter__(self):
        return iter(list(self.items))

    def copy(self):
        out = SahlSet()
        out.items = list(self.items)
        return out

    def union(self, other):
        out = self.copy()
        for value in other.items:
            out.add(value)
        return out

    def intersection(self, other):
        out = SahlSet()
        for value in self.items:
            if value in other:
                out.add(value)
        return out

    def difference(self, other):
        out = SahlSet()
        for value in self.items:
            if value not in other:
                out.add(value)
        return out

    def symmetric_difference(self, other):
        return self.difference(other).union(other.difference(self))

    def issubset(self, other):
        return all(value in other for value in self.items)

    def __repr__(self):
        return to_text(self)


class SahlCancelled(Exception):
    """إلغاء تعاوني: مش بيتمسك بـ حاول/امسك، بس اخيرا بتشتغل."""


_CLOSED = object()


class SahlChannel:
    """قناة: ابعت/استقبل بين مهام. سعة 0/من غير = بلا حد، >0 = ممتلئة تحجب."""

    def __init__(self, capacity=0):
        if capacity is None:
            capacity = 0
        if not isinstance(capacity, (int, float)) or isinstance(capacity, bool) \
                or capacity < 0 or (isinstance(capacity, float)
                                    and not capacity.is_integer()):
            raise SahlError("سعة القناة لازم تكون رقم صحيح صفر أو أكتر")
        self.capacity = int(capacity)
        self._queue = queue.Queue(maxsize=self.capacity)
        self._closed = threading.Event()
        self._lock = threading.Lock()

    @property
    def closed(self):
        return self._closed.is_set()

    def send(self, value, line=None, cancel_check=None):
        # فحص الإغلاق والإدخال تحت نفس القفل اللي بيقفل: قيمة
        # ماتدخلش القناة بعد ما اتقفلت مهما كان توقيت الخيوط
        while True:
            if cancel_check:
                cancel_check(line)
            with self._lock:
                if self.closed:
                    raise SahlError(
                        "القناة مقفولة — ماينفعش تبعت عليها", line)
                try:
                    self._queue.put_nowait(value)
                    return value
                except queue.Full:
                    pass
            time.sleep(0.002)

    def try_send(self, value, line=None):
        with self._lock:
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
    """باث التدفق: باث(قيمة) أو باث.ابث(قيمة) جوه مُنتج تدفق.

    الباث صالح طول ما الجمع شغال بس: لو المنتج خزّنه وناداه بعد
    ما اجمع خلصت، ده خطأ عربي واضح مش توصيل صامت للجامع القديم."""

    def __init__(self, emit):
        self._emit = emit
        self._active = True

    def emit(self, value, line=None):
        if not self._active:
            raise SahlError(
                "«ابث» بتشتغل جوه منتج تدفق أثناء الجمع بس — "
                "الجمع ده خلص خلاص", line)
        return self._emit(value, line)

    def close(self):
        self._active = False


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
            emitter.close()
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


def make_builtins(out, after, background, call_value=None, i18n_state=None):
    """يبني قاموس الدوال المدمجة؛ after/background من المفسر (خيوط)."""
    def b_len(a, line):
        check_arity(a, 1, "طول", line)
        if type(a[0]).__name__ == "SahlAsyncGenerator":
            raise SahlError(
                "المولد غير المتزامن طوله مش معروف قبل ما يخلص "
                "— حوله قائمة بـ انتظر م.الى_قائمة() لو متأكد "
                "إنه بيخلص", line)
        if type(a[0]).__name__ == "SahlGenerator":
            raise SahlError(
                "المولد الكسول طوله مش معروف قبل ما يخلص — "
                "حوله قائمة بـ قائمة(م) لو متأكد إنه بيخلص", line)
        try:
            return len(a[0])  # قائمة/نص/قاموس/مدى
        except TypeError:
            raise SahlError(
                f"«طول» بتشتغل على قائمة أو نص أو قاموس أو مدى، "
                f"مش على {to_text(a[0])}", line)
    def b_append(a, line):
        check_arity(a, 2, "ضيف", line)
        if isinstance(a[0], SahlSet):
            # سقف النمو التدريجي (موجة DL): التجميع/التكرار مسقوفين
            # بـ10 مليون، بس ضيف في حلقة كانت بتعديه بلا حد
            if len(a[0]) >= MAX_SEQUENCE and a[1] not in a[0]:
                raise SahlError(
                    "الطقم الناتج كبير قوي (أكتر من 10 مليون عنصر)",
                    line)
            a[0].add(a[1]); return a[0]
        if not isinstance(a[0], list):
            raise SahlError(
                f"«ضيف» بتضيف لقائمة أو طقم بس، مش لـ {to_text(a[0])}",
                line)
        if len(a[0]) >= MAX_SEQUENCE:
            raise SahlError(
                "القائمة الناتجة كبيرة قوي (أكتر من 10 مليون عنصر)",
                line)
        a[0].append(a[1]); return a[0]
    def _drain_gen(v, line):
        out = []
        while True:
            done, item = v._resume("next", None, line)
            if done:
                return out
            if len(out) >= MAX_SEQUENCE:
                raise SahlError(
                    "القائمة الناتجة كبيرة قوي (أكتر من 10 مليون عنصر)",
                    line)
            out.append(item)
    def b_set(a, line):
        # طقم() فاضي، طقم(قائمة/طقم/نص/قاموس) من عناصرها،
        # طقم(1، 2، 3) من قيم مباشرة
        if not a:
            return SahlSet()
        if len(a) == 1:
            v = a[0]
            if isinstance(v, SahlSet):
                return v.copy()
            if isinstance(v, list):
                return SahlSet(v)
            if isinstance(v, dict):
                return SahlSet(list(v.keys()))
            if isinstance(v, str):
                return SahlSet(list(v))
            if type(v).__name__ == "SahlRange":
                return SahlSet(v.to_list(line))
            if type(v).__name__ == "SahlAsyncGenerator":
                raise SahlError(
                    "«طقم» مايحولش مولد غير متزامن — اجمعه بـ "
                    "انتظر م.الى_قائمة() وبعدين طقم(القائمة)", line)
            if type(v).__name__ == "SahlGenerator":
                return SahlSet(_drain_gen(v, line))
            raise SahlError(
                f"«طقم» بيحول قائمة أو طقم أو نص أو قاموس أو مدى أو مولد، "
                f"مش {to_text(v)}", line)
        return SahlSet(a)
    def b_list(a, line):
        if not a:
            return []
        if len(a) == 1:
            v = a[0]
            if isinstance(v, SahlSet):
                return list(v.items)
            if isinstance(v, list):
                return list(v)
            if isinstance(v, dict):
                return list(v.keys())
            if isinstance(v, str):
                return list(v)
            if type(v).__name__ == "SahlRange":
                return v.to_list(line)
            if type(v).__name__ == "SahlAsyncGenerator":
                raise SahlError(
                    "«قائمة» ماتحولش مولد غير متزامن — استخدم "
                    "انتظر م.الى_قائمة()", line)
            if type(v).__name__ == "SahlGenerator":
                return _drain_gen(v, line)
            raise SahlError(
                f"«قائمة» بتحول طقم أو قائمة أو نص أو قاموس أو مدى أو مولد، "
                f"مش {to_text(v)}", line)
        return list(a)
    def b_str(a, line):
        check_arity(a, 1, "نص", line); return to_text(a[0])
    def b_num(a, line):
        check_arity(a, 1, "رقم", line)
        v = a[0]
        if isinstance(v, bool):
            return 1 if v else 0
        if isinstance(v, (int, float)):
            if type(v) is int and v.bit_length() > 1024:
                # float(عدد ضخم) كان OverflowError إنجليزي؛
                # نفس نتيجة رقم("1e999") في المسارين: لانهاية
                return math.inf if v > 0 else -math.inf
            f = float(v)
            return int(f) if f.is_integer() else f
        if isinstance(v, str):
            # نحو صارم واحد في المفسر وJava (موجة 35): أرقام
            # عربية ٠-٩ وفاصلة عشرية ٫ وفاصلة آلاف ٬ مقبولة،
            # وinf/nan/شرطة سفلية/هيكس مرفوضة في الاتنين بدل
            # ما كل مسار يقبل اللي التاني يرفضه
            s = v.strip()
            for ar, en in zip("٠١٢٣٤٥٦٧٨٩", "0123456789"):
                s = s.replace(ar, en)
            s = s.replace("٫", ".").replace("٬", "")
            import re as _re
            if _re.fullmatch(
                    r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", s):
                f = float(s)
                return int(f) if f.is_integer() else f
        raise SahlError(
            f"مش قادر أحول «{to_text(v)}» لرقم", line)
    def b_type(a, line):
        check_arity(a, 1, "نوع", line)
        return {int: "رقم", float: "رقم", str: "نص", bool: "منطقي",
                list: "قائمة", dict: "قاموس", SahlSet: "طقم",
                type(None): "فاضي"}.get(type(a[0]), "دالة")
    def b_input(a, line):
        return input(to_text(a[0]) if a else "")
    def b_range(a, line):
        if not 1 <= len(a) <= 3:
            raise SahlError(
                f"الدالة «مدى» بتاخد من 1 لـ 3 قيم، جالها {len(a)}", line)
        if any(not isinstance(x, (int, float)) or isinstance(x, bool)
               for x in a):
            raise SahlError("«مدى» بتاخد أرقام بس", line)
        if any(isinstance(x, float) and not math.isfinite(x)
               for x in a):
            # int(inf/nan) كان OverflowError/ValueError خام
            raise SahlError("«مدى» بتاخد أرقام منتهية بس", line)
        if len(a) == 3 and int(a[2]) == 0:
            raise SahlError("خطوة «مدى» ماينفعش تكون صفر", line)
        vals = [int(x) for x in a]
        start = vals[0] if len(vals) > 1 else 0
        stop = vals[1] if len(vals) > 1 else vals[0]
        step = vals[2] if len(vals) > 2 else 1
        # العدد حسابياً قبل len(range): مدى(1e100) كان بيوقع
        # OverflowError إنجليزي («Python int too large») قبل ما
        # سقف موجة CC يتشاف أصلاً (موجة CS). الحساب بأعداد
        # Python الصحيحة دقيق مهما كبرت الحدود، والخطوة الضخمة
        # مع مدى صغير لسه مسموحة (مدى(0,10,1e100) = [0]).
        if step > 0:
            count = max(0, (stop - start + step - 1) // step)
        else:
            count = max(0, (start - stop - step - 1) // (-step))
        if count > 10_000_000:
            # نفس سقف التكرار/التجميع ضد نفاد الذاكرة (موجة CC):
            # مدى(0, 100000000) كان بيخصص قائمة ضخمة في المسارين
            raise SahlError(
                "«مدى» كبير قوي (أكتر من 10 مليون قيمة)", line)
        return list(range(start, stop, step))
    builtins = {
        "طول": b_len, "len": b_len,
        "ضيف": b_append, "append": b_append,
        "نص": b_str, "str": b_str,
        "رقم": b_num, "num": b_num,
        "نوع": b_type, "type": b_type,
        "ادخال": b_input, "input": b_input,
        "مدى": b_range, "range": b_range,
        "طقم": b_set, "set": b_set,
        "قائمة": b_list, "list": b_list,
    }

    # رسم بياني (wave7): نوع/قيم/تسميات/عنوان بتحقق حقيقي في المفسر
    # زي SahlMedia.Chart في APK — حامل قاموس للمعاينة والاختبار.
    def _chart_values(values, kind, line):
        if not isinstance(values, list) or not values:
            raise SahlError("رسم_بياني مستني قائمة قيم مش فاضية", line)
        nums = []
        for v in values:
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise SahlError("قيم الرسم البياني لازم تكون أرقام", line)
            nums.append(v)
        if kind in ("دائري", "pie") and any(v < 0 for v in nums):
            raise SahlError("الرسم الدائري مايقبلش قيم سالبة", line)
        if kind in ("دائري", "pie") and sum(nums) == 0:
            raise SahlError("الرسم الدائري مجموع قيمه صفر", line)
        return nums

    def _chart_labels(labels, count, line):
        if labels is None:
            return []
        if not isinstance(labels, list) or len(labels) != count:
            raise SahlError(
                f"تسميات الرسم لازم تكون قائمة بنفس عدد القيم ({count})",
                line)
        return [to_text(x) for x in labels]

    def b_chart(a, line):
        if not 2 <= len(a) <= 4:
            raise SahlError(
                "رسم_بياني بياخد نوع وقيم وتسميات وعنوان اختياريين: "
                "رسم_بياني(\"دائري\"، [1، 2]، [\"أ\"، \"ب\"]، \"عنوان\")",
                line)
        kind = to_text(a[0])
        if kind not in ("أعمدة", "اعمدة", "خط", "دائري",
                        "bar", "line", "pie"):
            raise SahlError(
                f"نوع رسم بياني مش معروف «{kind}» — أعمدة/خط/دائري", line)
        values = _chart_values(a[1], kind, line)
        labels = _chart_labels(a[2] if len(a) > 2 else None,
                               len(values), line)
        title = to_text(a[3]) if len(a) > 3 and a[3] is not None else ""
        return {"__chart": kind, "__values": values,
                "__labels": labels, "__title": title}

    def b_chart_update(a, line):
        if not 2 <= len(a) <= 3:
            raise SahlError(
                "حدث_رسم بياخد رسم وقيم وتسميات اختيارية", line)
        chart = a[0]
        if not (isinstance(chart, dict) and "__chart" in chart):
            raise SahlError("حدث_رسم محتاج رسم من رسم_بياني(...)", line)
        values = _chart_values(a[1], chart["__chart"], line)
        chart["__values"] = values
        if len(a) > 2:
            chart["__labels"] = _chart_labels(a[2], len(values), line)
        elif chart.get("__labels") and \
                len(chart["__labels"]) != len(values):
            chart["__labels"] = []
        return chart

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
        "حقل_سري": lambda a, line: {"__text": ""},
        "secret_input": lambda a, line: {"__text": ""},
        "عين_قيمة_حقل": lambda a, line: a[0].__setitem__("__text", a[1]) or a[1] if isinstance(a[0], dict) and len(a) > 1 else (a[1] if len(a) > 1 else ""),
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
        # استوديو wave7 — المفسر: قيم رمزية صادقة (الواجهة الحقيقية في APK)
        "شجرة_مشروع": lambda a, line: {"__project_tree": True},
        "اظهر_الاكمال": b_noop("إكمال المحرر"),
        "اكمال_تلقائي": lambda a, line: a[1] if len(a) > 1 else True,
        "تشخيص_تلقائي": lambda a, line: a[1] if len(a) > 1 else True,
        "تشخيص_المحرر": lambda a, line: "التشخيص البصري شغال في تطبيق الاستوديو",
        "خط_وجه_المحرر": lambda a, line: a[1] if len(a) > 1 else "mono",
        "احفظ_في_المشروع": lambda a, line: "src/main.sahl",
        "الملف_المفتوح": lambda a, line: "src/main.sahl",
        "حالة_جيت": lambda a, line: "حالة جيت بتتحسب في تطبيق الاستوديو",
        "هيئ_جيت": lambda a, line: "تهيئة جيت بتتم في تطبيق الاستوديو",
        "لقطة_جيت": lambda a, line: "لقطة جيت بتتاخد في تطبيق الاستوديو",
        "صدر_لبناء_جيت_هاب": lambda a, line: False,
        "تبويب_ترمينال_جديد": lambda a, line: 1,
        "عدد_تبويبات_الترمينال": lambda a, line: 1,
    })
    builtins.update({
        "شريط_تقدم": lambda a, line: {"__progress": a[0] if a else 0},
        "عين_تقدم": lambda a, line: a[1] if len(a) > 1 else 0,
        "مفتاح": lambda a, line: {"__toggle": False, "__label": a[0] if a else ""},
        "قيمة_المفتاح": lambda a, line: a[0].get("__toggle", False) if isinstance(a[0], dict) else False,
        "عين_قيمة_مفتاح": lambda a, line: a[0].__setitem__("__toggle", a[1]) or a[1] if isinstance(a[0], dict) and len(a) > 1 else (a[1] if len(a) > 1 else False),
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
    _secure = SECURE_STORE  # مشترك مع عميل الذكاء (ai_network)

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

    def _secure_load(a):
        # مغلف مهلة موجة 22: قيمة منتهية تتمسح ويرجع الافتراضي
        from .wave22_security import secure_unwrap
        key = to_text(a[0])
        default = a[1] if len(a) > 1 else ""
        if key not in _secure:
            return default
        value, expired = secure_unwrap(_secure[key])
        if expired:
            del _secure[key]
            return default
        return value

    builtins.update({
        "ناتيف": b_native, "native_call": b_native,
        "مكتبة_ناتيف": b_native_lib, "native_library": b_native_lib,
        # موجة 25: استعلام ناتيف صادق في المفسر (مفيش مكتبة محملة)
        "هل_ناتيف_محمل": lambda a, line: False,
        "native_loaded": lambda a, line: False,
        "دوال_ناتيف": lambda a, line: [],
        "native_functions": lambda a, line: [],
        "معلومات_ناتيف": lambda a, line: {
            "المكتبة": "", "محمل": False, "الدوال": []},
        "native_info": lambda a, line: {
            "المكتبة": "", "محمل": False, "الدوال": []},
        # المفسر: ذاكرة مؤقتة بس (مش مشفرة) — التشفير الحقيقي في APK
        "احفظ_آمن": lambda a, line: _secure.__setitem__(
            to_text(a[0]), a[1]) or a[1],
        "secure_save": lambda a, line: _secure.__setitem__(
            to_text(a[0]), a[1]) or a[1],
        "اقرا_آمن": lambda a, line: _secure_load(a),
        "secure_load": lambda a, line: _secure_load(a),
        "امسح_آمن": lambda a, line: _secure.pop(to_text(a[0]), None) is not None,
        "secure_remove": lambda a, line: _secure.pop(
            to_text(a[0]), None) is not None,
    })
    # ---- مقبس ويب WebSocket (wave5) — عميل حقيقي في المفسر وAPK ----
    def b_websocket(a, line):
        if not 1 <= len(a) <= 3:
            raise SahlError(
                "مقبس_ويب بتاخد رابط وخيارات/دالة رسالة اختيارية: "
                "مقبس_ويب(\"wss://...\"، دالة(رسالة) { ... })", line)
        options = a[1] if len(a) > 1 else None
        callback = a[2] if len(a) > 2 else None
        return _ai_network().open_websocket(
            a[0], options, callback, line, call_value)

    builtins.update({
        "مقبس_ويب": b_websocket, "websocket": b_websocket,
        "ابعت_مقبس": lambda a, line: _ai_network().ws_send(a, line),
        "websocket_send": lambda a, line: _ai_network().ws_send(a, line),
        "استقبل_مقبس": lambda a, line: _ai_network().ws_receive(a, line),
        "websocket_receive": lambda a, line: _ai_network().ws_receive(a, line),
        "اقفل_مقبس": lambda a, line: _ai_network().ws_close(a, line),
        "websocket_close": lambda a, line: _ai_network().ws_close(a, line),
        "حالة_مقبس": lambda a, line: _ai_network().ws_status(a, line),
        "websocket_status": lambda a, line: _ai_network().ws_status(a, line),
    })
    # ---- متصفح وميديا (0.7 + wave5) — المفسر: نموذج حالة رمزي ----
    # نفس دلالات SahlWeb في الـAPK: تبويبات/مجموعات/متخفي (من غير
    # سجل)/سجل قابل للبحث/مفضلة بمجلدات/تنزيلات/بروكسي/سطح مكتب.
    # الشبكة الحقيقية والكوكيز والتنزيل الفعلي في الـAPK بس.
    def _tab(url="", incognito=False, group=""):
        return {"url": url, "incognito": incognito, "group": group,
                "desktop": False}
    def _browser(a, line):
        home = a[0] if a else ""
        b = {"__browser": home, "__tabs_list": [_tab(home)],
                "__current": 0, "__history": [], "__bookmarks": [],
                "__downloads": [], "__extensions": [], "__proxy": "",
                "__find": ""}
        if home:
            b["__history"] = [f"{home}\t{home}"]
        return b
    def _is_browser(v):
        return isinstance(v, dict) and "__tabs_list" in v
    def _cur(b):
        return b["__tabs_list"][b["__current"]] if _is_browser(b) else None
    def _record_history(b, url):
        t = _cur(b)
        if t is None or t["incognito"] or not url:
            return
        b["__history"] = [h for h in b["__history"]
                          if not h.endswith("\t" + str(url))]
        b["__history"].insert(0, f"{url}\t{url}")
    def b_load(a, line):
        if _is_browser(a[0]):
            _cur(a[0])["url"] = a[1]
            a[0]["__browser"] = a[1]
            _record_history(a[0], a[1])
        return a[1]
    def b_new_tab(incognito=False):
        def fn(a, line):
            if not _is_browser(a[0]):
                return 1
            url = a[1] if len(a) > 1 else ""
            a[0]["__tabs_list"].append(_tab(url, incognito))
            a[0]["__current"] = len(a[0]["__tabs_list"]) - 1
            a[0]["__browser"] = url
            _record_history(a[0], url)
            return len(a[0]["__tabs_list"])
        return fn
    def b_close_tab(a, line):
        if _is_browser(a[0]) and len(a[0]["__tabs_list"]) > 1:
            del a[0]["__tabs_list"][a[0]["__current"]]
            a[0]["__current"] = max(0, a[0]["__current"] - 1)
            a[0]["__browser"] = _cur(a[0])["url"]
        return len(a[0]["__tabs_list"]) if _is_browser(a[0]) else 1
    def b_switch_tab(a, line):
        if _is_browser(a[0]):
            i = int(a[1])
            if 0 <= i < len(a[0]["__tabs_list"]):
                a[0]["__current"] = i
                a[0]["__browser"] = _cur(a[0])["url"]
            return a[0]["__current"]
        return 0
    def _ensure_tab(b):
        if not b["__tabs_list"]:
            b["__tabs_list"].append(_tab(""))
        b["__current"] = max(0, min(b["__current"],
                                    len(b["__tabs_list"]) - 1))
        b["__browser"] = _cur(b)["url"]
    def b_close_incognito(a, line):
        if not _is_browser(a[0]):
            return 0
        before = len(a[0]["__tabs_list"])
        a[0]["__tabs_list"] = [t for t in a[0]["__tabs_list"]
                               if not t["incognito"]]
        _ensure_tab(a[0])
        return before - len(a[0]["__tabs_list"])
    def b_set_group(a, line):
        if _is_browser(a[0]):
            _cur(a[0])["group"] = str(a[1]).strip()
            return _cur(a[0])["group"]
        return ""
    def b_move_group(a, line):
        if _is_browser(a[0]):
            i = int(a[1])
            if 0 <= i < len(a[0]["__tabs_list"]):
                a[0]["__tabs_list"][i]["group"] = str(a[2]).strip()
                return a[0]["__tabs_list"][i]["group"]
        return ""
    def b_groups(a, line):
        if not _is_browser(a[0]):
            return []
        by = {}
        for i, t in enumerate(a[0]["__tabs_list"]):
            if t["group"]:
                by.setdefault(t["group"], []).append(i)
        return [f"{g}\t{len(v)}\t{','.join(str(i) for i in v)}"
                for g, v in by.items()]
    def b_close_group(a, line):
        if _is_browser(a[0]):
            g = str(a[1]).strip()
            a[0]["__tabs_list"] = [t for t in a[0]["__tabs_list"]
                                   if t["group"] != g]
            _ensure_tab(a[0])
            return len(a[0]["__tabs_list"])
        return 0
    def b_search_history(a, line):
        if not _is_browser(a[0]):
            return []
        q = str(a[1]).strip().lower() if len(a) > 1 else ""
        return [h for h in a[0]["__history"] if q in h.lower()]
    def _bookmark_rows(b):
        rows = []
        for line_ in b["__bookmarks"]:
            p = line_.split("\t")
            rows.append(p if len(p) >= 3 else ["", p[0],
                                                p[1] if len(p) > 1 else ""])
        return rows
    def b_add_bookmark(folder_arg=False):
        def fn(a, line):
            if not _is_browser(a[0]):
                return True
            folder = str(a[3]).strip() if folder_arg and len(a) > 3 else ""
            rows = [r for r in _bookmark_rows(a[0]) if r[2] != str(a[2])]
            rows.insert(0, [folder, str(a[1]), str(a[2])])
            a[0]["__bookmarks"] = ["\t".join(r) for r in rows]
            return True
        return fn
    def b_bookmark_folders(a, line):
        if not _is_browser(a[0]):
            return []
        counts = {}
        for r in _bookmark_rows(a[0]):
            counts[r[0]] = counts.get(r[0], 0) + 1
        return [f"{f}\t{n}" for f, n in counts.items()]
    def b_bookmarks_in_folder(a, line):
        if not _is_browser(a[0]):
            return []
        folder = str(a[1]).strip() if len(a) > 1 else ""
        return [f"{r[1]}\t{r[2]}" for r in _bookmark_rows(a[0])
                if r[0] == folder]
    def b_clear_folder(a, line):
        if not _is_browser(a[0]):
            return 0
        folder = str(a[1]).strip() if len(a) > 1 else ""
        rows = _bookmark_rows(a[0])
        kept = [r for r in rows if r[0] != folder]
        a[0]["__bookmarks"] = ["\t".join(r) for r in kept]
        return len(rows) - len(kept)
    def b_download(a, line):
        # المفسر مبيزّلش فعلاً؛ بيسجل في قائمة التنزيلات الرمزية
        # (المتخفي مش بيتسجل، زي الـAPK) والحالة «مسجل».
        if _is_browser(a[0]) and len(a) > 1:
            if not _cur(a[0])["incognito"]:
                name = str(a[1]).rstrip("/").rsplit("/", 1)[-1] or str(a[1])
                a[0]["__downloads"].insert(
                    0, f"{name}\t{a[1]}\tمسجل")
        return True
    def b_desktop(a, line):
        if _is_browser(a[0]):
            _cur(a[0])["desktop"] = bool(a[1])
            return _cur(a[0])["desktop"]
        return False
    def b_browser_setting(a, line):
        if _is_browser(a[0]) and str(a[1]) in ("سطح_مكتب", "desktop"):
            return b_desktop([a[0], a[2]], line)
        if _is_browser(a[0]) and str(a[1]) in ("داكن", "dark"):
            a[0].setdefault("__web_card", {})["dark"] = bool(a[2])
            return True
        if _is_browser(a[0]) and str(a[1]) in ("جافاسكربت", "javascript"):
            a[0].setdefault("__web_card", {})["javascript"] = bool(a[2])
            return True
        return True
    def _valid_proxy(hp):
        p = str(hp).strip().split(":", 1)
        if len(p) != 2 or not p[0] or " " in p[0] or "/" in p[0]:
            return False
        try:
            return 1 <= int(p[1]) <= 65535
        except ValueError:
            return False
    def b_set_proxy(a, line):
        # المفسر: حفظ الإعداد بس؛ التطبيق الفعلي في الـAPK عبر
        # androidx.webkit ProxyController (بيرجع غلط لو مش مربوطة).
        if _is_browser(a[0]) and _valid_proxy(a[1]):
            a[0]["__proxy"] = str(a[1]).strip()
            return True
        return False
    def _web_card(a, line):
        # بطاقة_ويب في المفسر: نفس نموذج المتصفح + خيارات البطاقة
        # (ارتفاع/شريط/داكن/جافاسكربت/جسر/نطاقات) بنفس حدود الـAPK.
        b = _browser(a, line)
        opts = a[1] if len(a) > 1 else None
        card = {"height": 320, "toolbar": True, "dark": "auto",
                "javascript": True, "title": "", "bridge_hosts": []}
        if isinstance(opts, (int, float)) and not isinstance(opts, bool):
            card["height"] = max(160, min(720, int(opts) or 320))
        elif isinstance(opts, dict):
            def pick(*keys):
                for k in keys:
                    if k in opts:
                        return opts[k]
                return None
            h = pick("ارتفاع", "height")
            if h is not None:
                card["height"] = max(160, min(720, int(h) or 320))
            bar = pick("شريط", "toolbar")
            if bar is not None:
                card["toolbar"] = bool(bar)
            js = pick("جافاسكربت", "javascript", "js")
            if js is not None:
                card["javascript"] = bool(js)
            dark = pick("داكن", "dark")
            if isinstance(dark, bool):
                card["dark"] = dark
            elif dark is not None:
                d = str(dark).strip().lower()
                card["dark"] = (True if d in ("داكن", "dark")
                                else False if d in ("فاتح", "light")
                                else "auto")
            title = pick("عنوان", "title")
            if title is not None:
                card["title"] = str(title)
            hosts = pick("نطاقات_الجسر", "bridge_hosts", "bridgeHosts")
            if isinstance(hosts, list):
                card["bridge_hosts"] = [str(x).strip().lower()
                                        for x in hosts]
            elif hosts:
                card["bridge_hosts"] = [x.strip().lower() for x in
                                        str(hosts).split(",") if x.strip()]
            bridge = pick("جسر", "bridge")
            if bridge is not None:
                b["__bridge"] = bridge
        b["__web_card"] = card
        b.setdefault("__bridge", None)
        b["__card_error"] = ""
        return b
    def b_web_bridge(a, line):
        if _is_browser(a[0]) and len(a) > 1 and a[1] is not None:
            a[0]["__bridge"] = a[1]
            return True
        return False
    def b_remove_web_bridge(a, line):
        if _is_browser(a[0]):
            a[0]["__bridge"] = None
            return True
        return False
    def b_web_card_state(a, line):
        b = a[0] if a else None
        card = b.get("__web_card", {}) if _is_browser(b) else {}
        dark = card.get("dark", "auto")
        url = _cur(b)["url"] if _is_browser(b) else ""
        error = b.get("__card_error", "") if _is_browser(b) else ""
        bridge = bool(_is_browser(b) and b.get("__bridge") is not None)
        return {"رابط": url, "url": url, "عنوان": "", "title": "",
                "تقدم": 0, "progress": 0, "بيحمل": False,
                "loading": False, "خطأ": error, "error": error,
                "داكن": dark is True, "dark": dark is True,
                "جسر": bridge, "bridge": bridge,
                "بطاقة": bool(card), "card": bool(card),
                "ارتفاع": card.get("height", 320),
                "height": card.get("height", 320)}
    def b_gecko_install(a, line):
        # تثبيت WebExtension الحقيقي في APK جيكو بس (compile proof)
        if isinstance(a[0], dict):
            a[0]["__gecko_extension"] = (
                a[1] if len(a) > 1 and a[1] else "ublock-origin")
        return True
    builtins.update({
        "متصفح": _browser, "عارض_ويب": _browser, "webview": _browser,
        "browser": _browser,
        "بطاقة_ويب": _web_card, "web_card": _web_card,
        "جسر_ويب": b_web_bridge, "web_bridge": b_web_bridge,
        "اقفل_جسر_ويب": b_remove_web_bridge,
        "remove_web_bridge": b_remove_web_bridge,
        "حالة_بطاقة_ويب": b_web_card_state,
        "web_card_state": b_web_card_state,
        # جيكو في المفسر: قيمة رمزية (التشغيل الحقيقي في الـAPK بس)
        "متصفح_جيكو": lambda a, line: {"__gecko": a[0] if a else ""},
        "geckoview": lambda a, line: {"__gecko": a[0] if a else ""},
        "متصفح_جيكو_متخفي": lambda a, line: {
            "__gecko": a[0] if a else "", "__private": True},
        "gecko_private": lambda a, line: {
            "__gecko": a[0] if a else "", "__private": True},
        "افتح_في_جيكو": lambda a, line: a[0].__setitem__("__gecko", a[1]) or a[1] if isinstance(a[0], dict) else a[1],
        "رجوع_جيكو": lambda a, line: True, "تقدم_جيكو": lambda a, line: True,
        "حدث_جيكو": lambda a, line: True,
        "سطح_مكتب_جيكو": lambda a, line: a[0].__setitem__(
            "__gecko_desktop", bool(a[1])) or bool(a[1])
            if isinstance(a[0], dict) else False,
        "ثبت_اضافة_جيكو": b_gecko_install,
        "install_gecko_extension": b_gecko_install,
        "اضافات_جيكو": lambda a, line: (
            [a[0]["__gecko_extension"]]
            if isinstance(a[0], dict) and "__gecko_extension" in a[0]
            else []),
        "بروكسي_جيكو": lambda a, line: a[0].__setitem__(
            "__gecko_proxy", str(a[1])) or _valid_proxy(a[1])
            if isinstance(a[0], dict) else False,
        "افتح_في_المتصفح": b_load, "web_load": b_load,
        "رجوع_متصفح": lambda a, line: True, "تقدم_متصفح": lambda a, line: True,
        "حدث_المتصفح": lambda a, line: True, "اوقف_المتصفح": lambda a, line: True,
        "رابط_الحالي": lambda a, line: _cur(a[0])["url"] if _is_browser(a[0]) else "",
        "عنوان_الصفحة": lambda a, line: "",
        "تبويب_جديد": b_new_tab(False), "new_tab": b_new_tab(False),
        "تبويب_متخفي": b_new_tab(True), "incognito_tab": b_new_tab(True),
        "هل_متخفي": lambda a, line: bool(
            _cur(a[0])["incognito"]) if _is_browser(a[0]) else False,
        "اقفل_المتخفي": b_close_incognito,
        "close_incognito": b_close_incognito,
        "اقفل_تبويب": b_close_tab, "بدل_تبويب": b_switch_tab,
        "عدد_التبويبات": lambda a, line: len(
            a[0]["__tabs_list"]) if _is_browser(a[0]) else 1,
        "مجموعة_تبويب": b_set_group, "tab_group": b_set_group,
        "انقل_تبويب_لمجموعة": b_move_group,
        "مجموعة_التبويب_الحالي": lambda a, line: (
            _cur(a[0])["group"] if _is_browser(a[0]) else ""),
        "مجموعات_التبويبات": b_groups, "tab_groups": b_groups,
        "اقفل_مجموعة": b_close_group, "close_tab_group": b_close_group,
        "سجل_المتصفح": lambda a, line: list(
            a[0]["__history"]) if _is_browser(a[0]) else [],
        "ابحث_في_السجل": b_search_history,
        "search_history": b_search_history,
        "امسح_السجل": lambda a, line: (
            a[0].__setitem__("__history", []) or True
            if _is_browser(a[0]) else True),
        "ضيف_مفضلة": b_add_bookmark(False),
        "ضيف_مفضلة_في_مجلد": b_add_bookmark(True),
        "المفضلة": lambda a, line: [
            f"{r[1]}\t{r[2]}" for r in _bookmark_rows(a[0])]
            if _is_browser(a[0]) else [],
        "مجلدات_المفضلة": b_bookmark_folders,
        "bookmark_folders": b_bookmark_folders,
        "مفضلة_مجلد": b_bookmarks_in_folder,
        "bookmarks_in_folder": b_bookmarks_in_folder,
        "امسح_مجلد_مفضلة": b_clear_folder,
        "نزل_رابط": b_download, "download_url": b_download,
        "التنزيلات": lambda a, line: list(
            a[0]["__downloads"]) if _is_browser(a[0]) else [],
        "downloads": lambda a, line: list(
            a[0]["__downloads"]) if _is_browser(a[0]) else [],
        "امسح_التنزيلات": lambda a, line: (
            a[0].__setitem__("__downloads", []) or True
            if _is_browser(a[0]) else True),
        "افتح_التنزيلات": lambda a, line: True,
        "open_downloads": lambda a, line: True,
        "اعداد_متصفح": b_browser_setting,
        "وضع_سطح_المكتب": b_desktop, "desktop_mode": b_desktop,
        "هل_سطح_مكتب": lambda a, line: bool(
            _cur(a[0])["desktop"]) if _is_browser(a[0]) else False,
        "ابحث_في_الصفحة": lambda a, line: (
            a[0].__setitem__("__find", str(a[1])) or True
            if _is_browser(a[0]) and len(a) > 1 else True),
        "التالي_في_الصفحة": lambda a, line: True,
        "السابق_في_الصفحة": lambda a, line: True,
        "اقفل_بحث_الصفحة": lambda a, line: True,
        "اعداد_بروكسي": b_set_proxy, "set_proxy": b_set_proxy,
        "امسح_بروكسي": lambda a, line: (
            a[0].__setitem__("__proxy", "") or True
            if _is_browser(a[0]) else True),
        "البروكسي": lambda a, line: (
            a[0].get("__proxy", "") if _is_browser(a[0]) else ""),
        # المفسر بيفرض شبكة موجودة للمعاينة؛ الكشف الحقيقي في APK
        "هل_متصل": lambda a, line: True,
        "متصل_بالشبكة": lambda a, line: True,
        "is_online": lambda a, line: True,
        # كشف VPN بس — سهل مفيهاش VpnService (docs/browser.md)
        "في_بي_ان_شغال": lambda a, line: False,
        "vpn_active": lambda a, line: False,
        "لعبة_اوفلاين": lambda a, line: True,
        "offline_game": lambda a, line: True,
        "امسح_بيانات_المتصفح": lambda a, line: (
            a[0].__setitem__("__history", []) or True
            if _is_browser(a[0]) else True),
        "عند_تحميل_صفحة": lambda a, line: a[1] if len(a) > 1 else None,
        "اضافة_متصفح": lambda a, line: a[0]["__extensions"].append(a[1]) or True if _is_browser(a[0]) else True,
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
        "رسم_بياني": b_chart,
        "chart": b_chart,
        "حدث_رسم": b_chart_update,
        "بطارية": lambda a, line: 100, "انسخ": b_noop("نسخ"),
        "اتصل": b_noop("اتصال"), "ابعت_رسالة": b_noop("رسالة"),
        "ابعت_ايميل": b_noop("إيميل"),
    })
    # ---- جسور AndroidX (wave5) — المفسر: حالة رمزية بنفس الدلالات ----
    # الحقيقي في الـAPK بس (CameraX/Media3/Room/WorkManager مربوطة
    # من Maven). هنا: كاميرا/مشغل قيم رمزية، روم قاموس في الذاكرة
    # (مش دائم)، وورك تسجيل + نفس فحص حدود WorkManager.
    _room_dbs = {}
    _work_jobs = {}

    def _is_fn_value(v):
        return type(v).__name__ == "SahlFunction" or (
            isinstance(v, tuple) and bool(v) and v[0] == "builtin")

    def b_camerax(a, line):
        lens = to_text(a[0]) if a else "خلفية"
        return {"__camerax": lens, "__torch": False}

    def b_capture(a, line):
        path = "Pictures/sahl-capture.jpg"
        if len(a) > 1 and _is_fn_value(a[1]):
            return ("__sahl_call__", a[1], [path], line)
        if a and _is_fn_value(a[0]):
            return ("__sahl_call__", a[0], [path], line)
        return path

    def b_switch_camera(a, line):
        cam = a[0] if a and isinstance(a[0], dict) else {}
        cam["__camerax"] = ("خلفية" if cam.get("__camerax") == "أمامية"
                            else "أمامية")
        return cam["__camerax"]

    def b_torch(a, line):
        if a and isinstance(a[0], dict):
            a[0]["__torch"] = truthy(a[1]) if len(a) > 1 else True
        return True

    def b_media3(a, line):
        return {"__media3": a[0] if a else "", "__playing": True,
                "__position": 0, "__rate": 1}

    def b_player_load(a, line):
        if a and isinstance(a[0], dict) and len(a) > 1:
            a[0]["__media3"] = a[1]
            a[0]["__position"] = 0
            a[0]["__playing"] = True
            return a[1]
        return False

    def b_player_seek(a, line):
        if a and isinstance(a[0], dict) and len(a) > 1:
            a[0]["__position"] = max(0, a[1])
            return a[0]["__position"]
        return 0

    def b_room_open(a, line):
        name = to_text(a[0]) if a else "sahl"
        return _room_dbs.setdefault(
            name, {"__room": name, "__kv": {}})

    def _room_kv(db):
        return db["__kv"] if isinstance(db, dict) and "__kv" in db else {}

    def b_room_put(a, line):
        if len(a) < 3:
            raise SahlError("روم_احفظ(قاعدة، مفتاح، قيمة)", line)
        _room_kv(a[0])[to_text(a[1])] = (
            None if a[2] is None else to_text(a[2]))
        return a[2]

    def b_room_get(a, line):
        if len(a) < 2:
            raise SahlError("روم_اقرا(قاعدة، مفتاح، بديل?)", line)
        fallback = a[2] if len(a) > 2 else ""
        value = _room_kv(a[0]).get(to_text(a[1]), fallback)
        return fallback if value is None else value

    def b_room_remove(a, line):
        if len(a) < 2:
            raise SahlError("روم_امسح(قاعدة، مفتاح)", line)
        return _room_kv(a[0]).pop(to_text(a[1]), None) is not None

    def b_work_enqueue(a, line):
        if len(a) < 3:
            raise SahlError(
                "عمل_وورك(اسم، تأخير_ثواني، عنوان، نص) أو "
                "عمل_وورك(اسم، عنوان، نص)", line)
        name = to_text(a[0])
        delay = a[1] if len(a) > 3 else 0
        if not isinstance(delay, (int, float)) or isinstance(delay, bool) \
                or delay < 0:
            raise SahlError("تأخير عمل_وورك مايكونش سالب", line)
        _work_jobs[name] = {"اسم": name, "دوري": False,
                            "تأخير": delay}
        print(f"[عمل وورك: {name}]", file=out)
        return name

    def b_work_periodic(a, line):
        if len(a) < 4:
            raise SahlError(
                "عمل_وورك_دوري(اسم، كل_دقائق، عنوان، نص)", line)
        if not isinstance(a[1], (int, float)) or isinstance(a[1], bool) \
                or a[1] < 15:
            raise SahlError(
                "عمل_وورك_دوري أقل فترة له 15 دقيقة (حد WorkManager "
                f"نفسه) — جاله {a[1]!r}", line)
        name = to_text(a[0])
        _work_jobs[name] = {"اسم": name, "دوري": True,
                            "كل_دقائق": a[1]}
        print(f"[عمل وورك دوري: {name}]", file=out)
        return name

    builtins.update({
        "كاميرا_احترافية": b_camerax, "camerax": b_camerax,
        "التقط_صورة": b_capture, "capture_photo": b_capture,
        "بدل_كاميرا": b_switch_camera, "switch_camera": b_switch_camera,
        "كشاف_كاميرا": b_torch, "camera_torch": b_torch,
        "اقفل_كاميرا": lambda a, line: True,
        "close_camera": lambda a, line: True,
        "مشغل_احترافي": b_media3, "media3_player": b_media3,
        "شغل_مشغل": lambda a, line: a[0].__setitem__(
            "__playing", True) or True if a and isinstance(a[0], dict)
            else True,
        "play_player": lambda a, line: True,
        "اوقف_مشغل": lambda a, line: a[0].__setitem__(
            "__playing", False) or True if a and isinstance(a[0], dict)
            else True,
        "pause_player": lambda a, line: True,
        "حمل_مشغل": b_player_load, "load_player": b_player_load,
        "قدم_مشغل": b_player_seek, "seek_player": b_player_seek,
        "موضع_مشغل": lambda a, line: a[0].get("__position", 0)
            if a and isinstance(a[0], dict) else 0,
        "player_position": lambda a, line: 0,
        "مدة_مشغل": lambda a, line: 0, "player_duration": lambda a, line: 0,
        "سرعة_مشغل": lambda a, line: a[1] if len(a) > 1 else False,
        "player_rate": lambda a, line: a[1] if len(a) > 1 else False,
        "اقفل_مشغل": lambda a, line: True,
        "release_player": lambda a, line: True,
        "قاعدة_روم": b_room_open, "room_db": b_room_open,
        "روم_احفظ": b_room_put, "room_put": b_room_put,
        "روم_اقرا": b_room_get, "room_get": b_room_get,
        "روم_امسح": b_room_remove, "room_remove": b_room_remove,
        "روم_الكل": lambda a, line: dict(_room_kv(a[0])) if a else {},
        "room_all": lambda a, line: dict(_room_kv(a[0])) if a else {},
        "اقفل_روم": lambda a, line: True,
        "close_room": lambda a, line: True,
        "عمل_وورك": b_work_enqueue, "enqueue_work": b_work_enqueue,
        "عمل_وورك_دوري": b_work_periodic,
        "periodic_workmanager": b_work_periodic,
        "الغ_وورك": lambda a, line: _work_jobs.pop(
            to_text(a[0]), None) is not None if a else False,
        "cancel_workmanager": lambda a, line: True,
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

    # ---- محرك ألعاب 2D (wave6) — المفسر: لوحة رمزية ----
    # نفس دلالات SahlGame على أندرويد من غير سطح حقيقي: اللوحة
    # قاموس بحالة (أبعاد/إطارات/رسمات مسجلة/إيقاف)، عند_رسم
    # بيسجل الدالة ويناديها إطاراً رمزياً واحداً بفرق 1/60 عشان
    # منطق اللعبة يتنفذ ويتفحص، وخطوة_لعبة بتنادي إطارات حتمية
    # إضافية، ومحاكاة_لمس بتنادي عند_لمس. الرسم بره عند_رسم خطأ
    # عربي زي الـAPK بالضبط. الصوت تسجيل رمزي (مفيش سماعة هنا).
    _game_current = []

    def _game_arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            raise SahlError(
                f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}", line)

    def _is_board(v):
        return isinstance(v, dict) and bool(v.get("__game"))

    def _board(a, name, line):
        if not a or not _is_board(a[0]):
            raise SahlError(
                f"«{name}» محتاجة لوحة من لوحة_لعبة(...) أول قيمة", line)
        return a[0]

    def _call_cb(fn, args, line):
        # دالة رد بمعاملات أقل من اللي بنبعته (دالة(فرق) بس مثلاً)
        # بتاخد أول معاملاتها — زي Java اللي بيقرأ args[i] بس.
        params = getattr(fn, "params", None)
        if params is not None and len(args) > len(params):
            args = args[:len(params)]
        if call_value is not None:
            return call_value(fn, args, line)
        return ("__sahl_call__", fn, args, line)

    def _game_frame(board, dt, line):
        board["__elapsed"] = board.get("__elapsed", 0) + dt
        board["__frames"] = board.get("__frames", 0) + 1
        fn = board.get("__draw_fn")
        if fn is None:
            return True
        _game_current.append(board)
        try:
            _call_cb(fn, [dt, board["__elapsed"]], line)
        finally:
            _game_current.pop()
        return True

    def b_game_canvas(a, line):
        _game_arity(a, 0, 2, "لوحة_لعبة", line)
        height = a[0] if a and isinstance(a[0], (int, float)) \
            and not isinstance(a[0], bool) else 440
        return {"__game": True, "__width": 360,
                "__height": max(120, int(height)),
                "__bg": to_text(a[1]) if len(a) > 1 else "#FBFBF9",
                "__draws": [], "__frames": 0, "__elapsed": 0,
                "__paused": False, "__closed": False,
                "__draw_fn": None, "__touch_fn": None,
                "__sprites": [], "__beeps": []}

    def b_on_draw(a, line):
        _game_arity(a, 2, 2, "عند_رسم", line)
        board = _board(a, "عند_رسم", line)
        board["__draw_fn"] = a[1]
        if not board["__paused"] and not board["__closed"]:
            _game_frame(board, 1 / 60, line)  # إطار رمزي واحد
        return True

    def b_on_touch(a, line):
        _game_arity(a, 2, 2, "عند_لمس", line)
        _board(a, "عند_لمس", line)["__touch_fn"] = a[1]
        return True

    def b_game_step(a, line):
        _game_arity(a, 1, 2, "خطوة_لعبة", line)
        board = _board(a, "خطوة_لعبة", line)
        if board["__closed"]:
            return False
        dt = a[1] if len(a) > 1 and isinstance(a[1], (int, float)) \
            else 1 / 60
        return _game_frame(board, dt, line)

    def b_sim_touch(a, line):
        _game_arity(a, 3, 4, "محاكاة_لمس", line)
        board = _board(a, "محاكاة_لمس", line)
        fn = board.get("__touch_fn")
        if fn is None:
            return False
        _call_cb(fn, [a[1], a[2],
                      to_text(a[3]) if len(a) > 3 else "نزول"], line)
        return True

    def _draw(name, lo, hi):
        def f(a, line):
            _game_arity(a, lo, hi, name, line)
            if not _game_current:
                raise SahlError(
                    f"«{name}» بتشتغل جوه عند_رسم بس: "
                    f"عند_رسم(لوحة، دالة(فرق) {{ {name}(...) }})", line)
            _game_current[-1]["__draws"].append((name, list(a)))
            return True
        return f

    def b_beep(a, line):
        _game_arity(a, 0, 2, "صوت_لعبة", line)
        freq = a[0] if a and isinstance(a[0], (int, float)) else 880
        ms = a[1] if len(a) > 1 and isinstance(a[1], (int, float)) else 120
        freq = max(50, min(4000, freq))
        ms = max(20, min(1000, ms))
        if _game_current:
            _game_current[-1]["__beeps"].append((freq, ms))
        print(f"[صوت لعبة: {to_text(freq)}Hz لمدة {to_text(ms)}ms]",
              file=out)
        return True

    def _num(v, name, line):
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            raise SahlError(f"«{name}» بتاخد أرقام بس، جالها {to_text(v)}",
                            line)
        return float(v)

    def b_circles(a, line):
        _game_arity(a, 6, 6, "تصادم_دائرتين", line)
        x1, y1, r1, x2, y2, r2 = [_num(v, "تصادم_دائرتين", line)
                                   for v in a]
        return (x1 - x2) ** 2 + (y1 - y2) ** 2 <= (abs(r1) + abs(r2)) ** 2

    def b_rects(a, line):
        _game_arity(a, 8, 8, "تصادم_مستطيلين", line)
        x1, y1, w1, h1, x2, y2, w2, h2 = [
            _num(v, "تصادم_مستطيلين", line) for v in a]
        return (x1 < x2 + w2 and x1 + w1 > x2
                and y1 < y2 + h2 and y1 + h1 > y2)

    def b_point_rect(a, line):
        _game_arity(a, 6, 6, "نقطة_داخل_مستطيل", line)
        x, y, rx, ry, w, h = [_num(v, "نقطة_داخل_مستطيل", line)
                               for v in a]
        return rx <= x <= rx + w and ry <= y <= ry + h

    def b_point_circle(a, line):
        _game_arity(a, 5, 5, "نقطة_داخل_دائرة", line)
        x, y, cx, cy, r = [_num(v, "نقطة_داخل_دائرة", line) for v in a]
        return (x - cx) ** 2 + (y - cy) ** 2 <= abs(r) ** 2

    def b_distance(a, line):
        _game_arity(a, 4, 4, "مسافة_بين", line)
        x1, y1, x2, y2 = [_num(v, "مسافة_بين", line) for v in a]
        d = ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
        return int(d) if d == int(d) else d

    builtins.update({
        "لوحة_لعبة": b_game_canvas, "game_canvas": b_game_canvas,
        "عند_رسم": b_on_draw, "on_game_draw": b_on_draw,
        "عند_لمس": b_on_touch, "on_game_touch": b_on_touch,
        "رسم_خلفية": _draw("رسم_خلفية", 0, 1),
        "draw_background": _draw("رسم_خلفية", 0, 1),
        "مسح_لوحة": _draw("رسم_خلفية", 0, 1),
        "رسم_دائرة": _draw("رسم_دائرة", 3, 4),
        "draw_circle": _draw("رسم_دائرة", 3, 4),
        "رسم_حلقة": _draw("رسم_حلقة", 3, 5),
        "draw_ring": _draw("رسم_حلقة", 3, 5),
        "رسم_مستطيل": _draw("رسم_مستطيل", 4, 6),
        "draw_rect": _draw("رسم_مستطيل", 4, 6),
        "رسم_خط": _draw("رسم_خط", 4, 6),
        "draw_line": _draw("رسم_خط", 4, 6),
        "رسم_نص": _draw("رسم_نص", 3, 5),
        "draw_text": _draw("رسم_نص", 3, 5),
        "رسم_نجمة": _draw("رسم_نجمة", 3, 5),
        "draw_star": _draw("رسم_نجمة", 3, 5),
        "رسم_مثلث": _draw("رسم_مثلث", 3, 4),
        "draw_triangle": _draw("رسم_مثلث", 3, 4),
        "رسم_شكل": _draw("رسم_شكل", 4, 5),
        "draw_shape": _draw("رسم_شكل", 4, 5),
        "رسم_صورة": _draw("رسم_صورة", 3, 5),
        "draw_sprite": _draw("رسم_صورة", 3, 5),
        "حمل_صورة_لعبة": lambda a, line: (
            _game_arity(a, 2, 2, "حمل_صورة_لعبة", line),
            _board(a, "حمل_صورة_لعبة", line)["__sprites"].append(
                to_text(a[1])),
            False)[-1],  # المفسر مفيهوش assets: التحميل الحقيقي في APK
        "load_sprite": lambda a, line: False,
        "اوقف_لعبة": lambda a, line: (
            _board(a, "اوقف_لعبة", line).__setitem__("__paused", True)
            or True),
        "pause_game": lambda a, line: (
            _board(a, "pause_game", line).__setitem__("__paused", True)
            or True),
        "شغل_لعبة": lambda a, line: (
            _board(a, "شغل_لعبة", line).__setitem__("__paused", False)
            or True),
        "استأنف_لعبة": lambda a, line: (
            _board(a, "استأنف_لعبة", line).__setitem__("__paused", False)
            or True),
        "resume_game": lambda a, line: (
            _board(a, "resume_game", line).__setitem__("__paused", False)
            or True),
        "هل_لعبة_شغالة": lambda a, line: (
            not _board(a, "هل_لعبة_شغالة", line)["__paused"]
            and not _board(a, "هل_لعبة_شغالة", line)["__closed"]),
        "game_running": lambda a, line: (
            not _board(a, "game_running", line)["__paused"]
            and not _board(a, "game_running", line)["__closed"]),
        "هل_لعبة_موقوفة": lambda a, line: (
            _board(a, "هل_لعبة_موقوفة", line)["__paused"]
            or _board(a, "هل_لعبة_موقوفة", line)["__closed"]),
        "game_paused": lambda a, line: (
            _board(a, "game_paused", line)["__paused"]
            or _board(a, "game_paused", line)["__closed"]),
        "اقفل_لعبة": lambda a, line: (
            _board(a, "اقفل_لعبة", line).__setitem__("__closed", True)
            or True),
        "close_game": lambda a, line: (
            _board(a, "close_game", line).__setitem__("__closed", True)
            or True),
        "عرض_لوحة": lambda a, line: _board(a, "عرض_لوحة", line)["__width"],
        "board_width": lambda a, line: _board(
            a, "board_width", line)["__width"],
        "ارتفاع_لوحة": lambda a, line: _board(
            a, "ارتفاع_لوحة", line)["__height"],
        "board_height": lambda a, line: _board(
            a, "board_height", line)["__height"],
        "معدل_اطارات": lambda a, line: (
            _board(a, "معدل_اطارات", line), 60)[-1],
        "معدل_إطارات": lambda a, line: (
            _board(a, "معدل_إطارات", line), 60)[-1],
        "game_fps": lambda a, line: (_board(a, "game_fps", line), 60)[-1],
        "خطوة_لعبة": b_game_step, "game_step": b_game_step,
        "محاكاة_لمس": b_sim_touch, "simulate_touch": b_sim_touch,
        "صوت_لعبة": b_beep, "صفارة_لعبة": b_beep, "game_beep": b_beep,
        "تصادم_دائرتين": b_circles, "circles_collide": b_circles,
        "تصادم_مستطيلين": b_rects, "rects_collide": b_rects,
        "نقطة_داخل_مستطيل": b_point_rect, "point_in_rect": b_point_rect,
        "نقطة_داخل_دائرة": b_point_circle,
        "point_in_circle": b_point_circle,
        "مسافة_بين": b_distance, "distance_between": b_distance,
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
    # ---- موقع GPS + ترجمة (موجة 6) — المفسر بصراحة ----
    # المفسر مفيهوش GPS: موقعي بينادي دالة الرد بقاموس فشل صريح
    # (نفس شكل فشل الـAPK) بدل إحداثيات مخترعة. الترجمة بتشتغل
    # فعلاً من locales في sahl.json (المفسر بيملأ i18n_state من
    # إعدادات المشروع) بنفس سلسلة الاحتياط بتاعة الـAPK.
    _i18n = i18n_state if i18n_state is not None else {
        "config": None, "current": None}

    def _is_fn(v):
        return type(v).__name__ == "SahlFunction" or (
            isinstance(v, tuple) and bool(v) and v[0] == "builtin")

    def b_my_location(a, line):
        if not 1 <= len(a) <= 2 or not _is_fn(a[0]):
            raise SahlError(
                "«موقعي» بتاخد دالة رد: موقعي(دالة(موقع) { ... })", line)
        result = {"ناجح": False, "ok": False, "سبب": "مفسر",
                  "reason": "interpreter",
                  "خطأ": "المفسر مفيهوش GPS — موقعي الحقيقي بيشتغل "
                         "في الـAPK على الهاتف بإذن الموقع",
                  "error": "no GPS in the interpreter"}
        return ("__sahl_call__", a[0], [result], line)

    def b_recenter(a, line):
        if not 3 <= len(a) <= 4:
            raise SahlError(
                "«مركز_خريطة» بتاخد خريطة وخط عرض وخط طول وتكبير اختياري",
                line)
        if isinstance(a[0], dict) and "__map" in a[0]:
            a[0]["__map"] = [a[1], a[2], a[3] if len(a) > 3 else 15]
            return True
        return False

    def b_tr(a, line):
        if not 1 <= len(a) <= 2:
            raise SahlError(
                "«ترجمة» بتاخد مفتاح وقيم اختيارية: ترجمة(\"عنوان\")", line)
        from .i18n import translate
        cfg = _i18n.get("config")
        current = _i18n.get("current") or (
            cfg["default"] if cfg else "ar")
        args = a[1] if len(a) > 1 else None
        if isinstance(args, list):
            args = {str(i): v for i, v in enumerate(args)}
        return translate(cfg, current, to_text(a[0]), args)

    def b_set_locale(a, line):
        if len(a) != 1:
            raise SahlError("«بدل_اللغة» بتاخد كود لغة واحد: بدل_اللغة(\"en\")",
                            line)
        code = to_text(a[0]).strip()
        cfg = _i18n.get("config")
        if cfg and code not in cfg["locales"] and \
                code.split("-")[0] not in cfg["locales"]:
            return False
        _i18n["current"] = code
        return code

    def b_locale(a, line):
        cfg = _i18n.get("config")
        return _i18n.get("current") or (cfg["default"] if cfg else "ar")

    builtins.update({
        "موقعي": b_my_location, "my_location": b_my_location,
        "تابع_موقعي": b_my_location, "watch_location": b_my_location,
        "اوقف_الموقع": lambda a, line: True,
        "stop_location": lambda a, line: True,
        "اذن_الموقع": lambda a, line: "لا",
        "location_permission": lambda a, line: "لا",
        "مركز_خريطة": b_recenter, "recenter_map": b_recenter,
        "ترجمة": b_tr, "translate": b_tr,
        "بدل_اللغة": b_set_locale, "set_locale": b_set_locale,
        "اللغة_الحالية": b_locale, "current_locale": b_locale,
    })
    # ---- موجة 1.1: جمع/ثلاثي/فيزياء/توكنات (wave11_lang) ----
    from .wave11_lang import make_wave11_builtins
    builtins.update(make_wave11_builtins(_i18n))
    # ---- موجة 1.1 أندرويد متقدم: VPN/عمل محفوظ/فوترة/نداء ثنائي ----
    from .wave11_android import make_wave11_android_builtins
    builtins.update(make_wave11_android_builtins(out))
    # ---- موجة 1.2: لغة/مكتبة قياسية + أندرويد متقدم ----
    from .wave12_lang import make_wave12_builtins
    builtins.update(make_wave12_builtins())
    from .wave12_android import make_wave12_android_builtins
    builtins.update(make_wave12_android_builtins(out))
    # ---- موجة 13 تصميم: زجاج سائل/تدرجات/حزم خطوط ----
    from .wave13_design import make_wave13_builtins
    builtins.update(make_wave13_builtins(out))
    # ---- موجة 15 واجهة غنية: نماذج/مكونات/حالات/قوائم/حركة ----
    from .wave15_ui import make_wave15_builtins
    builtins.update(make_wave15_builtins(out, call_value))
    # ---- موجة 16 بيانات وشبكة: ملفات/JSON/HTTP/تواريخ/تعبيرات/
    # تشفير/قاعدة جداول/سجل/اختبار ----
    from .wave16_data import make_wave16_builtins
    builtins.update(make_wave16_builtins())
    # ---- موجة 18 أندرويد متقدم: وسائط/خرائط/إشعارات/خلفية/أمان ----
    from .wave18_android import make_wave18_builtins
    builtins.update(make_wave18_builtins(out))
    # ---- موجة 20 مكتبات: تداخل جافا مكتوب النوع ----
    from .wave20_libs import make_wave20_builtins
    builtins.update(make_wave20_builtins())
    # ---- موجة 21 ألعاب/وسائط/ثلاثي: مشهد/جسيمات/كاميرا/بلاطات/
    # فيزياء أعمق/موجات صوت/مرشحات صورة/فيديو/OpenGL ----
    from .wave21_media import make_wave21_builtins
    builtins.update(make_wave21_builtins(out, _game_current,
                                         call_value))
    # ---- موجة 22 أمان: تشفير نص/JWT/كلمات سر/تخزين مؤقت وتدوير ----
    from .wave22_security import make_wave22_builtins
    builtins.update(make_wave22_builtins(SECURE_STORE))
    # ---- موجة 23 ذكاء/ويب: أدوات ذكاء وتضمين ونماذج + ويب أعمق ----
    from .wave23_ai_web import make_wave23_builtins
    builtins.update(make_wave23_builtins(call_value))
    # ---- موجة 26 وصول/تدويل/متكيف: تباين/قارئ شاشة/تنسيق محلي/
    # فئات حجم شاشة/تابلت/تلفاز/اتجاه منطقي ----
    from .wave26_adaptive import make_wave26_builtins
    builtins.update(make_wave26_builtins(out, _i18n))
    # ---- موجة 37 أندرويد وتصميم: منتقيات ومكونات هادية ونوافذ ----
    from .wave37_design import make_wave37_builtins
    builtins.update(make_wave37_builtins(out, call_value))
    # ---- موجة 38 أندرويد وتصميم: منتقيات متعددة ومكونات تفاعلية ----
    from .wave38_android import make_wave38_builtins
    builtins.update(make_wave38_builtins(out, call_value))
    # ---- موجة 39 أندرويد وتصميم: زجاج تفاعلي ومكونات حية ----
    from .wave39_android import make_wave39_builtins
    builtins.update(make_wave39_builtins(out, call_value))
    # ---- موجة 40 أندرويد وتصميم: رسوم متقدمة وتقويم وكانبان ----
    from .wave40_android import make_wave40_builtins
    builtins.update(make_wave40_builtins(out, call_value))
    # ---- موجة 41 أندرويد وتصميم: رسوم ومنتقيات وزجاج ووسائط ----
    from .wave41_android import make_wave41_builtins
    builtins.update(make_wave41_builtins(out, call_value))
    # ---- موجة 42 أندرويد وتصميم: رسوم وحقول وزجاج وويب ----
    from .wave42_android import make_wave42_builtins
    builtins.update(make_wave42_builtins(out, call_value))
    from .wave43_android import make_wave43_builtins
    builtins.update(make_wave43_builtins(out, call_value))
    from .wave_s import make_wave_s_builtins
    builtins.update(make_wave_s_builtins(out, call_value))
    # ---- موجة E ألعاب/وسائط/ذكاء/ويب: 16 مكوناً جديداً ----
    from .wave_e import make_wave_e_builtins
    builtins.update(make_wave_e_builtins(out, call_value))
    # ---- موجة G صحة/مال/دراسة/سفر: 16 مكوناً جديداً ----
    from .wave_g import make_wave_g_builtins
    builtins.update(make_wave_g_builtins(out, call_value))
    # ---- موجة J بيت/تسوق/مجتمع/عمل: 16 مكوناً جديداً ----
    from .wave_j import make_wave_j_builtins
    builtins.update(make_wave_j_builtins(out, call_value))
    # ---- موجة P تدفق/قراءة/تنظيم: 20 مكوناً جديداً ----
    from .wave_p import make_wave_p_builtins
    builtins.update(make_wave_p_builtins(out, call_value))
    # ---- موجة V أندرويد وتصميم: 16 مكوناً جديداً ----
    from .wave_v import make_wave_v_builtins
    builtins.update(make_wave_v_builtins(out, call_value))
    # ---- موجة Y أندرويد وتصميم: 20 مكوناً جديداً ----
    from .wave_y import make_wave_y_builtins
    builtins.update(make_wave_y_builtins(out, call_value))
    # ---- موجة AB أندرويد وتصميم: 20 مكوناً جديداً ----
    from .wave_ab_android import make_wave_ab_builtins
    builtins.update(make_wave_ab_builtins(out, call_value))
    # ---- موجة AE أندرويد وتصميم: 20 مكوناً جديداً ----
    from .wave_ae_android import make_wave_ae_builtins
    builtins.update(make_wave_ae_builtins(out, call_value))
    # ---- موجة AH أندرويد وتصميم: 20 مكوناً جديداً ----
    from .wave_ah_android import make_wave_ah_builtins
    builtins.update(make_wave_ah_builtins(out, call_value))
    # ---- موجة AK أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_ak_android import make_wave_ak_builtins
    builtins.update(make_wave_ak_builtins(out, call_value))
    # ---- موجة AN أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_an_android import make_wave_an_builtins
    builtins.update(make_wave_an_builtins(out, call_value))
    # ---- موجة AQ أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_aq_android import make_wave_aq_builtins
    builtins.update(make_wave_aq_builtins(out, call_value))
    # ---- موجة AT أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_at_android import make_wave_at_builtins
    builtins.update(make_wave_at_builtins(out, call_value))
    # ---- موجة AW أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_aw_android import make_wave_aw_builtins
    builtins.update(make_wave_aw_builtins(out, call_value))
    # ---- موجة AZ أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_az_android import make_wave_az_builtins
    builtins.update(make_wave_az_builtins(out, call_value))
    # ---- موجة BC أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_bc_android import make_wave_bc_builtins
    builtins.update(make_wave_bc_builtins(out, call_value))
    # ---- موجة BF أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_bf_android import make_wave_bf_builtins
    builtins.update(make_wave_bf_builtins(out, call_value))
    # ---- موجة BK أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_bk_android import make_wave_bk_builtins
    builtins.update(make_wave_bk_builtins(out, call_value))
    # ---- موجة BN أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_bn_android import make_wave_bn_builtins
    builtins.update(make_wave_bn_builtins(out, call_value))
    # ---- موجة BS أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_bs_android import make_wave_bs_builtins
    builtins.update(make_wave_bs_builtins(out, call_value))
    # ---- موجة BX أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_bx_android import make_wave_bx_builtins
    builtins.update(make_wave_bx_builtins(out, call_value))
    # ---- موجة CF أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_cf_android import make_wave_cf_builtins
    builtins.update(make_wave_cf_builtins(out, call_value))
    # ---- موجة CP أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_cp_android import make_wave_cp_builtins
    builtins.update(make_wave_cp_builtins(out, call_value))
    # ---- موجة CT أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_ct_android import make_wave_ct_builtins
    builtins.update(make_wave_ct_builtins(out, call_value))
    # ---- موجة CZ أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_cz_android import make_wave_cz_builtins
    builtins.update(make_wave_cz_builtins(out, call_value))
    # ---- موجة DF أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_df_android import make_wave_df_builtins
    builtins.update(make_wave_df_builtins(out, call_value))
    # ---- موجة DJ أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_dj_android import make_wave_dj_builtins
    builtins.update(make_wave_dj_builtins(out, call_value))
    # ---- موجة DO أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_do_android import make_wave_do_builtins
    builtins.update(make_wave_do_builtins(out, call_value))
    # ---- موجة DT أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_dt_android import make_wave_dt_builtins
    builtins.update(make_wave_dt_builtins(out, call_value))
    # ---- موجة DY أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_dy_android import make_wave_dy_builtins
    builtins.update(make_wave_dy_builtins(out, call_value))
    # ---- موجة ED أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_ed_android import make_wave_ed_builtins
    builtins.update(make_wave_ed_builtins(out, call_value))
    # ---- موجة EJ أندرويد وتصميم: 24 مكوناً جديداً ----
    from .wave_ej_android import make_wave_ej_builtins
    builtins.update(make_wave_ej_builtins(out, call_value))
    return builtins
