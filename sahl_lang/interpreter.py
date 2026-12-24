"""مفسر سهل: ينفذ AST مباشرة (مع استيراد ملفات متعددة)."""
import json as _json
import math
import os
import sys
import threading
import time
from concurrent.futures import Future

from .ast_utils import (COLLECTION_BUILTINS, COLLECTION_METHODS,
                        body_is_generator, is_const_decl, split_type,
                        stmt_extras, stmt_line, union_parts)
from .builtins import (SahlCancelled, SahlChannel, SahlEmitter, SahlFlow,
                       SahlSet,
                       check_arity, make_builtins, to_text, truthy)
from .errors import SahlError, did_you_mean
from .lexer import tokenize
from .parser import Parser
from .stdlib_registry import (PRELUDE_MODULES, STDLIB_MODULES,
                              canonical_module, make_modules)
from .stdlib_wave8 import (is_result, make_result, validate_value,
                           validation_errors, validation_rules)

SUPER_NAMES = ("الأب", "فوق", "super")
INIT_NAMES = ("انشئ", "بناء")
_MISSING = object()  # علامة «مش موجود» لبحث القاموس من غير استثناء
# أنواع عقد تمنع إعادة استخدام نطاق الحلقة بين اللفات: تعريف جديد في
# النطاق (let) أو التقاط النطاق في إغلاق/مهمة (lambda/fun/class/launch)
_MAX_SEQUENCE = 10_000_000  # سقف طول نص/قائمة من تجميع/تكرار (حماية ذاكرة)
_MAX_INT_BITS = 8192  # سقف العدد الصحيح الدقيق (موجة CW): التربيع المتكرر كان بينمو بلا حد
_NO_REUSE_KINDS = frozenset(
    ("let", "let_multi", "fun", "class", "lambda", "scope",
     "scope_expr", "launch", "await"))


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Env:
    """نطاق متغيرات. types/annots/consts كسولة (None لحد ما تحتاجها)
    عشان إنشاء نطاق لكل نداء/لفة حلقة يبقى رخيص — أغلب النطاقات
    مفيهاش أنواع ولا ثوابت ولا تعليقات أصلاً."""

    __slots__ = ("vars", "parent", "types", "annots", "consts",
                 "shadowable")

    def __init__(self, parent=None):
        self.vars, self.parent = {}, parent
        self.types = None   # اسم -> تلميح نوع معلن (لفحص التعيين بعدين)
        self.annots = None  # اسم -> تعليقات @ المعلنة عليه
        self.consts = None  # أسماء ثابت في النطاق ده (ممنوع إعادة تعيينها)
        # أسماء مقدمة المكتبة (BP) في النطاق العام بس: تعريف
        # المستخدم الأول (متغير/ثابت) بيظللها، وبعدها بتبقى
        # اسم مستخدم عادي محمي من إعادة تعريف ثابت.
        self.shadowable = None

    def set_type(self, name, hint):
        if hint:
            if self.types is None:
                self.types = {}
            self.types[name] = hint

    def lookup_type(self, name):
        env = self
        while env is not None:
            types = env.types
            if types is not None and name in types:
                return types[name]
            env = env.parent
        return None

    def names(self):
        out, seen, env = [], set(), self
        while env is not None:
            for name in env.vars:
                if name not in seen:
                    seen.add(name)
                    out.append(name)
            env = env.parent
        return out

    def get(self, name, line):
        env = self
        while env is not None:
            value = env.vars.get(name, _MISSING)
            if value is not _MISSING:
                return value
            env = env.parent
        raise SahlError(
            f"المتغير «{name}» مش معرف{did_you_mean(name, self.names())}",
            line)

    def set(self, name, value):
        # ربط داخلي (معامل/حلقة/مدمجة): بيكتب في النطاق الحالي ويلغي ثباته
        self.vars[name] = value
        if self.consts is not None:
            self.consts.discard(name)

    def is_const(self, name):
        env = self
        while env is not None:
            if name in env.vars:
                return env.consts is not None and name in env.consts
            env = env.parent
        return False

    def declare(self, name, value, is_const, line):
        """تعريف متغير/ثابت من كود المستخدم في النطاق الحالي."""
        consts = self.consts
        if self.shadowable is not None and name in self.shadowable \
                and not (consts is not None and name in consts):
            # أول تعريف مستخدم بيظلل اسم مقدمة المكتبة (BP) —
            # ثابت جذر/باي كان شغال قبل المقدمة والمترجم بيقبله
            self.shadowable.discard(name)
        elif name in self.vars and \
                ((consts is not None and name in consts) or is_const):
            raise SahlError(
                f"«{name}» معرف قبل كده في نفس النطاق"
                + (" وهو ثابت ماينفعش يتعاد تعريفه"
                   if consts is not None and name in consts
                   else " — الثابت ماينفعش يعيد تعريف اسم موجود"),
                line)
        self.vars[name] = value
        if is_const:
            if consts is None:
                consts = self.consts = set()
            consts.add(name)
        elif consts is not None:
            consts.discard(name)

    def check_not_const(self, name, line):
        if self.is_const(name):
            raise SahlError(
                f"«{name}» ثابت ماينفعش يتغير — عرفه بـ «متغير» "
                f"لو عايز تغير قيمته", line)

    def lookup_annots(self, name):
        env = self
        while env is not None:
            annots = env.annots
            if annots is not None and name in annots:
                return annots[name]
            env = env.parent
        return None

    def assign(self, name, value, line):
        env = self
        while env is not None:
            if name in env.vars:
                if env.consts is not None and name in env.consts:
                    raise SahlError(
                        f"«{name}» ثابت ماينفعش يتغير — عرفه بـ «متغير» "
                        f"لو عايز تغير قيمته", line)
                env.vars[name] = value
                return
            env = env.parent
        raise SahlError(
            f"المتغير «{name}» مش معرف{did_you_mean(name, self.names())}، "
            f"عرفه بـ «متغير {name} = ...» الأول", line)


class SahlFunction:
    __slots__ = ("name", "params", "body", "closure", "type_params",
                 "param_types", "return_type", "is_async", "is_abstract",
                 "owner", "param_defaults", "type_bounds", "type_variance",
                 "annotations", "receiver_type", "extension_property",
                 "variadic", "kwargs_param", "keyword_only", "is_static",
                 "simple", "is_generator")

    def __init__(self, name, params, body, closure, extras=None, owner=None):
        self.name, self.params, self.body, self.closure = name, params, body, closure
        extras = extras or {}
        self.type_params = extras.get("type_params", [])
        self.param_types = extras.get("param_types", {})
        self.return_type = extras.get("return_type")
        self.is_async = bool(extras.get("is_async"))
        self.is_abstract = bool(extras.get("is_abstract")) or body is None
        self.owner = owner  # SahlClass لو دي دالة عضو
        self.param_defaults = extras.get("param_defaults", {})
        self.type_bounds = extras.get("type_bounds", {})
        self.type_variance = extras.get("type_variance", {})
        self.annotations = extras.get("annotations", [])  # [(اسم، [قيم]، {مسماة})]
        self.receiver_type = extras.get("receiver_type")
        self.extension_property = bool(extras.get("extension_property"))
        self.variadic = extras.get("variadic")  # اسم معامل ...باقي أو None
        self.kwargs_param = extras.get("kwargs_param")  # **خيارات أو None
        self.keyword_only = list(extras.get("keyword_only", []))
        self.is_static = bool(extras.get("is_static"))
        # مولد كسول (موجة 31): جسمه فيه ولد بتاعه هو
        self.is_generator = bool(body) and body_is_generator(body)
        # دالة «بسيطة»: مفيش أنواع/حدود/رجوع/غير متزامن — نداؤها الكامل
        # الموضعي بيتنفذ على المسار السريع من غير ربط وفحص أنواع.
        # (الافتراضيات مسموحة: المسار السريع بيشترط كل المعاملات موجودة)
        self.simple = (body is not None and not self.is_async
                       and not self.is_generator
                       and not self.is_abstract and not self.type_params
                       and not self.param_types and not self.return_type
                       and not self.type_bounds and not self.variadic
                       and not self.kwargs_param and not self.keyword_only)


class SahlThrow(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__(to_text(value))


class SahlClass:
    """صنف/واجهة/تعداد/صنف بيانات. fields: [(اسم، تعبير_افتراضي، نوع)]"""

    def __init__(self, name, fields, methods, closure, extras=None,
                 parent=None, interfaces=None):
        extras = extras or {}
        self.name, self.fields, self.methods, self.closure = \
            name, fields, methods, closure
        self.kind = extras.get("kind", "class")  # class|interface|enum|data
        self.parent = parent
        self.parent_type_args = extras.get("parent_type_args", [])
        self.interfaces = interfaces or []
        self.type_params = extras.get("type_params", [])
        self.is_abstract = bool(extras.get("is_abstract")) or self.kind == "interface"
        self.data_fields = extras.get("data_fields", [])
        self.type_bounds = extras.get("type_bounds", {})
        self.type_variance = extras.get("type_variance", {})
        self.is_sealed = bool(extras.get("is_sealed"))
        self.permitted = list(extras.get("permitted", []))
        self.annotations = extras.get("annotations", [])
        self.field_annotations = {}  # اسم حقل -> تعليقات @ مقيّمة (wave8)
        self.nested = {}         # اسم -> SahlClass متداخل
        self.enum_members = {}   # اسم -> SahlEnumValue
        self.constants = {}      # ثوابت واجهة
        self.const_fields = set()  # حقول ثابت المعلنة في الصنف ده نفسه
        self.static_fields = {}    # اسم -> قيمة مشتركة (موجة 30)
        self.static_consts = set()  # أسماء مشترك ثابت
        self.static_types = {}     # اسم -> نوع معلن لحقل مشترك
        for fn in self.methods.values():
            fn.owner = self

    def ancestors(self):
        out, cls = [], self.parent
        while cls is not None:
            out.append(cls)
            cls = cls.parent
        return out

    def all_interfaces(self):
        out, seen = [], set()

        def visit(iface):
            if id(iface) in seen:
                return
            seen.add(id(iface))
            out.append(iface)
            for parent_iface in iface.interfaces:
                visit(parent_iface)

        for cls in [self] + self.ancestors():
            for iface in cls.interfaces:
                visit(iface)
        return out

    def lookup_method(self, name):
        for cls in [self] + self.ancestors():
            if name in cls.methods:
                return cls.methods[name]
        for iface in self.all_interfaces():
            fn = iface.methods.get(name)
            if fn is not None and not fn.is_abstract and not fn.is_static:
                return fn  # دالة افتراضية في واجهة (المشتركة مش بتتورث)
        return None

    def lookup_static_method(self, name):
        """دالة مشتركة: الصنف وأسلافه، أو الواجهة نفسها بس."""
        for cls in [self] + self.ancestors():
            fn = cls.methods.get(name)
            if fn is not None and fn.is_static:
                return fn
        return None

    def lookup_static_field(self, name):
        """(المالك، القيمة) لحقل مشترك أو None — الابن يحجب الأب."""
        for cls in [self] + self.ancestors():
            if name in cls.static_fields:
                return cls, cls.static_fields[name]
        return None

    def static_member_names(self):
        names = []
        for cls in [self] + self.ancestors():
            for name in list(cls.static_fields) + [
                    m for m, fn in cls.methods.items() if fn.is_static]:
                if name not in names:
                    names.append(name)
        return names

    def all_fields(self):
        """حقول الأب الأول، والابن يغلب عند تكرار الاسم. [(اسم، افتراضي، نوع، مالك)]"""
        merged, order = {}, []
        for cls in reversed([self] + self.ancestors()):
            for fname, fdefault, ftype in cls.fields:
                if fname not in merged:
                    order.append(fname)
                merged[fname] = (fname, fdefault, ftype, cls)
        return [merged[n] for n in order]

    def is_const_field(self, name):
        """حقل ثابت في الصنف أو أسلافه، أو ثابت واجهة منفذة."""
        if any(name in cls.const_fields
               for cls in [self] + self.ancestors()):
            return True
        return any(name in iface.constants
                   for iface in self.all_interfaces())

    def is_subtype_of(self, other):
        if self is other:
            return True
        if other in self.ancestors():
            return True
        return other in self.all_interfaces()

    def required_methods(self):
        """دوال مجردة/واجهة لازم الصنف الخرساني ينفذها."""
        required = {}
        for cls in [self] + self.ancestors():
            for mname, fn in cls.methods.items():
                if fn.is_abstract and mname not in required:
                    required[mname] = fn
        for iface in self.all_interfaces():
            for mname, fn in iface.methods.items():
                if fn.is_abstract and mname not in required:
                    required[mname] = fn
        def satisfied(n):
            fn = self.lookup_method(n)
            return fn is not None and not fn.is_abstract \
                and not fn.is_static
        return {n: f for n, f in required.items() if not satisfied(n)}


class SahlInstance:
    def __init__(self, cls, type_args=None):
        self.cls = cls
        self.fields = {}
        self.type_args = list(type_args or [])
        self.super_inits_called = set()  # id أصناف الأب اللي انشئها اتنادى


class SahlEnumValue(SahlInstance):
    def __init__(self, cls, member, value, ordinal):
        super().__init__(cls)
        self.member, self.value, self.ordinal = member, value, ordinal
        self.fields = {"الاسم": member, "القيمة": value, "الترتيب": ordinal,
                       "name": member, "value": value, "ordinal": ordinal}


class BoundMethod:
    __slots__ = ("instance", "fn")

    def __init__(self, instance, fn):
        self.instance, self.fn = instance, fn


class SuperProxy:
    """الأب/فوق/super جوه دالة عضو: دوال وحقول الأب (أو افتراضيات الواجهة)."""

    __slots__ = ("instance", "start_class", "interfaces")

    def __init__(self, instance, start_class, interfaces=None):
        self.instance = instance
        self.start_class = start_class
        self.interfaces = interfaces or []


class SahlFuture:
    """نتيجة دالة غير_متزامن — انتظر بيستناها، والغ بيلغيها."""

    def __init__(self, future, task=None):
        self.future = future
        self.task = task


class SahlScope:
    """نطاق_متزامن: بيجمع المهام اللي اتطلقت جواه ويستناها كلها."""

    def __init__(self, parent_task=None):
        self.tasks = []
        self.lock = threading.Lock()
        self.cancelled = threading.Event()
        self.parent_task = parent_task

    def register(self, task):
        with self.lock:
            self.tasks.append(task)
        if self.cancelled.is_set():
            task.cancel()

    def cancel_children(self):
        self.cancelled.set()
        with self.lock:
            tasks = list(self.tasks)
        for task in tasks:
            task.cancel()


class SahlTask:
    """مهمة: مقبض لشغل شغال في خيط — انتظر/الغ/منتهية/ملغاة."""

    def __init__(self, interp, thunk, name="مهمة", scope=None,
                 parent_scopes=()):
        self.interp = interp
        self.thunk = thunk
        self.name = name
        self.scope = scope
        # موجة EG: النطاقات المحيطة بمكان الإطلاق بتتنقل لخيط
        # المهمة، فـ اطلق/مهمة جوه ولد بيتسجلوا في نفس النطاق
        # (حفيد) والنطاق يستناهم بدل ما يهربوا منه بصمت
        self.parent_scopes = list(parent_scopes)
        self.children = set()  # مهام اتطلقت من جوه المهمة دي
        self.future = Future()
        self.cancel_event = threading.Event()
        self.thread = None
        self.active_scopes = set()
        self._lock = threading.Lock()

    @property
    def done(self):
        return self.future.done()

    @property
    def cancelled(self):
        return self.cancel_event.is_set()

    def cancel(self):
        self.cancel_event.set()
        with self._lock:
            scopes = list(self.active_scopes)
            children = list(self.children)
        for scope in scopes:
            scope.cancel_children()
        # موجة EG: إلغاء الأب يوصل لأولاده المباشرين (مهمة/اطلق
        # من جواه) بدل ما يكملوا بعد ما الأب اتلغى
        for child in children:
            child.cancel()
        return True

    def start(self):
        def run_task():
            local = self.interp._local
            local.current_task = self
            local.scope_stack = list(self.parent_scopes)
            local.call_stack = []
            local.emitter_stack = []
            local.finally_depth = 0
            try:
                if self.cancel_event.is_set():
                    raise SahlCancelled()
                result = self.thunk()
                result = self.interp._await_value(result, None)
                if self.cancel_event.is_set():
                    raise SahlCancelled()
                self.future.set_result(result)
            except BaseException as exc:  # noqa: BLE001 — بتتسلم لـ انتظر
                if not self.future.done():
                    self.future.set_exception(exc)
            finally:
                local.current_task = None
                # المهمة المنتهية ماتحتفظش بإغلاقها (بيئته ومتغيراته):
                # ألف مهمة منتهية محفوظة في قائمة مايسربوش ذاكرة
                self.thunk = None
        self.thread = threading.Thread(
            target=run_task, daemon=True, name=f"sahl-task-{self.name}")
        self.thread.start()
        return self


class SahlRange:
    """مدى أرقام: 1..3 شامل، 1..<3 من غير الأخير، خطوة اختيارية."""

    def __init__(self, start, end, inclusive=True, step=None, line=None):
        for value in (start, end, step):
            if value is not None and (not isinstance(value, (int, float))
                                      or isinstance(value, bool)):
                raise SahlError("المدى بيشتغل على أرقام بس", line)
        self.start, self.end, self.inclusive = start, end, inclusive
        if step is None:
            step = 1 if end >= start else -1
        if step == 0:
            raise SahlError("خطوة المدى ماينفعش تكون صفر", line)
        if (end > start and step < 0) or (end < start and step > 0):
            raise SahlError("خطوة المدى لازم تمشي في اتجاه النهاية", line)
        self.step = step

    def _inside(self, value):
        if self.step > 0:
            return value <= self.end if self.inclusive else value < self.end
        return value >= self.end if self.inclusive else value > self.end

    def to_list(self, line=None):
        out, value = [], self.start
        while self._inside(value):
            out.append(value)
            if len(out) > 1_000_000:
                raise SahlError("المدى كبير قوي (أكتر من مليون قيمة)", line)
            value = value + self.step
            if isinstance(value, float) and value.is_integer():
                value = int(value)
        return out

    def __iter__(self):
        return iter(self.to_list())

    def __len__(self):
        return len(self.to_list())

    def contains(self, value):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return False
        if not self._inside(value):
            return False
        if self.step > 0 and value < self.start:
            return False
        if self.step < 0 and value > self.start:
            return False
        offset = (value - self.start) / self.step
        return abs(offset - round(offset)) < 1e-9

    def __eq__(self, other):
        return (isinstance(other, SahlRange)
                and self.to_list() == other.to_list())

    def __hash__(self):
        return hash(tuple(self.to_list()))

    def __repr__(self):
        op = ".." if self.inclusive else "..<"
        step = f" خطوة {self.step}" if abs(self.step) != 1 else ""
        return f"{self.start}{op}{self.end}{step}"


class _GeneratorClose(Exception):
    """إغلاق مولد عند نقطة ولد: اخيرا بتشتغل، امسك مابتمسكوش."""


class _GeneratorThrow(Exception):
    """خطأ محقون بـ ارمي_في عند نقطة ولد (للتفويض يميزه)."""

    def __init__(self, value):
        self.value = value
        super().__init__(to_text(value))


class _GeneratorAbort(Exception):
    """إنهاء قسري: المولد ولد أثناء الإغلاق."""


class SahlGenerator:
    """مولد كسول (موجة 31): الجسم بيشتغل في خيطه الخاص بس لما
    المستهلك يسحب، وبيقف عند كل ولد لحد السحبة الجاية.

    النداء بيربط المعاملات والافتراضيات والأنواع بس، والجسم
    مايبدأش أصلاً (ولا خيطه) غير مع أول سحبة. مستهلك واحد في
    المرة: سحبة والمولد شغال (إعادة دخول) خطأ عربي.
    """

    def __init__(self, interp, name, thunk, yield_hint=None,
                 bindings=None, line=None, is_async=False):
        self.interp = interp
        self.name = name or "مجهولة"
        self.thunk = thunk
        self.yield_hint = yield_hint
        self.bindings = bindings or {}
        self.line = line
        # مولد غير متزامن (موجة 34): نفس نواة الخيط، بس المستهلك
        # بيوصله عبر SahlAsyncGenerator وخطواته مهام قابلة للانتظار
        self.is_async = bool(is_async)
        self.state = "new"  # new|suspended|running|finished
        self.return_value = None
        self._cond = threading.Condition()
        self._request = None   # (kind, payload) للمستهلك -> المولد
        self._outcome = None   # (kind, payload) المولد -> المستهلك
        self._closing = False
        # طلب إغلاق وهو شغال/منتظر (إلغاء خطوة): بيتحقن عند أول
        # نقطة انتظر/نام/ولد جاية فـ اخيرا تشتغل
        self.close_requested = threading.Event()
        self._thread = None
        # سياق المنشئ (مهمة/باث تدفق) بيتنقل لخيط الجسم
        local = interp._local
        self._creator_task = getattr(local, "current_task", None)
        self._creator_emitters = list(
            getattr(local, "emitter_stack", []) or [])
        self._creator_scopes = list(
            getattr(local, "scope_stack", []) or [])

    @property
    def finished(self):
        return self.state == "finished"

    @property
    def started(self):
        return self.state != "new"

    def __repr__(self):
        if self.is_async:
            return f"<مولد غير متزامن {self.name}>"
        return f"<مولد {self.name}>"

    def request_close(self):
        self.close_requested.set()

    # ----- جهة المولد (خيط الجسم) -----
    def _run(self):
        local = self.interp._local
        local.current_task = self._creator_task
        local.scope_stack = list(self._creator_scopes)
        local.call_stack = []
        local.emitter_stack = list(self._creator_emitters)
        local.finally_depth = 0
        local.generator = self
        try:
            result = self.thunk()
        except _GeneratorClose:
            self._finish(("done", None))
        except _GeneratorAbort:
            pass  # النتيجة اتنشرت خلاص في yield_value
        except BaseException as exc:  # noqa: BLE001 — بتتسلم للساحب
            self._finish(("error", exc))
        else:
            self._finish(("done", result))
        finally:
            local.generator = None
            local.current_task = None
            self.thunk = None

    def _finish(self, outcome):
        with self._cond:
            if self.state == "finished":
                return
            self.state = "finished"
            if outcome[0] == "done":
                self.return_value = outcome[1]
            self._outcome = outcome
            self._cond.notify_all()

    def yield_value(self, value, line=None):
        """من جوه الجسم: انشر قيمة واقف لحد ما المستهلك يبعت/يرمي/يقفل."""
        if self.yield_hint:
            self.interp.check_value_type(
                value, self.yield_hint, line,
                f"قيمة مولدة من «{self.name}»", self.bindings)
        with self._cond:
            if self.close_requested.is_set() and not self._closing:
                # إغلاق مطلوب وهو شغال (إلغاء خطوة): الولد ده
                # مايتنشرش، والإغلاق بيتحقن هنا فـ اخيرا تشتغل
                self._closing = True
                raise _GeneratorClose()
            if self._closing:
                # ولد جوه اخيرا أثناء الإغلاق: خطأ، والمولد بيخلص
                self.state = "finished"
                self._outcome = ("error", SahlError(
                    f"المولد «{self.name}» ولد قيمة أثناء الإغلاق — "
                    f"اخيرا وقت الإغلاق للتنضيف بس، مش لتوليد قيم",
                    line))
                self._cond.notify_all()
                raise _GeneratorAbort()
            self.state = "suspended"
            self._outcome = ("yield", value)
            self._request = None
            self._cond.notify_all()
            while self._request is None:
                self._cond.wait()
            kind, payload = self._request
            self._request = None
            self.state = "running"
        if kind == "close":
            with self._cond:
                self._closing = True
            raise _GeneratorClose()
        if kind == "throw":
            raise _GeneratorThrow(payload)
        return payload

    # ----- جهة المستهلك -----
    def _resume(self, kind, payload, line=None, cancel_event=None):
        """يرجع (خلص؟، قيمة) — القيمة مولدة أو قيمة الرجوع.
        cancel_event (إلغاء خطوة غير متزامنة): بيطلب إغلاق المولد
        وبيستنى اخيرا تخلص، وبعدين يرمي SahlCancelled."""
        with self._cond:
            if self.state == "finished":
                if kind == "close":
                    return True, self.return_value
                if kind == "throw":
                    raise SahlThrow(payload)
                return True, self.return_value
            if self.state == "running":
                raise SahlError(
                    f"المولد «{self.name}» شغال دلوقتي — ماينفعش "
                    f"تسحب منه وهو بيتنفذ (إعادة دخول)", line)
            if self.state == "new":
                if kind == "close":
                    self.state = "finished"
                    self.thunk = None
                    return True, None
                if kind == "throw":
                    self.state = "finished"
                    self.thunk = None
                    raise SahlThrow(payload)
                if kind == "send" and payload is not None:
                    raise SahlError(
                        f"المولد «{self.name}» لسه مابدأش — أول سحبة "
                        f"بـ التالي() أو ارسل(فاضي)، وبعدين ابعت قيم",
                        line)
                self.state = "running"
                self._outcome = None
                self._thread = threading.Thread(
                    target=self._run, daemon=True,
                    name=f"sahl-generator-{self.name}")
                self._thread.start()
            else:  # suspended
                self.state = "running"
                self._outcome = None
                self._request = (kind, payload)
                self._cond.notify_all()
            cancelled = False
            while self._outcome is None:
                if cancel_event is not None and \
                        cancel_event.is_set() and not cancelled:
                    cancelled = True
                    self.request_close()
                self._cond.wait(0.002 if cancel_event is not None
                                else None)
            outcome_kind, outcome_value = self._outcome
            self._outcome = None
        if cancelled:
            # خطأ حقيقي من اخيرا أثناء الإغلاق بيطلع زي ما هو،
            # غير كده الإلغاء هو النتيجة
            if outcome_kind == "error" and not isinstance(
                    outcome_value, (SahlCancelled, _GeneratorThrow)):
                raise outcome_value
            raise SahlCancelled()
        if outcome_kind == "yield":
            return False, outcome_value
        if outcome_kind == "done":
            if kind == "throw":
                # الجسم مسك الخطأ ورجع: ارمي_في بترميه للمستهلك
                raise SahlThrow(payload)
            return True, outcome_value
        # error
        exc = outcome_value
        if isinstance(exc, _GeneratorThrow):
            raise SahlThrow(exc.value)
        if isinstance(exc, SahlCancelled):
            raise SahlError("المولد اتلغى قبل ما يخلص", line)
        raise exc

    def next_value(self, line=None, default=_MISSING):
        done, value = self._resume("next", None, line)
        if done:
            if default is not _MISSING:
                return default
            raise SahlError(
                f"المولد «{self.name}» خلص ومفيهوش قيم تانية — "
                f"استخدم خطوة() أو التالي(بديل) أو كرر في", line)
        return value

    def send_value(self, payload, line=None, default=_MISSING):
        done, value = self._resume("send", payload, line)
        if done:
            if default is not _MISSING:
                return default
            raise SahlError(
                f"المولد «{self.name}» خلص ومفيهوش قيم تانية", line)
        return value

    def throw_value(self, payload, line=None):
        done, value = self._resume("throw", payload, line)
        # done هنا مستحيلة (بتترمي فوق) إلا لو الجسم رجع بعد مسك
        return value

    def close(self, line=None):
        _done, value = self._resume("close", None, line)
        return value

    def step(self, line=None):
        done, value = self._resume("next", None, line)
        return {"قيمة": value, "خلص": done, "منتهي": done,
                "value": value, "done": done}


class SahlAsyncGenerator:
    """مولد غير متزامن (موجة 34): غير_متزامن دالة فيها ولد.

    النداء كسول زي المولد العادي (الجسم وخيطه مايبدأوش غير مع
    أول خطوة)، وكل خطوة (التالي/خطوة/ارسل/ارمي_في/اقفل/
    الى_قائمة/اجمع) بترجع مستقبل يتنتظر بـ انتظر. الخطوات
    بتتسلسل FIFO: نداء التالي مرتين ورا بعض بيقفوا في الطابور
    مش بيتصادموا. إلغاء خطوة شغالة بيقفل المولد عند أول نقطة
    انتظر/نام/ولد فـ اخيرا تشتغل؛ إلغاء خطوة لسه في الطابور
    بيلغيها من غير ما يلمس المولد.
    """

    def __init__(self, interp, core):
        self.interp = interp
        self.core = core
        self._step_lock = threading.Lock()

    @property
    def name(self):
        return self.core.name

    @property
    def finished(self):
        return self.core.finished

    @property
    def started(self):
        return self.core.started

    @property
    def return_value(self):
        return self.core.return_value

    @property
    def state(self):
        return self.core.state

    def __repr__(self):
        return repr(self.core)

    def _acquire(self, cancel_event):
        while not self._step_lock.acquire(timeout=0.002):
            if cancel_event is not None and cancel_event.is_set():
                raise SahlCancelled()

    def resume_locked(self, kind, payload, line=None,
                      cancel_event=None):
        """خطوة متزامنة تحت قفل الخطوات (تفويض/مشتق/كرر في)."""
        self._acquire(cancel_event)
        try:
            return self.core._resume(kind, payload, line,
                                     cancel_event=cancel_event)
        finally:
            self._step_lock.release()

    def close_locked(self, line=None, cancel_event=None):
        _done, value = self.resume_locked(
            "close", None, line, cancel_event=cancel_event)
        return value

    def _submit(self, work, name, line):
        """يشغل work(cancel_event) كمهمة خطوة ويرجع مستقبلها."""
        def thunk():
            me = self.interp._current_task()
            cancel_event = me.cancel_event if me is not None else None
            self._acquire(cancel_event)
            try:
                if cancel_event is not None and cancel_event.is_set():
                    raise SahlCancelled()
                return work(cancel_event)
            finally:
                self._step_lock.release()
        # _acquire لو رمى إلغاء قبل القفل مفيش release — هو بره try
        task = self.interp._launch_callable(thunk, name, line)
        return SahlFuture(task.future, task)

    def next_async(self, line=None, default=_MISSING):
        def work(cancel_event):
            done, value = self.core._resume(
                "next", None, line, cancel_event=cancel_event)
            if done:
                if default is not _MISSING:
                    return default
                raise SahlError(
                    f"المولد غير المتزامن «{self.name}» خلص "
                    f"ومفيهوش قيم تانية — استخدم خطوة() أو "
                    f"التالي(بديل) أو كرر في", line)
            return value
        return self._submit(work, f"التالي({self.name})", line)

    def step_async(self, line=None):
        def work(cancel_event):
            done, value = self.core._resume(
                "next", None, line, cancel_event=cancel_event)
            return {"قيمة": value, "خلص": done, "منتهي": done,
                    "value": value, "done": done}
        return self._submit(work, f"خطوة({self.name})", line)

    def send_async(self, payload, line=None, default=_MISSING):
        def work(cancel_event):
            done, value = self.core._resume(
                "send", payload, line, cancel_event=cancel_event)
            if done:
                if default is not _MISSING:
                    return default
                raise SahlError(
                    f"المولد غير المتزامن «{self.name}» خلص "
                    f"ومفيهوش قيم تانية", line)
            return value
        return self._submit(work, f"ارسل({self.name})", line)

    def throw_async(self, payload, line=None):
        def work(cancel_event):
            _done, value = self.core._resume(
                "throw", payload, line, cancel_event=cancel_event)
            return value
        return self._submit(work, f"ارمي_في({self.name})", line)

    def close_async(self, line=None):
        def work(cancel_event):
            _done, value = self.core._resume(
                "close", None, line, cancel_event=cancel_event)
            return value
        return self._submit(work, f"اقفل({self.name})", line)

    def drain_async(self, line=None):
        def work(cancel_event):
            out = []
            while True:
                done, value = self.core._resume(
                    "next", None, line, cancel_event=cancel_event)
                if done:
                    return out
                out.append(value)
        return self._submit(work, f"الى_قائمة({self.name})", line)


class Interpreter:
    def __init__(self, out=None, trace=None):
        # trace: callable(event dict) اختياري للمصحح/المحلل/التغطية.
        # الأحداث: stmt قبل تنفيذ كل جملة، وcall/return حول جسم كل دالة
        # مستخدم. من غيره مفيش أي تكلفة تذكر (فحص None بس).
        self.trace = trace
        self.out = out if out is not None else sys.stdout
        self.globals = Env()
        self.theme = None
        self.current_page = None
        # واجهة تفاعلية (1.0): نفس دلالات SahlUI على أندرويد، بس بطباعة
        self._nav_pages = []      # صفحات مسجلة بترتيب تعريفها
        self._nav_stack = []      # مكدس الرجوع (أسماء صفحات)
        self._nav_args = {}       # معاملات الصفحة الحالية (تنقل_مع)
        self._nav_args_stack = []  # معاملات كل صفحة في المكدس (موازي)
        self._nav_routes = {}     # مسار -> {معامل: نوع} من عرف_مسار
        self._ui_regions = []     # مناطق تفاعلية حية
        self._ui_tracking = []    # مناطق بتتبني دلوقتي (اعتماديات)
        self._dark_mode = False
        self._i18n = {"config": None, "current": None}
        # معمارية (موجة 27): دفعة حالة/تأثيرات/حراس/روابط عميقة/
        # نماذج عرض/حقن/عناصر اختبار — نفس دلالات SahlWave27
        self._batch_depth = 0
        self._batch_pending = []
        self._effects = {}
        self._next_effect = 1
        self._guards_global = []
        self._guards_page = {}
        self._guard_deny_reason = ""
        self._last_nav = {}
        self._deep_routes = []
        self._view_models = {}
        self._di_global = {"__di": True, "اسم": "عام", "أب": None,
                           "خدمات": {}}
        self._di_resolving = []
        self._test_nodes = {}
        for name, fn in make_builtins(self.out, self._after, self._background,
                      call_value=self._call_value,
                      i18n_state=self._i18n).items():
            self.globals.set(name, ("builtin", fn))
        self.modules = make_modules(call_value=self._call_value)
        self.type_aliases = {}  # اسم_نوع -> نوع
        self.classes = {}       # اسم -> SahlClass (لفحص الأنواع)
        self.extensions = []    # دوال امتداد SahlFunction (receiver_type)
        self.builtin_params = {}  # اسم مدمجة -> أسماء معاملاتها (للمسماة)
        self._reuse_cache = {}  # id(body) -> (body, قابل لإعادة نطاق الحلقة)
        # بوابات مسار ساخن (موجة 19): بحث التعليقات @ ونقطة إلغاء
        # المهام كانوا بيتمشوا في كل تعيين/جملة حتى لو البرنامج
        # مافيهوش تعليقات ولا مهام أصلاً.
        self._annots_seen = False
        self._tasks_launched = False
        # حالة لكل خيط: مهمة حالية/نطاقات/مكدس نداء/باث تدفق
        self._local = threading.local()
        self._local.current_task = None
        self._local.scope_stack = []
        self._local.call_stack = []
        self._local.emitter_stack = []
        self._local.finally_depth = 0
        self._local.generator = None
        # نوع() يعرف الأصناف والتعداد والمستقبل، مش بس القيم الأساسية
        def b_type(args, line):
            check_arity(args, 1, "نوع", line)
            return self.value_type_name(args[0])
        self.globals.set("نوع", ("builtin", b_type))
        self.globals.set("type", ("builtin", b_type))

        def b_is_type(args, line):
            check_arity(args, 2, "من_نوع", line)
            hint = args[1].name if isinstance(args[1], SahlClass) \
                else to_text(args[1])
            try:
                self.check_value_type(args[0], hint, line)
                return True
            except SahlError:
                return False
        def b_text(args, line):
            check_arity(args, 1, "نص", line)
            return self.fmt(args[0])
        self.globals.set("نص", ("builtin", b_text))
        self.globals.set("str", ("builtin", b_text))
        def b_is_generator(args, line):
            check_arity(args, 1, "هل_مولد", line)
            return isinstance(args[0], SahlGenerator)
        self.globals.set("هل_مولد", ("builtin", b_is_generator))
        self.globals.set("is_generator", ("builtin", b_is_generator))
        self.builtin_params.update({"هل_مولد": ["قيمة"],
                                    "is_generator": ["value"]})

        def b_is_async_generator(args, line):
            check_arity(args, 1, "هل_مولد_غير_متزامن", line)
            return isinstance(args[0], SahlAsyncGenerator)
        self.globals.set("هل_مولد_غير_متزامن",
                         ("builtin", b_is_async_generator))
        self.globals.set("is_async_generator",
                         ("builtin", b_is_async_generator))
        self.builtin_params.update(
            {"هل_مولد_غير_متزامن": ["قيمة"],
             "is_async_generator": ["value"]})

        def b_generator(args, line):
            check_arity(args, 1, "مولد", line)
            value = args[0]
            if isinstance(value, SahlAsyncGenerator):
                raise SahlError(
                    "«مولد» مايحولش مولد غير متزامن لمولد عادي — "
                    "اسحب منه بـ انتظر م.التالي() أو كرر في", line)
            if isinstance(value, SahlGenerator):
                return value
            if isinstance(value, (list, str, dict, SahlSet,
                                  SahlRange, SahlChannel, SahlFlow)):
                def thunk(value=value, line=line):
                    gen = self._current_generator()
                    return self._yield_from(gen, value, line)
                return SahlGenerator(self, "مولد", thunk, line=line)
            raise SahlError(
                "«مولد» بيحول قائمة أو نص أو قاموس أو طقم أو مدى "
                "أو قناة أو تدفق لمولد كسول، مش «"
                + self.value_type_name(value) + "»", line)
        self.globals.set("مولد", ("builtin", b_generator))
        self.globals.set("generator", ("builtin", b_generator))
        self.builtin_params.update({"مولد": ["مجموعة"],
                                    "generator": ["items"]})

        def b_async_generator(args, line):
            check_arity(args, 1, "مولد_غير_متزامن", line)
            value = args[0]
            if isinstance(value, SahlAsyncGenerator):
                return value
            if isinstance(value, SahlGenerator) or isinstance(
                    value, (list, str, dict, SahlSet, SahlRange,
                            SahlChannel, SahlFlow)):
                def thunk(value=value, line=line):
                    gen = self._current_generator()
                    return self._yield_from(gen, value, line)
                core = SahlGenerator(self, "مولد_غير_متزامن", thunk,
                                     line=line, is_async=True)
                return SahlAsyncGenerator(self, core)
            raise SahlError(
                "«مولد_غير_متزامن» بيحول قائمة أو نص أو قاموس أو "
                "طقم أو مدى أو قناة أو تدفق أو مولد عادي لمولد "
                "غير متزامن كسول، مش «"
                + self.value_type_name(value) + "»", line)
        self.globals.set("مولد_غير_متزامن",
                         ("builtin", b_async_generator))
        self.globals.set("async_generator",
                         ("builtin", b_async_generator))
        self.builtin_params.update(
            {"مولد_غير_متزامن": ["مجموعة"],
             "async_generator": ["items"]})
        self.globals.set("من_نوع", ("builtin", b_is_type))
        self.globals.set("is_type", ("builtin", b_is_type))
        self.builtin_params.update({"من_نوع": ["قيمة", "نوع"],
                                    "is_type": ["value", "type"]})
        # ---- انعكاس التعليقات @ (1.0) ----
        def b_annotations(args, line):
            check_arity(args, 1, "تعليقات", line)
            return self.annotations_of(args[0], line)
        def b_has_annotation(args, line):
            check_arity(args, 2, "عنده_تعليق", line)
            return any(a["الاسم"] == to_text(args[1])
                       for a in self.annotations_of(args[0], line))
        for _name in ("تعليقات", "annotations"):
            self.globals.set(_name, ("builtin", b_annotations))
            self.builtin_params[_name] = ["هدف"]
        for _name in ("عنده_تعليق", "has_annotation"):
            self.globals.set(_name, ("builtin", b_has_annotation))
            self.builtin_params[_name] = ["هدف", "اسم"]
        # ---- عمليات مجموعات مدمجة (1.0): حول/صفي/اختزل/يوجد/الكل... ----
        for _name, _op in COLLECTION_BUILTINS.items():
            def _coll(args, line, op=_op, name=_name):
                if not args:
                    raise SahlError(
                        f"الدالة «{name}» بتاخد مجموعة أول قيمة", line)
                return self.collection_op(op, args[0], args[1:], line, name)
            self.globals.set(_name, ("builtin", _coll))
            self.builtin_params[_name] = (
                ["مجموعة", "دالة", "تنازلي"] if _op == "sorted"
                else ["مجموعة", "دالة", "ابتدائية"])
        # ---- تزامن منظم (1.0 wave2): مهمة/قناة/تدفق/ابث/نام ----
        def b_task(args, line):
            if not args:
                raise SahlError(
                    "«مهمة» بتاخد دالة تشغلها: مهمة(دالة() { ... })", line)
            fn, rest = args[0], list(args[1:])
            if isinstance(fn, (SahlTask, SahlFuture)):
                return fn
            if not self._is_callable(fn):
                raise SahlError(
                    "«مهمة» بتاخد دالة تشغلها: مهمة(دالة() { ... })، "
                    f"مش «{self.value_type_name(fn)}»", line)
            return self._launch_callable(
                lambda: self._call_value(fn, rest, line), "مهمة", line)
        def b_flow(args, line):
            if not args or args[0] is None:
                flow = SahlFlow(items=[])
            elif isinstance(args[0], list):
                flow = SahlFlow(items=args[0])
            elif self._is_callable(args[0]):
                flow = SahlFlow(producer=args[0])
            else:
                raise SahlError(
                    "«تدفق» بياخد دالة منتجة أو قائمة: "
                    "تدفق(دالة(باث) { باث.ابث(1) })", line)
            flow.call_value = self._call_value
            flow.wait_future = lambda result, ln: self._await_value(result, ln)
            return flow
        def b_flow_of(args, line):
            items = args[0] if len(args) == 1 and isinstance(args[0], list) \
                else list(args)
            flow = SahlFlow(items=items)
            flow.call_value = self._call_value
            flow.wait_future = lambda result, ln: self._await_value(result, ln)
            return flow
        def b_emit(args, line):
            check_arity(args, 1, "ابث", line)
            stack = getattr(self._local, "emitter_stack", [])
            if not stack:
                raise SahlError(
                    "«ابث» بتشتغل جوه منتج تدفق بس: "
                    "تدفق(دالة(باث) { ابث(1) }).اجمع(...)", line)
            return stack[-1].emit(args[0], line)
        def b_sleep(args, line):
            check_arity(args, 1, "نام", line)
            ms = args[0]
            if not isinstance(ms, (int, float)) or isinstance(ms, bool) \
                    or not math.isfinite(ms) or ms < 0 \
                    or ms > 86_400_000:
                # موجة EG: نام(1e999)=inf كان بيعلّق للأبد،
                # ونام(nan) كان بيرجع فوراً بصمت
                raise SahlError(
                    "«نام» بتاخد ملي ثانية (رقم صفر أو أكتر، "
                    "لحد يوم واحد 86400000)", line)
            deadline = time.monotonic() + ms / 1000.0
            while time.monotonic() < deadline:
                self._check_cancelled(line)
                time.sleep(min(0.005, max(0, deadline - time.monotonic())))
            self._check_cancelled(line)
            return None
        def b_checkpoint(args, line):
            self._check_cancelled(line)
            return True
        def b_cancel_task(args, line):
            check_arity(args, 1, "الغاء_مهمة", line)
            return self._cancel_value(args[0], line)
        def b_wait_task(args, line):
            check_arity(args, 1, "انتظر_مهمة", line)
            return self._await_value(args[0], line)
        def _task_list(args, name, line):
            items = args[0] if len(args) == 1 and \
                isinstance(args[0], list) else list(args)
            if not items:
                raise SahlError(
                    f"«{name}» محتاجة مهمة واحدة على الأقل: "
                    f"{name}([مهمة1، مهمة2])", line)
            return items
        def b_await_all(args, line):
            # انتظر_الكل([مهام]): النتائج بترتيب الإدخال؛ أول خطأ
            # بيلغي الباقي ويطلع (تزامن منظم). قيم عادية = جاهزة.
            items = _task_list(args, "انتظر_الكل", line)
            results = [None] * len(items)
            pending = list(enumerate(items))
            while pending:
                progressed = False
                for index, item in list(pending):
                    task = item.task if isinstance(item, SahlFuture) \
                        and item.task is not None else item
                    if isinstance(task, SahlTask) and not task.done:
                        continue
                    try:
                        results[index] = self._await_value(item, line)
                    except BaseException:
                        for _i, other in pending:
                            try:
                                self._cancel_value(other, line)
                            except Exception:
                                pass
                        raise
                    pending.remove((index, item))
                    progressed = True
                if pending and not progressed:
                    waiter = self._current_task()
                    if waiter is not None and waiter.cancelled and \
                            not getattr(self._local, "finally_depth", 0):
                        for _i, other in pending:
                            try:
                                self._cancel_value(other, line)
                            except Exception:
                                pass
                        raise SahlCancelled()
                    time.sleep(0.002)
            return results
        def b_race(args, line):
            # سباق_مهام([مهام]): أول نتيجة تخلص (نجاح أو خطأ) تكسب
            # والباقي يتلغي.
            items = _task_list(args, "سباق_مهام", line)
            while True:
                for item in items:
                    task = item.task if isinstance(item, SahlFuture) \
                        and item.task is not None else item
                    if isinstance(task, SahlTask) and not task.done:
                        continue
                    try:
                        return self._await_value(item, line)
                    finally:
                        for other in items:
                            if other is not item:
                                try:
                                    self._cancel_value(other, line)
                                except Exception:
                                    pass
                waiter = self._current_task()
                if waiter is not None and waiter.cancelled and \
                        not getattr(self._local, "finally_depth", 0):
                    for other in items:
                        try:
                            self._cancel_value(other, line)
                        except Exception:
                            pass
                    raise SahlCancelled()
                time.sleep(0.002)
        def b_is_cancelled(args, line):
            task = getattr(self._local, "current_task", None)
            return bool(task and task.cancelled)
        for _name, _fn in (("مهمة", b_task), ("task", b_task),
                           ("تدفق", b_flow), ("flow", b_flow),
                           ("تدفق_من", b_flow_of), ("flow_of", b_flow_of),
                           ("ابث", b_emit), ("emit", b_emit),
                           ("نام", b_sleep), ("sleep", b_sleep),
                           ("نقطة_الغاء", b_checkpoint),
                           ("checkpoint", b_checkpoint),
                           ("الغاء_مهمة", b_cancel_task),
                           ("انتظر_مهمة", b_wait_task),
                           ("انتظر_الكل", b_await_all),
                           ("await_all", b_await_all),
                           ("سباق_مهام", b_race),
                           ("race_tasks", b_race),
                           ("هل_ملغاة", b_is_cancelled)):
            self.globals.set(_name, ("builtin", _fn))
        self.builtin_params.update({
            "قناة": ["سعة"], "channel": ["capacity"],
            "تدفق": ["منتج"], "flow": ["producer"],
            "نام": ["ملي_ثانية"], "sleep": ["ms"],
            "ابث": ["قيمة"], "emit": ["value"],
            "انتظر_الكل": ["مهام"], "await_all": ["tasks"],
            "سباق_مهام": ["مهام"], "race_tasks": ["tasks"]})
        self._install_ui_builtins()
        self._install_wave27()
        self._install_wave8()
        self._install_stdlib_prelude()

    def _install_stdlib_prelude(self):
        """موجة BP: أسماء المكتبة القياسية متاحة من غير «استورد»
        زي المترجم بالضبط (codegen.BUILTINS بيربطها على طول،
        ومئات البرامج القائمة بتستخدمها كده فتشديد المترجم
        كاسر). قبل كده `جذر(9)`/`باي`/`رتب(...)` كانت بتشتغل
        في APK وتقع «مش معرف» في المفسر. تعبئة الناقص بس:
        أي ربط موجود قبل كده (مدمجة بنفس الاسم زي بصمة/الان)
        بيفضل زي ما هو، وتعريف المستخدم بعد كده بيظلل عادي،
        و«استورد» بيضل شغال وبيعيد الربط زي قبل كده. أسماء
        المقدمة قابلة للتظليل بـ«ثابت» من المستخدم (ثابت باي
        كان شغال قبل المقدمة والمترجم بيقبله) — Env.shadowable."""
        shadowable = set()
        for mod in PRELUDE_MODULES:
            for fname, fn in self.modules.get(mod, {}).items():
                if fname not in self.globals.vars:
                    self.globals.set(fname, ("builtin", fn))
                    shadowable.add(fname)
        for const_name, const_value in (("باي", math.pi),
                                        ("أويلر", math.e)):
            if const_name not in self.globals.vars:
                self.globals.set(const_name, const_value)
                shadowable.add(const_name)
        self.globals.shadowable = shadowable

    # ---------- واجهة تفاعلية 1.0 (تكافؤ مع SahlUI على أندرويد) ----------
    # الحالة/المنطقة/القائمة قواميس حاملة بعلامات __state/__region/
    # __recycling. قيمة_الحالة جوه منطقة_تفاعلية بتسجل اعتماد المنطقة،
    # وعين_الحالة/زود_الحالة بيعيدوا بناء المعتمدين بس وينادوا المشتركين.
    # التنقل مكدس رجوع حقيقي (pop-to، سقف 50) زي SahlUI.navigate.
    def _theme_is_dark(self, theme):
        name = to_text(theme) if theme is not None else ""
        return any(k in name for k in
                   ("dark", "داكن", "ليلي", "night", "أسود", "اسود"))

    def _as_state(self, value, name, line):
        if isinstance(value, dict) and value.get("__state"):
            return value
        raise SahlError(
            f"الدالة «{name}» محتاجة حالة من تفاعلي(...) أو عداد_حالة(...)، "
            f"جالها «{self.fmt(value)}»", line)

    def _rebuild_region(self, region, line):
        """إعادة بناء منطقة واحدة (سقف 10 مرات ضد حلقة حالة، زي أندرويد)."""
        guard = 0
        while True:
            region["__dirty_again"] = False
            region["__rebuilding"] = True
            for state in list(region["__deps"]):
                state["__dependents"] = [
                    r for r in state["__dependents"] if r is not region]
            region["__deps"] = []
            print("[منطقة تفاعلية]", file=self.out)
            self._ui_tracking.append(region)
            try:
                self._call_value(region["__builder"], [], line)
            finally:
                self._ui_tracking.pop()
                region["__rebuilding"] = False
            if not region["__dirty_again"]:
                return
            guard += 1
            if guard >= 10:
                print("[منطقة تفاعلية: وقفنا إعادة البناء بعد 10 مرات "
                      "(حلقة حالة؟)]", file=self.out)
                return

    def _call_flexible(self, fn, args, line):
        """ينادي دالة سهل بعدد معاملاتها الفعلي (حارس بـ0..3، مصنع
        خدمة بـ0 أو 1، تأثير بعدد الاعتماديات) — الزيادة بتتقطع
        والناقص بياخد افتراضياته/خطأه الطبيعي."""
        target = fn.fn if isinstance(fn, BoundMethod) else fn
        if isinstance(target, SahlFunction) and not target.variadic:
            args = list(args)[:len(target.params)]
        return self._call_value(fn, list(args), line)

    def _notify_state(self, state, line):
        for region in list(state["__dependents"]):
            if region["__rebuilding"]:
                region["__dirty_again"] = True
            else:
                self._rebuild_region(region, line)
        # مشتقات/تأثيرات الأول عشان اللي بيقرأ مشتق يشوف الجديد
        for hook in list(state.get("__derived", [])):
            hook(line)
        for fn in list(state["__listeners"].values()):
            self._call_flexible(fn, [state["__value"]], line)

    def _set_state(self, state, value, line, internal=False):
        if state.get("__computed") and not internal:
            raise SahlError(
                "الحالة المشتقة للقراءة بس — غير الحالة الأصلية "
                "اللي اتبنت منها بـ«عين_الحالة»", line)
        if self._values_equal(state["__value"], value):
            return value  # نفس القيمة: مفيش إعادة بناء على الفاضي
        state["__previous"] = state["__value"]
        state["__value"] = value
        if self._batch_depth > 0:
            if not any(s is state for s in self._batch_pending):
                self._batch_pending.append(state)
            return value
        self._notify_state(state, line)
        return value

    def _flush_batch(self, line):
        pending, self._batch_pending = self._batch_pending, []
        for state in pending:
            self._notify_state(state, line)

    def _render_recycling(self, holder, line):
        items = holder["__items"]
        print(f"[قائمة معاد تدويرها: {len(items)} عنصر]", file=self.out)
        # معاينة أول 5 صفوف بس — الباقي بيتبني عند التمرير على أندرويد
        for pos, item in enumerate(items[:5]):
            self._call_value(holder["__builder"], [item, pos], line)
        if len(items) > 5:
            print(f"[… و{len(items) - 5} عنصر كمان]", file=self.out)

    def _nav_known(self, name):
        return not self._nav_pages or name in self._nav_pages

    def _guard_decision(self, target, nav_args, line=None):
        """حراس عامة ثم حارس الصفحة: أول منع/تحويل بيكسب."""
        from .wave27_arch import normalize_guard_decision
        fns = list(self._guards_global) + \
            list(self._guards_page.get(target, []))
        for fn in fns:
            decision = normalize_guard_decision(self._call_flexible(
                fn, [self.current_page or "", target,
                     dict(nav_args or {})], line), line)
            if not decision["اسمح"]:
                return decision
        return {"اسمح": True, "تحويل": "", "سبب": ""}

    def _guard_gate(self, name, nav_args=None, _depth=0,
                    _kind="تنقل"):
        """None = كمل التنقل، أو نتيجة نهائية (منع/تحويل اتنفذ)."""
        if name == self.current_page or not self._nav_known(name) or \
                not (self._guards_global or self._guards_page.get(name)):
            return None
        decision = self._guard_decision(name, nav_args)
        if decision["اسمح"]:
            return None
        self._guard_deny_reason = decision["سبب"]
        self._last_nav = {
            "من": self.current_page or "", "إلى": name,
            "مسموح": False, "سبب": decision["سبب"],
            "تحويل": decision["تحويل"], "نوع": _kind,
            "from": self.current_page or "", "to": name,
            "allowed": False, "reason": decision["سبب"],
            "redirect": decision["تحويل"], "kind": _kind}
        if decision["تحويل"]:
            if _depth >= 5:
                print("[حلقة تحويل حراس تنقل: وقفنا بعد 5]",
                      file=self.out)
                return False
            print(f"[حارس تنقل حول لـ: {decision['تحويل']}]",
                  file=self.out)
            return self._nav_go(decision["تحويل"],
                                nav_args=nav_args,
                                _depth=_depth + 1, _kind=_kind)
        print(f"[منع تنقل لـ{name}: {decision['سبب']}]",
              file=self.out)
        return False

    def _nav_go(self, name, replace=False, nav_args=None,
                _depth=0, _kind="تنقل"):
        gated = self._guard_gate(name, nav_args, _depth, _kind)
        if gated is not None:
            return gated
        source = self.current_page or ""
        ok = self._nav_go_apply(name, replace=replace,
                                nav_args=nav_args)
        if ok:
            if _depth == 0:
                self._guard_deny_reason = ""
            self._last_nav = {
                "من": source, "إلى": name, "مسموح": True,
                "سبب": "", "تحويل": "", "نوع": _kind,
                "from": source, "to": name, "allowed": True,
                "reason": "", "redirect": "", "kind": _kind}
        return ok

    def _nav_go_apply(self, name, replace=False, nav_args=None):
        """تنقل: دفع الحالية في المكدس (أو pop-to لو الهدف فيه أصلاً).
        nav_args=None تنقل عادي (معاملات فاضية أو مستعادة عند pop-to)،
        وقاموس من تنقل_مع بعد التحقق من نوعه."""
        if not self._nav_known(name):
            print(f"[مفيش صفحة اسمها {name}]", file=self.out)
            return False
        if replace:
            kept = [(p, a) for p, a in zip(self._nav_stack,
                                           self._nav_args_stack)
                    if p != name]
            self._nav_stack = [p for p, _a in kept]
            self._nav_args_stack = [a for _p, a in kept]
            self.current_page = name
            self._nav_args = dict(nav_args) if nav_args is not None else {}
            print(f"[تنقل بدون رجوع: {name}]", file=self.out)
            return True
        if name == self.current_page:
            if nav_args is not None:
                self._nav_args = dict(nav_args)
            print(f"[تنقل: {name}]", file=self.out)
            return True
        if name in self._nav_stack:
            idx = len(self._nav_stack) - 1 - self._nav_stack[::-1].index(name)
            restored = self._nav_args_stack[idx] \
                if idx < len(self._nav_args_stack) else {}
            del self._nav_stack[idx:]
            del self._nav_args_stack[idx:]
            self._nav_args = dict(nav_args) if nav_args is not None \
                else dict(restored)
        elif self.current_page is not None:
            self._nav_stack.append(self.current_page)
            self._nav_args_stack.append(dict(self._nav_args))
            del self._nav_stack[:-50]  # سقف 50 خطوة زي أندرويد
            del self._nav_args_stack[:-50]
            self._nav_args = dict(nav_args) if nav_args is not None else {}
        else:
            self._nav_args = dict(nav_args) if nav_args is not None else {}
        self.current_page = name
        print(f"[تنقل: {name}]", file=self.out)
        return True

    def _nav_back(self):
        if not self._nav_stack:
            print("[رجوع]", file=self.out)
            return False
        gated = self._guard_gate(self._nav_stack[-1], _kind="رجوع")
        if gated is not None:
            return gated
        source = self.current_page or ""
        self.current_page = self._nav_stack.pop()
        self._nav_args = self._nav_args_stack.pop() \
            if self._nav_args_stack else {}
        print(f"[رجوع: {self.current_page}]", file=self.out)
        self._last_nav = {
            "من": source, "إلى": self.current_page, "مسموح": True,
            "سبب": "", "تحويل": "", "نوع": "رجوع",
            "from": source, "to": self.current_page, "allowed": True,
            "reason": "", "redirect": "", "kind": "رجوع"}
        return True

    # أنواع معاملات التنقل المكتوبة (عرف_مسار/تنقل_مع) — نفس SahlUI
    _NAV_ARG_TYPES = {"رقم": "number", "number": "number",
                      "نص": "string", "string": "string",
                      "منطقي": "boolean", "boolean": "boolean",
                      "قائمة": "list", "list": "list",
                      "قاموس": "dict", "dict": "dict",
                      "طقم": "set", "set": "set",
                      "اي": "any", "أي": "any", "any": "any"}

    def _nav_type_ok(self, value, kind):
        if kind == "any":
            return True
        if kind == "number":
            return isinstance(value, (int, float)) \
                and not isinstance(value, bool)
        if kind == "string":
            return isinstance(value, str)
        if kind == "boolean":
            return isinstance(value, bool)
        if kind == "list":
            return isinstance(value, list)
        if kind == "set":
            return isinstance(value, SahlSet)
        if kind == "dict":
            return isinstance(value, dict)
        return False

    def _validate_nav_args(self, page, nav_args, line):
        spec = self._nav_routes.get(page)
        if spec is None:
            return dict(nav_args)
        for key in nav_args:
            if key not in spec:
                raise SahlError(
                    f"معامل تنقل مش معرف «{key}» لصفحة «{page}» — "
                    f"المعرف: {'، '.join(spec) or 'مفيش'}", line)
        for key, type_name in spec.items():
            optional = type_name.endswith(("؟", "?"))
            base = type_name.rstrip("؟?").strip()
            kind = self._NAV_ARG_TYPES[base]
            if key not in nav_args:
                if not optional:
                    raise SahlError(
                        f"معامل تنقل إجباري ناقص «{key}» ({type_name}) "
                        f"لصفحة «{page}»", line)
            elif not self._nav_type_ok(nav_args[key], kind):
                raise SahlError(
                    f"معامل التنقل «{key}» لصفحة «{page}» لازم يكون "
                    f"{type_name}، جاله {self.value_type_name(nav_args[key])}",
                    line)
        return dict(nav_args)

    def _install_ui_builtins(self):
        def need_range(args, lo, hi, name, line):
            if not lo <= len(args) <= hi:
                want = str(lo) if lo == hi else f"{lo}..{hi}"
                raise SahlError(
                    f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                    line)

        def b_state(args, line):
            need_range(args, 0, 1, "تفاعلي", line)
            return {"__state": True,
                    "__value": args[0] if args else None,
                    "__listeners": {}, "__next_listener": 1,
                    "__dependents": [], "__derived": [],
                    "__previous": None, "__computed": False}

        def b_counter_state(args, line):
            # عداد_حالة() من غير قيمة بيبدأ من صفر (مش فاضي)
            need_range(args, 0, 1, "عداد_حالة", line)
            return {"__state": True,
                    "__value": args[0] if args else 0,
                    "__listeners": {}, "__next_listener": 1,
                    "__dependents": [], "__derived": [],
                    "__previous": None, "__computed": False}

        def b_state_value(args, line):
            check_arity(args, 1, "قيمة_الحالة", line)
            state = self._as_state(args[0], "قيمة_الحالة", line)
            if self._ui_tracking:
                region = self._ui_tracking[-1]
                if not any(r is region for r in state["__dependents"]):
                    state["__dependents"].append(region)
                if not any(s is state for s in region["__deps"]):
                    region["__deps"].append(state)
            return state["__value"]

        def b_set_state(args, line):
            check_arity(args, 2, "عين_الحالة", line)
            return self._set_state(
                self._as_state(args[0], "عين_الحالة", line), args[1], line)

        def b_inc_state(args, line):
            need_range(args, 1, 2, "زود_الحالة", line)
            state = self._as_state(args[0], "زود_الحالة", line)
            amount = args[1] if len(args) > 1 else 1
            current = state["__value"]
            for value, what in ((current, "قيمة الحالة"),
                                (amount, "مقدار الزيادة")):
                if not isinstance(value, (int, float)) \
                        or isinstance(value, bool):
                    raise SahlError(
                        f"الدالة «زود_الحالة» {what} لازم يكون رقم، "
                        f"جاله «{self.fmt(value)}»", line)
            nxt = current + amount
            if isinstance(nxt, float) and nxt.is_integer():
                nxt = int(nxt)
            return self._set_state(state, nxt, line)

        def b_on_change(args, line):
            check_arity(args, 2, "عند_تغير_الحالة", line)
            state = self._as_state(args[0], "عند_تغير_الحالة", line)
            if not self._is_callable(args[1]):
                raise SahlError(
                    "الدالة «عند_تغير_الحالة» محتاجة دالة اشتراك: "
                    "عند_تغير_الحالة(حالة، دالة(قيمة) { ... })", line)
            sub_id = state["__next_listener"]
            state["__next_listener"] += 1
            state["__listeners"][sub_id] = args[1]
            return sub_id

        def b_off_change(args, line):
            check_arity(args, 2, "الغ_اشتراك_الحالة", line)
            state = self._as_state(args[0], "الغ_اشتراك_الحالة", line)
            state["__listeners"].pop(args[1], None)
            return True

        def b_region(args, line):
            check_arity(args, 1, "منطقة_تفاعلية", line)
            if not self._is_callable(args[0]):
                raise SahlError(
                    "منطقة_تفاعلية محتاجة دالة بناء، مش قيمة ثابتة: "
                    "منطقة_تفاعلية(دالة() { ... })", line)
            region = {"__region": True, "__builder": args[0],
                      "__deps": [], "__rebuilding": False,
                      "__dirty_again": False}
            self._ui_regions.append(region)
            self._rebuild_region(region, line)
            return region

        def b_rebuild_all(args, line):
            check_arity(args, 0, "إعادة_بناء", line)
            for region in list(self._ui_regions):
                if region["__rebuilding"]:
                    region["__dirty_again"] = True
                else:
                    self._rebuild_region(region, line)
            return True

        def b_rebuild_region(args, line):
            check_arity(args, 1, "حدث_منطقة", line)
            region = args[0]
            if not (isinstance(region, dict) and region.get("__region")):
                raise SahlError(
                    "الدالة «حدث_منطقة» محتاجة منطقة من منطقة_تفاعلية(...)، "
                    f"جالها «{self.fmt(region)}»", line)
            if region["__rebuilding"]:
                region["__dirty_again"] = True
            else:
                self._rebuild_region(region, line)
            return region

        def _as_items(value, name, line):
            if value is None:
                return []
            if isinstance(value, SahlRange):
                return value.to_list(line)
            if isinstance(value, list):
                return list(value)
            raise SahlError(
                f"الدالة «{name}» محتاجة قائمة عناصر، "
                f"جالها «{self.fmt(value)}»", line)

        def _as_recycling(value, name, line):
            if isinstance(value, dict) and value.get("__recycling"):
                return value
            raise SahlError(
                f"الدالة «{name}» محتاجة قائمة من قائمة_معاد_تدويرها(...)، "
                f"جالها «{self.fmt(value)}»", line)

        def b_recycling(args, line):
            need_range(args, 2, 3, "قائمة_معاد_تدويرها", line)
            if not self._is_callable(args[1]):
                raise SahlError(
                    "قائمة_معاد_تدويرها محتاجة دالة صف: "
                    "دالة(عنصر, موضع) { ... }", line)
            holder = {"__recycling": True,
                      "__items": _as_items(args[0], "قائمة_معاد_تدويرها",
                                           line),
                      "__builder": args[1],
                      "__height": args[2] if len(args) > 2 else 420,
                      "__on_click": None}
            self._render_recycling(holder, line)
            return holder

        def b_update_recycling(args, line):
            check_arity(args, 2, "حدث_قائمة_معاد_تدويرها", line)
            holder = _as_recycling(args[0], "حدث_قائمة_معاد_تدويرها", line)
            holder["__items"] = _as_items(
                args[1], "حدث_قائمة_معاد_تدويرها", line)
            self._render_recycling(holder, line)
            return holder

        def b_on_item_click(args, line):
            check_arity(args, 2, "عند_ضغط_عنصر", line)
            holder = _as_recycling(args[0], "عند_ضغط_عنصر", line)
            if not self._is_callable(args[1]):
                raise SahlError(
                    "الدالة «عند_ضغط_عنصر» محتاجة دالة: "
                    "عند_ضغط_عنصر(قائمة، دالة(عنصر, موضع) { ... })", line)
            holder["__on_click"] = args[1]
            return holder

        def b_nav_replace(args, line):
            check_arity(args, 1, "تنقل_بدون_رجوع", line)
            return self._nav_go(to_text(args[0]), replace=True)

        def b_back_to(args, line):
            check_arity(args, 1, "ارجع_لـ", line)
            name = to_text(args[0])
            if not self._nav_known(name):
                print(f"[مفيش صفحة اسمها {name}]", file=self.out)
                return False
            if name in self._nav_stack:
                idx = len(self._nav_stack) - 1 \
                    - self._nav_stack[::-1].index(name)
                self._nav_args = self._nav_args_stack[idx] \
                    if idx < len(self._nav_args_stack) else {}
                del self._nav_stack[idx:]
                del self._nav_args_stack[idx:]
            else:
                self._nav_stack = []
                self._nav_args_stack = []
                self._nav_args = {}
            self.current_page = name
            print(f"[رجوع لـ: {name}]", file=self.out)
            return True

        def b_current_page(args, line):
            check_arity(args, 0, "الصفحة_الحالية", line)
            return self.current_page or ""

        def b_nav_depth(args, line):
            check_arity(args, 0, "عمق_التنقل", line)
            return len(self._nav_stack)

        def b_clear_nav(args, line):
            check_arity(args, 0, "امسح_مكدس_التنقل", line)
            self._nav_stack = []
            self._nav_args_stack = []
            return True

        def b_define_route(args, line):
            check_arity(args, 2, "عرف_مسار", line)
            page = to_text(args[0])
            if not isinstance(args[1], dict):
                raise SahlError(
                    "عرف_مسار مستنية قاموس أنواع: عرف_مسار(\"تفاصيل\"، "
                    "{\"معرف\": \"رقم\"، \"اسم\": \"نص؟\"})", line)
            spec = {}
            for key, type_name in args[1].items():
                type_name = to_text(type_name)
                base = type_name.rstrip("؟?").strip()
                if base not in self._NAV_ARG_TYPES:
                    raise SahlError(
                        f"نوع معامل تنقل مش معروف «{type_name}» — المتاح: "
                        "رقم/نص/منطقي/قائمة/قاموس/اي (و؟ للاختياري)", line)
                spec[to_text(key)] = type_name
            self._nav_routes[page] = spec
            return True

        def b_navigate_with(args, line):
            need_range(args, 1, 2, "تنقل_مع", line)
            page = to_text(args[0])
            nav_args = args[1] if len(args) > 1 else {}
            if nav_args is None:
                nav_args = {}
            if not isinstance(nav_args, dict):
                raise SahlError(
                    "تنقل_مع مستنية قاموس معاملات: تنقل_مع(\"تفاصيل\"، "
                    "{\"معرف\": 5})", line)
            nav_args = {to_text(k): v for k, v in nav_args.items()}
            checked = self._validate_nav_args(page, nav_args, line)
            if not self._nav_known(page):
                raise SahlError(f"مفيش صفحة اسمها «{page}»", line)
            return self._nav_go(page, nav_args=checked)

        def b_nav_args(args, line):
            check_arity(args, 0, "معاملات_التنقل", line)
            return dict(self._nav_args)

        def b_nav_arg(args, line):
            need_range(args, 1, 2, "معامل_تنقل", line)
            key = to_text(args[0])
            return self._nav_args.get(key, args[1] if len(args) > 1 else None)

        def b_describe(args, line):
            check_arity(args, 2, "وصف_وصول", line)
            if isinstance(args[0], dict):
                args[0]["__description"] = to_text(args[1])
            print(f"[وصف وصول: {to_text(args[1])}]", file=self.out)
            return args[0]

        def b_heading(args, line):
            check_arity(args, 1, "عنوان_وصول", line)
            if isinstance(args[0], dict):
                args[0]["__heading"] = True
            print("[عنوان وصول]", file=self.out)
            return args[0]

        def b_dynamic(args, line):
            check_arity(args, 0, "يدعم_ألوان_النظام", line)
            return False  # المفسر مش أندرويد — مفيش ألوان نظام هنا

        def b_dark(args, line):
            check_arity(args, 0, "الوضع_الداكن", line)
            return bool(self._dark_mode or self._theme_is_dark(self.theme))

        def b_toggle_dark(args, line):
            check_arity(args, 0, "بدل_الوضع_الليلي", line)
            self._dark_mode = not b_dark([], line)
            self.theme = "calm-dark" if self._dark_mode else "calm-light"
            print(f"[سمة: {self.theme}]", file=self.out)
            return self.theme

        def b_switch_theme(args, line):
            self.theme = args[0] if args else ""
            self._dark_mode = self._theme_is_dark(self.theme)
            return self.theme

        def b_current_theme(args, line):
            return to_text(self.theme) if self.theme else "mono-light"

        ui = {
            "تفاعلي": b_state, "عداد_حالة": b_counter_state, "state": b_state,
            "قيمة_الحالة": b_state_value,
            "عين_الحالة": b_set_state,
            "زود_الحالة": b_inc_state,
            "عند_تغير_الحالة": b_on_change,
            "الغ_اشتراك_الحالة": b_off_change,
            "منطقة_تفاعلية": b_region, "reactive_region": b_region,
            "إعادة_بناء": b_rebuild_all, "اعادة_بناء": b_rebuild_all,
            "حدث_منطقة": b_rebuild_region,
            "قائمة_معاد_تدويرها": b_recycling,
            "recycling_list": b_recycling,
            "حدث_قائمة_معاد_تدويرها": b_update_recycling,
            "عند_ضغط_عنصر": b_on_item_click,
            "تنقل_بدون_رجوع": b_nav_replace,
            "ارجع_لـ": b_back_to,
            "الصفحة_الحالية": b_current_page,
            "عمق_التنقل": b_nav_depth,
            "امسح_مكدس_التنقل": b_clear_nav,
            "عرف_مسار": b_define_route, "define_route": b_define_route,
            "تنقل_مع": b_navigate_with, "navigate_with": b_navigate_with,
            "معاملات_التنقل": b_nav_args, "nav_args": b_nav_args,
            "معامل_تنقل": b_nav_arg, "nav_arg": b_nav_arg,
            "وصف_وصول": b_describe,
            "عنوان_وصول": b_heading,
            "يدعم_ألوان_النظام": b_dynamic,
            "يدعم_الوان_النظام": b_dynamic,
            "بدل_الوضع_الليلي": b_toggle_dark,
            "الوضع_الداكن": b_dark,
            "بدل_السمة": b_switch_theme,
            "السمة_الحالية": b_current_theme,
        }
        for name, fn in ui.items():
            self.globals.set(name, ("builtin", fn))

    def _is_callable(self, value):
        return isinstance(value, (SahlFunction, BoundMethod, SahlClass)) \
            or (isinstance(value, tuple) and bool(value)
                and value[0] == "builtin")

    # ---------- أنواع وقت التشغيل ----------
    def value_type_name(self, v):
        if v is None:
            return "فاضي"
        if isinstance(v, bool):
            return "منطقي"
        if isinstance(v, (int, float)):
            return "رقم"
        if isinstance(v, str):
            return "نص"
        if isinstance(v, list):
            return "قائمة"
        if isinstance(v, SahlSet):
            return "طقم"
        if isinstance(v, dict):
            if is_result(v):
                return "نتيجة"
            if v.get("__state"):
                return "حالة"
            if v.get("__store"):
                return "مخزن"
            if v.get("__region"):
                return "منطقة"
            if v.get("__recycling"):
                return "قائمة_معاد_تدويرها"
            return "قاموس"
        if isinstance(v, SahlRange):
            return "مدى"
        if isinstance(v, SahlEnumValue):
            return v.cls.name
        if isinstance(v, SahlInstance):
            return v.cls.name
        if isinstance(v, SahlClass):
            return "صنف"
        if isinstance(v, SahlTask):
            return "مهمة"
        if isinstance(v, SahlChannel):
            return "قناة"
        if isinstance(v, SahlFlow):
            return "تدفق"
        if isinstance(v, SahlAsyncGenerator):
            return "مولد_غير_متزامن"
        if isinstance(v, SahlGenerator):
            return "مولد"
        if isinstance(v, SahlFuture):
            return "مستقبل"
        return "دالة"

    def resolve_type(self, hint, bindings=None):
        """يبدل معاملات النوع ويفك اسم_نوع (مع الحفاظ على ؟)."""
        if not hint:
            return hint
        parts, nullable = union_parts(hint)
        if parts:
            resolved = [self.resolve_type(part, bindings) or part
                        for part in parts]
            return "|".join(resolved) + ("؟" if nullable else "")
        bindings = bindings or {}
        for _ in range(20):
            base, args, nullable = split_type(hint)
            if base in bindings and bindings[base] and not args:
                hint = bindings[base] + ("؟" if nullable and not
                                        bindings[base].endswith("؟") else "")
                continue
            if base in self.type_aliases:
                target = self.type_aliases[base]
                if args:  # اسم_نوع عام مش مدعوم — الوسائط تتجاهل
                    target = target
                hint = target + ("؟" if nullable and not
                                 target.endswith("؟") else "")
                continue
            if args:
                resolved = [self.resolve_type(a, bindings) or a for a in args]
                hint = f"{base}<{'، '.join(resolved)}>" + ("؟" if nullable else "")
            return hint
        return hint

    def check_value_type(self, value, hint, line, what="", bindings=None):
        """فحص نوع وقت التشغيل. يرجع القيمة أو يرمي SahlError."""
        if not hint:
            return value
        resolved = self.resolve_type(hint, bindings)
        parts, union_nullable = union_parts(resolved)
        if parts:
            if value is None:
                if union_nullable:
                    return value
                raise SahlError(
                    f"النوع غلط: {what or 'القيمة'} مستني «{resolved}» "
                    f"بس جاله «فاضي» (لو ممكن يبقى فاضي اكتب {resolved}؟)",
                    line)
            for part in parts:
                try:
                    return self.check_value_type(value, part, line, what,
                                                 bindings)
                except SahlError:
                    continue
            raise SahlError(
                f"النوع غلط: {what or 'القيمة'} مستني «{resolved}» بس "
                f"جاله «{self.value_type_name(value)}»", line)
        base, args, nullable = split_type(resolved)
        if value is None:
            if nullable or base in ("اي", "أي", "عنصر", "any", "فاضي"):
                return value
            raise SahlError(
                f"النوع غلط: {what or 'القيمة'} مستني «{resolved}» بس "
                f"جاله «فاضي» (لو ممكن يبقى فاضي اكتب {resolved}؟)", line)
        if base in ("اي", "أي", "عنصر", "any"):
            return value
        if base in ("نتيجة", "result") and base not in self.classes:
            if is_result(value):
                if args and value["ناجح"]:
                    self.check_value_type(value["القيمة"], args[0], line, what)
                return value
            raise SahlError(
                f"النوع غلط: {what or 'القيمة'} مستني «{resolved}» بس "
                f"جاله «{self.value_type_name(value)}»", line)
        primitives = {"رقم": (int, float), "number": (int, float),
                      "نص": str, "string": str, "منطقي": bool, "bool": bool,
                      "قائمة": list, "list": list, "قاموس": dict, "dict": dict,
                      "طقم": SahlSet, "set": SahlSet,
                      "مدى": SahlRange, "range": SahlRange,
                      "دالة": (SahlFunction, BoundMethod),
                      "function": (SahlFunction, BoundMethod),
                      "مهمة": (SahlTask, SahlFuture), "task": (SahlTask, SahlFuture),
                      "قناة": SahlChannel, "channel": SahlChannel,
                      "تدفق": SahlFlow, "flow": SahlFlow,
                      "مولد": SahlGenerator, "generator": SahlGenerator,
                      "مولد_غير_متزامن": SahlAsyncGenerator,
                      "async_generator": SahlAsyncGenerator,
                      "مستقبل": (SahlTask, SahlFuture)}
        ok = None
        if base in primitives:
            ok = isinstance(value, primitives[base]) and not (
                base in ("رقم", "number") and isinstance(value, bool))
            if ok and base in ("قائمة", "list") and args:
                for item in value:
                    self.check_value_type(item, args[0], line, what)
            if ok and base in ("طقم", "set") and args:
                for item in value.items:
                    self.check_value_type(item, args[0], line, what)
            if ok and base in ("قاموس", "dict") and len(args) > 1:
                for item in value.values():
                    self.check_value_type(item, args[1], line, what)
        elif base in self.classes:
            target = self.classes[base]
            ok = isinstance(value, SahlInstance) and value.cls.is_subtype_of(target)
            if base == "نتيجة" and is_result(value):
                ok = True
            if ok and args and value.type_args:
                # تباين: منتج (out) يقبل ابن، مستهلك (in) يقبل أب،
                # والثابت لازم نفس النوع بالظبط
                for i, want in enumerate(args):
                    if i >= len(value.type_args) or not value.type_args[i]:
                        continue
                    got = self.resolve_type(value.type_args[i])
                    param = target.type_params[i] \
                        if i < len(target.type_params) else None
                    variance = target.type_variance.get(param)
                    if variance == "out":
                        if not self._type_name_is_subtype(got, want):
                            ok = False
                    elif variance == "in":
                        if not self._type_name_is_subtype(want, got):
                            ok = False
                    elif got != self.resolve_type(want):
                        ok = False
        elif bindings and base in bindings:
            ok = True  # معامل نوع مش مربوط — محو (erasure)
        if ok is None:
            raise SahlError(f"نوع مش معروف: «{base}»", line)
        if not ok:
            raise SahlError(
                f"النوع غلط: {what or 'القيمة'} مستني «{resolved}» بس "
                f"جاله «{self.value_type_name(value)}»", line)
        return value

    def class_bindings(self, cls, type_args):
        """ربط معاملات نوع الصنف وأبوه: {نوع: رقم، ...}"""
        bindings = {p: None for p in cls.type_params}
        for param, arg in zip(cls.type_params, type_args or []):
            bindings[param] = arg
        if cls.parent is not None:
            parent_args = [self.resolve_type(a, bindings)
                           for a in cls.parent_type_args]
            for param, arg in zip(cls.parent.type_params, parent_args):
                bindings.setdefault(param, arg)
        return bindings

    def fmt(self, v, _seen=None):
        if isinstance(v, SahlEnumValue):
            return f"{v.cls.name}.{v.member}"
        if isinstance(v, SahlSet) and not v.items:
            return "طقم()"
        if isinstance(v, (list, dict, SahlSet)) or (
                isinstance(v, SahlInstance) and v.cls.kind == "data"):
            # قيمة بتشير لنفسها تتعرض بـ «...» مش تداخل لا نهائي
            if _seen is None:
                _seen = set()
            if id(v) in _seen:
                return "..."
            _seen = _seen | {id(v)}
            if isinstance(v, SahlSet):
                return "{" + "، ".join(
                    self.fmt(x, _seen) for x in v.items) + "}"
            if isinstance(v, SahlInstance):
                inner = "، ".join(f"{k}: {self.fmt(val, _seen)}"
                                   for k, val in v.fields.items())
                return f"{v.cls.name}({inner})"
            if isinstance(v, list):
                return "[" + "، ".join(self.fmt(x, _seen) for x in v) + "]"
            if is_result(v):
                if v["ناجح"]:
                    return f"نجاح({self.fmt(v['القيمة'], _seen)})"
                return f"فشل({self.fmt(v['الخطأ'], _seen)})"
            if v.get("__state"):
                return f"<حالة: {self.fmt(v.get('__value'), _seen)}>"
            if v.get("__store"):
                return "مخزن"
            if v.get("__region"):
                return "<منطقة تفاعلية>"
            if v.get("__recycling"):
                return (f"<قائمة معاد تدويرها: "
                        f"{len(v.get('__items') or [])} عنصر>")
            return to_text(v)
        if isinstance(v, SahlAsyncGenerator):
            return f"<مولد غير متزامن {v.name}>"
        if isinstance(v, SahlGenerator):
            return f"<مولد {v.name}>"
        if isinstance(v, (SahlFuture, SahlTask, SahlChannel, SahlFlow)):
            return to_text(v)
        if isinstance(v, SahlRange):
            return repr(v)
        if isinstance(v, SahlClass):
            return f"<صنف {v.name}>"
        if isinstance(v, (SahlFunction, BoundMethod)):
            fn = v.fn if isinstance(v, BoundMethod) else v
            return f"<دالة {fn.name}>"
        return to_text(v)


    # ---------- تعليقات @ وانعكاس (1.0) ----------
    def _eval_annotations(self, extras, env):
        out = []
        for name, arg_nodes, kwarg_nodes, _line in extras.get("annotations", []):
            out.append((name,
                        [self.eval(a, env) for a in arg_nodes],
                        {k: self.eval(v, env) for k, v in kwarg_nodes.items()}))
        return out

    def annotations_of(self, target, line=None):
        """تعليقات(هدف) -> [{الاسم، القيم، مسماة}] لصنف/دالة/نسخة/اسم."""
        annots = None
        if isinstance(target, str):
            annots = self.globals.lookup_annots(target)
            if annots is None:
                try:
                    target = self.globals.get(target, line)
                except SahlError:
                    raise SahlError(
                        f"مفيش تعريف اسمه «{target}» عشان أجيب تعليقاته", line)
        if annots is None:
            if isinstance(target, SahlClass):
                annots = target.annotations
            elif isinstance(target, SahlFunction):
                annots = target.annotations
            elif isinstance(target, BoundMethod):
                annots = target.fn.annotations
            elif isinstance(target, SahlInstance):
                annots = target.cls.annotations
            else:
                annots = []
        return [{"الاسم": name, "القيم": list(values), "مسماة": dict(named),
                 "name": name, "values": list(values)}
                for name, values, named in annots]

    # ---------- wave8: انعكاس أغنى + تسلسل تلقائي + تحقق ----------
    def _field_annotations(self, cls, fname):
        for owner in [cls] + cls.ancestors():
            if fname in owner.field_annotations:
                return owner.field_annotations[fname]
        return []

    def _validate_field(self, instance, fname, value, line):
        annots = self._field_annotations(instance.cls, fname)
        if annots:
            validate_value(value, annots, fname, line)
        return value

    def _resolve_class_target(self, target, line, what="الهدف"):
        if isinstance(target, SahlClass):
            return target, None
        if isinstance(target, SahlInstance):
            return target.cls, target
        if isinstance(target, str):
            cls = self.classes.get(target)
            if cls is None:
                try:
                    value = self.globals.get(target, line)
                except SahlError:
                    value = None
                if isinstance(value, SahlClass):
                    cls = value
            if cls is not None:
                return cls, None
            raise SahlError(
                f"مفيش صنف اسمه «{target}» — عرفه قبل الانعكاس عليه", line)
        raise SahlError(
            f"{what} لازم يكون صنف أو نسخة أو اسم صنف، جاله "
            f"«{self.value_type_name(target)}»", line)

    def _all_methods(self, cls):
        """{اسم: دالة} الأب/الواجهة الأول والابن يغلب عند التجاوز."""
        merged, order = {}, []
        sources = []
        for owner in reversed([cls] + cls.ancestors()):
            sources.append(owner)
        for iface in cls.all_interfaces():
            sources.append(iface)
        # الواجهات قبل الأصناف عشان تنفيذ الصنف يغلب الافتراضي
        ordered = [c for c in sources if c.kind == "interface"] + \
            [c for c in sources if c.kind != "interface"]
        for owner in ordered:
            for mname, fn in owner.methods.items():
                if mname not in merged:
                    order.append(mname)
                merged[mname] = fn
        return {name: merged[name] for name in order}

    def _annotation_dicts(self, annots):
        return [{"الاسم": name, "القيم": list(values),
                 "مسماة": dict(named), "name": name,
                 "values": list(values)}
                for name, values, named in annots or []]

    def _field_dicts(self, cls):
        out = []
        for fname, fdefault, ftype, owner in cls.all_fields():
            annots = self._field_annotations(cls, fname)
            out.append({
                "الاسم": fname, "name": fname, "النوع": "حقل",
                "kind": "field", "المالك": owner.name, "owner": owner.name,
                "النوع_المعلن": ftype, "type": ftype,
                "ثابت": cls.is_const_field(fname),
                "const": cls.is_const_field(fname),
                "ليه_افتراضي": fdefault is not None,
                "has_default": fdefault is not None,
                "تعليقات": self._annotation_dicts(annots),
                "annotations": self._annotation_dicts(annots)})
        return out

    def _method_dicts(self, cls):
        out = []
        for mname, fn in self._all_methods(cls).items():
            out.append({
                "الاسم": mname, "name": mname, "النوع": "دالة",
                "kind": "method",
                "المالك": fn.owner.name if fn.owner else cls.name,
                "owner": fn.owner.name if fn.owner else cls.name,
                "معاملات": list(fn.params), "params": list(fn.params),
                "أنواع_المعاملات": dict(fn.param_types),
                "نوع_الرجوع": fn.return_type,
                "مجرد": bool(fn.is_abstract),
                "abstract": bool(fn.is_abstract),
                "مشترك": bool(fn.is_static), "static": bool(fn.is_static),
                "غير_متزامن": bool(fn.is_async),
                "مولدة": bool(fn.is_generator),
                "generator": bool(fn.is_generator),
                "تعليقات": self._annotation_dicts(fn.annotations),
                "annotations": self._annotation_dicts(fn.annotations)})
        return out

    def _class_info(self, cls):
        kind_ar = {"class": "صنف", "data": "صنف_بيانات",
                   "interface": "واجهة", "enum": "تعداد"}.get(cls.kind, cls.kind)
        return {
            "الاسم": cls.name, "name": cls.name,
            "النوع": kind_ar, "kind": cls.kind,
            "الأب": cls.parent.name if cls.parent else None,
            "parent": cls.parent.name if cls.parent else None,
            "الواجهات": [i.name for i in cls.all_interfaces()],
            "interfaces": [i.name for i in cls.all_interfaces()],
            "مختوم": bool(cls.is_sealed), "sealed": bool(cls.is_sealed),
            "مجرد": bool(cls.is_abstract),
            "abstract": bool(cls.is_abstract),
            "معاملات_النوع": list(cls.type_params),
            "حقول": [f[0] for f in cls.all_fields()],
            "fields": [f[0] for f in cls.all_fields()],
            "دوال": list(self._all_methods(cls)),
            "methods": list(self._all_methods(cls)),
            "مشتركة": cls.static_member_names(),
            "static_members": cls.static_member_names(),
            "متداخلة": list(cls.nested), "nested": list(cls.nested),
            "أعضاء_تعداد": list(cls.enum_members),
            "تعليقات": self._annotation_dicts(cls.annotations),
            "annotations": self._annotation_dicts(cls.annotations)}

    def _member_dicts(self, cls):
        out = self._field_dicts(cls) + self._method_dicts(cls)
        for cname, child in cls.nested.items():
            out.append({"الاسم": cname, "name": cname,
                        "النوع": "صنف_متداخل", "kind": "nested_class",
                        "المالك": cls.name, "owner": cls.name,
                        "تعليقات": self._annotation_dicts(child.annotations)})
        for mname in cls.enum_members:
            out.append({"الاسم": mname, "name": mname,
                        "النوع": "عضو_تعداد", "kind": "enum_member",
                        "المالك": cls.name, "owner": cls.name,
                        "تعليقات": []})
        for sname in cls.static_fields:
            out.append({"الاسم": sname, "name": sname,
                        "النوع": "حقل_مشترك", "kind": "static_field",
                        "المالك": cls.name, "owner": cls.name,
                        "مشترك": True, "static": True,
                        "ثابت": sname in cls.static_consts,
                        "const": sname in cls.static_consts,
                        "تعليقات": []})
        consts = dict(cls.constants)
        for iface in cls.all_interfaces():
            for cname, cvalue in iface.constants.items():
                consts.setdefault(cname, cvalue)
        for cname in consts:
            out.append({"الاسم": cname, "name": cname,
                        "النوع": "ثابت", "kind": "constant",
                        "المالك": cls.name, "owner": cls.name,
                        "تعليقات": []})
        return out

    # ----- تسلسل تلقائي -----
    def _to_dict_value(self, value, line, _seen=None):
        if value is None or isinstance(value, (bool, int, float, str)):
            return value
        if _seen is None:
            _seen = set()
        if id(value) in _seen:
            raise SahlError("قيمة بتشير لنفسها ماينفعش تتسلسل لقاموس/جيسون",
                            line)
        _seen = _seen | {id(value)}
        if is_result(value):
            key = "القيمة" if value["ناجح"] else "الخطأ"
            return {"ناجح": value["ناجح"],
                    key: self._to_dict_value(value[key], line, _seen)}
        if isinstance(value, SahlEnumValue):
            return value.member
        if isinstance(value, SahlInstance):
            return {k: self._to_dict_value(v, line, _seen)
                    for k, v in value.fields.items()}
        if isinstance(value, SahlSet):
            return [self._to_dict_value(v, line, _seen)
                    for v in value.items]
        if isinstance(value, list):
            return [self._to_dict_value(v, line, _seen) for v in value]
        if isinstance(value, dict):
            return {to_text(k): self._to_dict_value(v, line, _seen)
                    for k, v in value.items()
                    if not (isinstance(k, str) and k.startswith("__"))}
        raise SahlError(
            f"مش قادر أسلسل قيمة من نوع «{self.value_type_name(value)}» "
            "لقاموس/جيسون", line)

    def _instance_to_json(self, instance, args, line):
        if len(args) > 1:
            raise SahlError("الى_جيسون بتاخد قيمة «جميل» اختيارية بس", line)
        pretty = truthy(args[0]) if args else False
        return _json.dumps(self._to_dict_value(instance, line),
                           ensure_ascii=False,
                           indent=2 if pretty else None,
                           separators=None if pretty else (", ", ": "))

    def _convert_value(self, value, hint, path, line, strict):
        """قيمة قاموس/جيسون -> قيمة سهل حسب النوع المعلن (صارم)."""
        if not hint:
            return value
        resolved = self.resolve_type(hint)
        base, args, nullable = split_type(resolved)
        if value is None:
            if nullable or base in ("اي", "أي", "عنصر", "any", "فاضي"):
                return None
            raise SahlError(
                f"«{path}» مستني «{hint}» بس جاله فاضي في القاموس", line)
        if base in ("اي", "أي", "عنصر", "any"):
            return value
        if base in ("نتيجة", "result"):
            if is_result(value):
                result = value
            elif isinstance(value, dict) and "ناجح" in value:
                if value["ناجح"]:
                    result = make_result(True, value.get("القيمة"))
                else:
                    result = make_result(False, error=value.get("الخطأ"))
            else:
                raise SahlError(
                    f"«{path}» مستني نتيجة (قاموس ناجح/قيمة) بس جاله "
                    f"«{self.fmt(value)}»", line)
            if args and result["ناجح"]:
                result = make_result(True, self._convert_value(
                    result["القيمة"], args[0], path, line, strict))
            return result
        primitives = {"رقم": (int, float), "number": (int, float),
                      "نص": str, "string": str,
                      "منطقي": bool, "bool": bool}
        if base in primitives:
            if not isinstance(value, primitives[base]) or (
                    base in ("رقم", "number") and isinstance(value, bool)):
                raise SahlError(
                    f"«{path}» مستني «{hint}» بس جاله "
                    f"«{self.value_type_name(value)}» في القاموس", line)
            return value
        if base in ("قائمة", "list"):
            if not isinstance(value, list):
                raise SahlError(
                    f"«{path}» مستني قائمة بس جاله "
                    f"«{self.value_type_name(value)}» في القاموس", line)
            if args:
                return [self._convert_value(v, args[0], f"{path}[{i}]",
                                            line, strict)
                        for i, v in enumerate(value)]
            return list(value)
        if base in ("طقم", "set"):
            if isinstance(value, SahlSet):
                items = list(value.items)
            elif isinstance(value, list):
                items = value
            else:
                raise SahlError(
                    f"«{path}» مستني طقم (قائمة في القاموس) بس جاله "
                    f"«{self.value_type_name(value)}» في القاموس", line)
            if args:
                items = [self._convert_value(v, args[0], f"{path}[{i}]",
                                             line, strict)
                         for i, v in enumerate(items)]
            return SahlSet(items)
        if base in ("قاموس", "dict"):
            if not isinstance(value, dict):
                raise SahlError(
                    f"«{path}» مستني قاموس بس جاله "
                    f"«{self.value_type_name(value)}» في القاموس", line)
            if len(args) > 1:
                return {k: self._convert_value(v, args[1], f"{path}.{k}",
                                               line, strict)
                        for k, v in value.items()}
            return dict(value)
        if base in self.classes:
            cls = self.classes[base]
            if isinstance(value, SahlInstance) and \
                    value.cls.is_subtype_of(cls):
                return value
            if cls.kind == "enum":
                if isinstance(value, str) and value in cls.enum_members:
                    return cls.enum_members[value]
                for member in cls.enum_members.values():
                    if self._values_equal(member.value, value):
                        return member
                raise SahlError(
                    f"«{path}» مستني عضو من التعداد «{base}» "
                    f"({'، '.join(cls.enum_members)}) بس جاله "
                    f"«{self.fmt(value)}»", line)
            if isinstance(value, dict):
                return self._from_dict(cls, value, line, strict, path)
            raise SahlError(
                f"«{path}» مستني «{base}» (قاموس حقوله) بس جاله "
                f"«{self.value_type_name(value)}» في القاموس", line)
        # معامل نوع/نوع مش معروف هنا: سيب القيمة زي ما هي (محو)
        return value

    def _from_dict(self, cls, data, line, strict=True, path=None):
        path = path or cls.name
        if cls.kind in ("interface", "enum"):
            raise SahlError(
                f"من_قاموس بيشتغل على صنف_بيانات/صنف، مش "
                f"{'واجهة' if cls.kind == 'interface' else 'تعداد'} "
                f"«{cls.name}»", line)
        if cls.is_sealed or cls.is_abstract:
            raise SahlError(
                f"«{cls.name}» {'مختوم' if cls.is_sealed else 'مجرد'} "
                "ماينفعش يتبني من قاموس مباشرة — استخدم صنف ابن خرساني",
                line)
        if not isinstance(data, dict):
            raise SahlError(
                f"من_قاموس مستني قاموس حقول «{cls.name}»، جاله "
                f"«{self.value_type_name(data)}»", line)
        fields = cls.all_fields()
        names = [f[0] for f in fields]
        unknown = [k for k in data if k not in names]
        if unknown and strict:
            raise SahlError(
                f"مفاتيح مش معروفة في قاموس «{cls.name}»: "
                f"{'، '.join(to_text(k) for k in unknown)} — الحقول: "
                f"{'، '.join(names)} (ابعت غلط كقيمة تالتة للتجاهل)", line)
        instance = SahlInstance(cls)
        for fname, fdefault, ftype, owner in fields:
            if fname in data:
                value = self._convert_value(
                    data[fname], ftype, f"{path}.{fname}", line, strict)
            elif fdefault is not None:
                value = self.eval(fdefault, owner.closure)
            else:
                raise SahlError(
                    f"حقل إجباري ناقص في قاموس «{cls.name}»: «{fname}»",
                    line)
            if ftype:
                self.check_value_type(value, ftype, line, f"«{fname}»")
            self._validate_field(instance, fname, value, line)
            instance.fields[fname] = value
        return instance

    def _validation_errors_of(self, instance):
        errors = []
        for fname in instance.fields:
            annots = self._field_annotations(instance.cls, fname)
            if annots:
                errors += validation_errors(
                    instance.fields[fname],
                    validation_rules(annots), fname)
        return errors

    def _install_wave27(self):
        """موجة 27 معمارية: مشتق/تأثير/دفعة، حراس وروابط عميقة،
        نموذج عرض وحالة بيانات، حاويات حقن، مساعدات اختبار واجهة.
        نفس دلالات SahlWave27.java؛ المفسر بلا شجرة واجهة حقيقية
        فعناصر الاختبار هي المسجلة صراحة + الصفحات."""
        from .wave27_arch import (WAVE27_SPECS, build_deep_link,
                                  match_deep_link, parse_deep_pattern)

        def need(args, lo, hi, name, line):
            if not lo <= len(args) <= hi:
                want = str(lo) if lo == hi else f"{lo}..{hi}"
                raise SahlError(
                    f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                    line)

        def copy_value(v):
            if isinstance(v, dict) and not v.get("__state"):
                return {k: copy_value(x) for k, x in v.items()}
            if isinstance(v, list):
                return [copy_value(x) for x in v]
            return v

        def as_deps(value, name, line):
            if not isinstance(value, list) or not value:
                raise SahlError(
                    f"«{name}» مستنية قائمة حالات معتمدة مش فاضية: "
                    f"{name}([حالة1، حالة2]، دالة(...) {{ ... }})", line)
            return [self._as_state(v, name, line) for v in value]

        def dep_values(deps):
            return [d["__value"] for d in deps]

        # ---------- حالة مشتقة/تأثير/دفعة ----------
        def b_computed(args, line):
            need(args, 2, 2, "مشتق", line)
            deps = as_deps(args[0], "مشتق", line)
            if not self._is_callable(args[1]):
                raise SahlError("«مشتق» مستنية دالة حساب تاني قيمة", line)
            state = {"__state": True, "__value": None,
                     "__listeners": {}, "__next_listener": 1,
                     "__dependents": [], "__derived": [],
                     "__previous": None, "__computed": True}
            state["__value"] = self._call_flexible(
                args[1], dep_values(deps), line)

            def recompute(ln, _s=state, _deps=deps, _fn=args[1]):
                seen = getattr(self, "_flush_seen", None)
                if seen is not None:
                    if id(_s) in seen:
                        return
                    seen.add(id(_s))
                self._set_state(_s, self._call_flexible(
                    _fn, dep_values(_deps), ln), ln, internal=True)
            for dep in deps:
                dep.setdefault("__derived", []).append(recompute)
            return state

        def b_effect(args, line):
            need(args, 2, 2, "تأثير", line)
            deps = as_deps(args[0], "تأثير", line)
            if not self._is_callable(args[1]):
                raise SahlError("«تأثير» مستنية دالة تاني قيمة", line)
            effect_id = self._next_effect
            self._next_effect += 1
            record = {"deps": deps, "fn": args[1], "cleanup": None,
                      "cancelled": False}
            self._effects[effect_id] = record

            def run(ln, _r=record, _id=effect_id):
                if _r["cancelled"]:
                    return
                seen = getattr(self, "_flush_seen", None)
                if seen is not None:
                    if ("effect", _id) in seen:
                        return
                    seen.add(("effect", _id))
                if _r["cleanup"] is not None:
                    cleanup, _r["cleanup"] = _r["cleanup"], None
                    self._call_flexible(cleanup, [], ln)
                result = self._call_flexible(
                    _r["fn"], dep_values(_r["deps"]), ln)
                if self._is_callable(result):
                    _r["cleanup"] = result
            record["run"] = run
            for dep in deps:
                dep.setdefault("__derived", []).append(run)
            run(line)
            return effect_id

        def b_cancel_effect(args, line):
            need(args, 1, 1, "الغ_تأثير", line)
            record = self._effects.pop(args[0], None)
            if record is None:
                return False
            record["cancelled"] = True
            for dep in record["deps"]:
                dep["__derived"] = [h for h in dep.get("__derived", [])
                                    if h is not record["run"]]
            if record["cleanup"] is not None:
                self._call_flexible(record["cleanup"], [], line)
            return True

        def b_batch(args, line):
            need(args, 1, 1, "دفعة_حالة", line)
            if not self._is_callable(args[0]):
                raise SahlError("«دفعة_حالة» مستنية دالة", line)
            self._batch_depth += 1
            try:
                return self._call_flexible(args[0], [], line)
            finally:
                self._batch_depth -= 1
                if self._batch_depth == 0:
                    self._flush_seen = set()
                    try:
                        self._flush_batch(line)
                    finally:
                        self._flush_seen = None

        def b_previous(args, line):
            need(args, 1, 1, "قيمة_سابقة", line)
            return self._as_state(args[0], "قيمة_سابقة", line).get(
                "__previous")

        def b_state_info(args, line):
            need(args, 1, 1, "معلومات_حالة", line)
            st = self._as_state(args[0], "معلومات_حالة", line)
            return {"قيمة": st["__value"], "value": st["__value"],
                    "سابقة": st.get("__previous"),
                    "previous": st.get("__previous"),
                    "مشتقة": bool(st.get("__computed")),
                    "computed": bool(st.get("__computed")),
                    "مشتركين": len(st["__listeners"]),
                    "listeners": len(st["__listeners"]),
                    "مناطق": len(st["__dependents"]),
                    "regions": len(st["__dependents"])}

        # ---------- حراس تنقل ----------
        def b_nav_guard(args, line):
            need(args, 2, 2, "حارس_تنقل", line)
            page = to_text(args[0]).strip()
            if not page or not self._is_callable(args[1]):
                raise SahlError(
                    "«حارس_تنقل» مستنية اسم صفحة ودالة قرار: "
                    "حارس_تنقل(\"محمية\"، دالة(مصدر، هدف، معاملات) "
                    "{ رجع صح })", line)
            self._guards_page.setdefault(page, []).append(args[1])
            return True

        def b_global_guard(args, line):
            need(args, 1, 1, "حارس_عام", line)
            if not self._is_callable(args[0]):
                raise SahlError("«حارس_عام» مستنية دالة قرار", line)
            self._guards_global.append(args[0])
            return True

        def b_remove_guard(args, line):
            need(args, 0, 1, "الغ_حارس_تنقل", line)
            if args:
                return self._guards_page.pop(
                    to_text(args[0]), None) is not None
            had = bool(self._guards_global)
            self._guards_global = []
            return had

        def b_list_guards(args, line):
            need(args, 0, 0, "حراس_التنقل", line)
            out = [{"صفحة": "*", "page": "*", "عام": True}
                   for _ in self._guards_global]
            for page, fns in self._guards_page.items():
                out += [{"صفحة": page, "page": page, "عام": False}
                        for _ in fns]
            return out

        # ---------- روابط عميقة ----------
        def b_define_deep(args, line):
            need(args, 2, 2, "عرف_رابط_عميق", line)
            pattern = to_text(args[0]).strip()
            parse_deep_pattern(pattern, line)
            page = to_text(args[1]).strip()
            if not page:
                raise SahlError("«عرف_رابط_عميق» اسم الصفحة فاضي", line)
            self._deep_routes = [(p, pg) for p, pg in self._deep_routes
                                 if p != pattern]
            self._deep_routes.append((pattern, page))
            return True

        def parse_deep(url, line):
            from urllib.parse import parse_qsl, urlsplit
            raw = to_text(url).strip()
            query = {}
            if "?" in raw:
                for k, v in parse_qsl(urlsplit(raw).query,
                                      keep_blank_values=True):
                    query[k] = v
            for pattern, page in self._deep_routes:
                params = match_deep_link(pattern, raw, line)
                if params is not None:
                    return {"مطابق": True, "matched": True,
                            "صفحة": page, "page": page,
                            "نمط": pattern, "pattern": pattern,
                            "معاملات": params, "params": dict(params),
                            "استعلام": query, "query": dict(query),
                            "رابط": raw, "url": raw}
            return {"مطابق": False, "matched": False, "صفحة": "",
                    "page": "", "نمط": "", "pattern": "",
                    "معاملات": {}, "params": {},
                    "استعلام": query, "query": query,
                    "رابط": raw, "url": raw}

        def b_parse_deep(args, line):
            need(args, 1, 1, "حلل_رابط_عميق", line)
            return parse_deep(args[0], line)

        def coerce_nav(page, params):
            spec = self._nav_routes.get(page, {})
            out = {}
            for key, value in params.items():
                kind = spec.get(key, "").rstrip("؟?").strip()
                if kind in ("رقم", "number") and isinstance(value, str):
                    try:
                        num = float(value)
                        value = int(num) if num == int(num) else num
                    except ValueError:
                        pass
                elif kind in ("منطقي", "boolean") and \
                        isinstance(value, str):
                    if value in ("صح", "true"):
                        value = True
                    elif value in ("غلط", "false"):
                        value = False
                out[key] = value
            return out

        def b_open_deep(args, line):
            need(args, 1, 1, "افتح_رابط_عميق", line)
            parsed = parse_deep(args[0], line)
            if not parsed["مطابق"]:
                print(f"[رابط عميق مش مطابق: {parsed['رابط']}]",
                      file=self.out)
                return False
            merged = dict(parsed["استعلام"])
            merged.update(parsed["معاملات"])
            nav_args = coerce_nav(parsed["صفحة"], merged)
            if parsed["صفحة"] in self._nav_routes:
                nav_args = self._validate_nav_args(
                    parsed["صفحة"], nav_args, line)
            return self._nav_go(parsed["صفحة"], nav_args=nav_args,
                                _kind="رابط_عميق")

        # ---------- نموذج عرض ----------
        def new_state(initial):
            return {"__state": True, "__value": copy_value(initial),
                    "__listeners": {}, "__next_listener": 1,
                    "__dependents": [], "__derived": [],
                    "__previous": None, "__computed": False}

        def vm_notify(vm, key, value, line):
            snapshot = {k: copy_value(s["__value"])
                        for k, s in vm["حالات"].items()}
            for fn in list(vm["مستمعين"].values()):
                self._call_flexible(fn, [key, value, snapshot], line)

        def vm_state_for(vm, key):
            if key not in vm["حالات"]:
                state = new_state(vm["ابتدائي"].get(key))
                vm["حالات"][key] = state

                def hook(ln, _vm=vm, _key=key, _s=state):
                    vm_notify(_vm, _key, _s["__value"], ln)
                state["__derived"].append(hook)
            return vm["حالات"][key]

        def as_vm(value, name, line):
            if isinstance(value, dict) and value.get("__vm"):
                return value
            if isinstance(value, str) and value in self._view_models:
                return self._view_models[value]
            raise SahlError(
                f"«{name}» مستنية نموذج عرض من نموذج_عرض(...)، "
                f"جالها «{self.fmt(value)}»", line)

        def make_vm(name, initial):
            vm = {"__vm": True, "اسم": name,
                  "ابتدائي": copy_value(initial or {}),
                  "حالات": {}, "مستمعين": {}, "عند_مسح": [],
                  "تالي": 1}
            for key in vm["ابتدائي"]:
                vm_state_for(vm, key)
            return vm

        def b_view_model(args, line):
            need(args, 1, 2, "نموذج_عرض", line)
            name = to_text(args[0]).strip()
            if not name:
                raise SahlError("«نموذج_عرض» الاسم فاضي", line)
            if name in self._view_models:
                return self._view_models[name]
            initial = args[1] if len(args) > 1 else {}
            if initial is None:
                initial = {}
            if not isinstance(initial, dict):
                raise SahlError(
                    "«نموذج_عرض» القيم الابتدائية قاموس: "
                    "نموذج_عرض(\"سلة\"، {\"عدد\": 0})", line)
            vm = make_vm(name, initial)
            self._view_models[name] = vm
            return vm

        def b_vm_set(args, line):
            need(args, 3, 3, "عين_قيمة_نموذج", line)
            vm = as_vm(args[0], "عين_قيمة_نموذج", line)
            key = to_text(args[1])
            return self._set_state(vm_state_for(vm, key), args[2], line)

        def b_vm_update(args, line):
            need(args, 2, 2, "حدث_نموذج", line)
            vm = as_vm(args[0], "حدث_نموذج", line)
            if not isinstance(args[1], dict):
                raise SahlError("«حدث_نموذج» مستنية قاموس قيم", line)
            self._batch_depth += 1
            try:
                for key, value in args[1].items():
                    self._set_state(vm_state_for(vm, to_text(key)),
                                    value, line)
            finally:
                self._batch_depth -= 1
                if self._batch_depth == 0:
                    self._flush_seen = set()
                    try:
                        self._flush_batch(line)
                    finally:
                        self._flush_seen = None
            return {k: copy_value(s["__value"])
                    for k, s in vm["حالات"].items()}

        def b_data_state(args, line):
            need(args, 0, 1, "حالة_بيانات", line)
            return make_vm("", {"وضع": "خامل",
                                "بيانات": args[0] if args else None,
                                "خطأ": ""})

        def data_update(vm, values, line):
            return b_vm_update([vm, values], line)

        # ---------- حقن تبعيات ----------
        def as_container(value):
            return value if isinstance(value, dict) and \
                value.get("__di") else None

        def split_container(args, name, line):
            if args and as_container(args[0]) is not None:
                return args[0], list(args[1:])
            return self._di_global, list(args)

        def find_entry(container, name):
            cur = container
            while cur is not None:
                if name in cur["خدمات"]:
                    return cur, cur["خدمات"][name]
                cur = cur["أب"]
            return None, None

        def resolve(container, name, line):
            owner, entry = find_entry(container, name)
            if entry is None:
                known = []
                cur = container
                while cur is not None:
                    known += list(cur["خدمات"])
                    cur = cur["أب"]
                raise SahlError(
                    f"خدمة «{name}» مش مسجلة — المسجل: "
                    f"{'، '.join(sorted(set(known))) or 'مفيش خدمات مسجلة'}",
                    line)
            override = entry.get("بديل")
            factory = override["factory"] if override else entry["factory"]
            singleton = override["singleton"] if override \
                else entry["singleton"]
            cache = override if override else entry
            if singleton and cache.get("ready"):
                return cache["instance"]
            if self._is_callable(factory):
                key = (id(owner), name)
                if key in self._di_resolving:
                    chain = " ← ".join(
                        [n for _i, n in self._di_resolving] + [name])
                    raise SahlError(
                        f"اعتماد دائري بين الخدمات: {chain}", line)
                self._di_resolving.append(key)
                try:
                    instance = self._call_flexible(
                        factory, [container], line)
                finally:
                    self._di_resolving.pop()
            else:
                instance = factory
            if singleton:
                cache["instance"] = instance
                cache["ready"] = True
            return instance

        def parse_opts(opts, name, line):
            singleton, lazy = True, True
            if opts is None:
                pass
            elif isinstance(opts, bool):
                singleton = opts
            elif isinstance(opts, dict):
                singleton = bool(opts.get(
                    "مفرد", opts.get("singleton", True)))
                lazy = bool(opts.get("كسول", opts.get("lazy", True)))
            else:
                raise SahlError(
                    f"خيارات «{name}»: منطقي (مفرد؟) أو قاموس "
                    "{\"مفرد\": صح، \"كسول\": صح}", line)
            return singleton, lazy

        def b_register(args, line):
            container, rest = split_container(args, "سجل_خدمة", line)
            need(rest, 2, 3, "سجل_خدمة", line)
            name = to_text(rest[0]).strip()
            if not name:
                raise SahlError("اسم الخدمة ماينفعش يكون فاضي", line)
            singleton, lazy = parse_opts(
                rest[2] if len(rest) > 2 else None, "سجل_خدمة", line)
            container["خدمات"][name] = {
                "factory": rest[1], "singleton": singleton,
                "instance": None, "ready": False, "بديل": None}
            if singleton and not lazy:
                resolve(container, name, line)
            return True

        def b_override(args, line):
            container, rest = split_container(args, "بديل_خدمة", line)
            need(rest, 2, 3, "بديل_خدمة", line)
            name = to_text(rest[0]).strip()
            if not name:
                raise SahlError("اسم الخدمة ماينفعش يكون فاضي", line)
            singleton, _lazy = parse_opts(
                rest[2] if len(rest) > 2 else None, "بديل_خدمة", line)
            entry = container["خدمات"].setdefault(name, {
                "factory": None, "singleton": singleton,
                "instance": None, "ready": False, "بديل": None,
                "من_بديل": True})
            entry["بديل"] = {"factory": rest[1],
                             "singleton": singleton,
                             "instance": None, "ready": False}
            return True

        def b_restore(args, line):
            container, rest = split_container(args, "استعد_خدمة", line)
            need(rest, 1, 1, "استعد_خدمة", line)
            name = to_text(rest[0])
            entry = container["خدمات"].get(name)
            if entry is None or entry.get("بديل") is None:
                return False
            entry["بديل"] = None
            if entry.get("من_بديل"):
                del container["خدمات"][name]
            return True

        # ---------- اختبار واجهة ----------
        def ui_nodes():
            nodes = [{"اسم": page, "name": page, "نص": page,
                      "text": page, "وصف": "صفحة", "نوع": "صفحة",
                      "type": "page", "ظاهر": page == self.current_page,
                      "visible": page == self.current_page,
                      "مفعل": True, "enabled": True,
                      "قابل_ضغط": True, "clickable": True,
                      "مصدر": "مفسر", "source": "interpreter"}
                     for page in self._nav_pages]
            for name, target in self._test_nodes.items():
                nodes.append({
                    "اسم": name, "name": name,
                    "نص": target if isinstance(target, str) else name,
                    "text": target if isinstance(target, str) else name,
                    "وصف": name, "نوع": "مسجل", "type": "registered",
                    "ظاهر": True, "visible": True, "مفعل": True,
                    "enabled": True,
                    "قابل_ضغط": self._is_callable(target),
                    "clickable": self._is_callable(target),
                    "مصدر": "مفسر", "source": "interpreter"})
            return nodes

        def find_node(query):
            q = to_text(query).strip()
            nodes = ui_nodes()
            for node in nodes:
                if q in (node["اسم"], node["نص"], node["وصف"]):
                    return node
            for node in nodes:
                if q and (q in node["نص"] or q in node["وصف"]):
                    return node
            return None

        def assert_node(query, name, line):
            node = find_node(query)
            if node is None:
                known = "، ".join(n["اسم"] for n in ui_nodes()) \
                    or "مفيش عناصر"
                raise SahlError(
                    f"تأكد فشل في «{name}»: مفيش عنصر «{query}» — "
                    f"الموجود: {known}", line)
            return node

        fns = {
            "مشتق": b_computed, "حالة_مشتقة": b_computed,
            "تأثير": b_effect, "الغ_تأثير": b_cancel_effect,
            "دفعة_حالة": b_batch, "قيمة_سابقة": b_previous,
            "معلومات_حالة": b_state_info,
            "حارس_تنقل": b_nav_guard, "حارس_عام": b_global_guard,
            "الغ_حارس_تنقل": b_remove_guard,
            "امسح_حراس_التنقل": lambda a, line: (
                self._guards_global.clear(),
                self._guards_page.clear(), True)[2],
            "حراس_التنقل": b_list_guards,
            "سبب_منع_تنقل": lambda a, line: self._guard_deny_reason,
            "آخر_تنقل": lambda a, line: dict(self._last_nav),
            "عرف_رابط_عميق": b_define_deep,
            "حلل_رابط_عميق": b_parse_deep,
            "افتح_رابط_عميق": b_open_deep,
            "بني_رابط_عميق": lambda a, line: build_deep_link(
                to_text(a[0]), a[1], line),
            "روابط_عميقة_معرفة": lambda a, line: [
                {"نمط": p, "pattern": p, "صفحة": pg, "page": pg}
                for p, pg in self._deep_routes],
            "امسح_روابط_عميقة": lambda a, line: (
                self._deep_routes.clear(), True)[1],
            "نموذج_عرض": b_view_model,
            "حالة_نموذج": lambda a, line: vm_state_for(
                as_vm(a[0], "حالة_نموذج", line), to_text(a[1])),
            "قيمة_نموذج": lambda a, line: vm_state_for(
                as_vm(a[0], "قيمة_نموذج", line),
                to_text(a[1]))["__value"]
            if to_text(a[1]) in as_vm(a[0], "قيمة_نموذج", line)["حالات"]
            or len(a) < 3 else a[2],
            "عين_قيمة_نموذج": b_vm_set, "حدث_نموذج": b_vm_update,
            "لقطة_نموذج": lambda a, line: {
                k: copy_value(s["__value"]) for k, s in
                as_vm(a[0], "لقطة_نموذج", line)["حالات"].items()},
            "صفر_نموذج": lambda a, line: b_vm_update(
                [as_vm(a[0], "صفر_نموذج", line),
                 copy_value(as_vm(a[0], "صفر_نموذج", line)["ابتدائي"])],
                line),
            "عند_تغير_نموذج": lambda a, line: _vm_subscribe(a, line),
            "عند_مسح_نموذج": lambda a, line: _vm_on_dispose(a, line),
            "تخلص_نموذج": lambda a, line: _vm_dispose(a, line),
            "نماذج_عرض": lambda a, line: sorted(self._view_models),
            "حالة_بيانات": b_data_state,
            "عين_تحميل": lambda a, line: data_update(
                as_vm(a[0], "عين_تحميل", line),
                {"وضع": "تحميل" if len(a) < 2 or a[1] else "خامل",
                 "خطأ": ""}, line),
            "عين_نجاح_بيانات": lambda a, line: data_update(
                as_vm(a[0], "عين_نجاح_بيانات", line),
                {"وضع": "نجاح", "بيانات": a[1], "خطأ": ""}, line),
            "عين_خطأ_بيانات": lambda a, line: data_update(
                as_vm(a[0], "عين_خطأ_بيانات", line),
                {"وضع": "خطأ", "خطأ": to_text(a[1])}, line),
            "حاوية_حقن": lambda a, line: {
                "__di": True,
                "اسم": to_text(a[0]) if a else "حاوية",
                "أب": None, "خدمات": {}},
            "نطاق_حقن": lambda a, line: _di_scope(a, line),
            "سجل_خدمة": b_register,
            "احصل_خدمة": lambda a, line: resolve(
                split_container(a, "احصل_خدمة", line)[0],
                to_text(split_container(a, "احصل_خدمة", line)[1][0]),
                line),
            "هل_خدمة": lambda a, line: find_entry(
                split_container(a, "هل_خدمة", line)[0],
                to_text(split_container(a, "هل_خدمة", line)[1][0])
            )[1] is not None,
            "امسح_خدمة": lambda a, line: _di_remove(a, line),
            "امسح_الخدمات": lambda a, line: _di_clear(a, line),
            "خدمات_مسجلة": lambda a, line: _di_list(a, line),
            "بديل_خدمة": b_override, "استعد_خدمة": b_restore,
            "سجل_عنصر_اختبار": lambda a, line: (
                self._test_nodes.__setitem__(to_text(a[0]), a[1]),
                True)[1],
            "عناصر_واجهة": lambda a, line: ui_nodes(),
            "شجرة_واجهة": lambda a, line: {
                "صفحة": self.current_page or "",
                "page": self.current_page or "",
                "عناصر": ui_nodes(), "nodes": ui_nodes(),
                "مصدر": "مفسر", "source": "interpreter"},
            "ابحث_عنصر_واجهة": lambda a, line: find_node(a[0]),
            "تأكد_عنصر_موجود": lambda a, line: (
                assert_node(a[0], "تأكد_عنصر_موجود", line), True)[1],
            "تأكد_نص_واجهة": lambda a, line: (
                assert_node(a[0], "تأكد_نص_واجهة", line), True)[1],
            "اضغط_عنصر_واجهة": lambda a, line: _click_node(a, line),
            "تأكد_صفحة": lambda a, line: _assert_page(a, line),
            "لقطة_اختبار": lambda a, line: {
                "صفحة": self.current_page or "",
                "page": self.current_page or "",
                "عمق_تنقل": len(self._nav_stack),
                "nav_depth": len(self._nav_stack),
                "معاملات": dict(self._nav_args),
                "args": dict(self._nav_args),
                "عناصر": ui_nodes(), "nodes": ui_nodes(),
                "مصدر": "مفسر", "source": "interpreter"},
            "امسح_عناصر_اختبار": lambda a, line: (
                self._test_nodes.clear(), True)[1],
        }

        def _vm_subscribe(a, line):
            vm = as_vm(a[0], "عند_تغير_نموذج", line)
            if not self._is_callable(a[1]):
                raise SahlError("«عند_تغير_نموذج» مستنية دالة", line)
            sub_id = vm["تالي"]
            vm["تالي"] += 1
            vm["مستمعين"][sub_id] = a[1]
            return sub_id

        def _vm_on_dispose(a, line):
            vm = as_vm(a[0], "عند_مسح_نموذج", line)
            if not self._is_callable(a[1]):
                raise SahlError("«عند_مسح_نموذج» مستنية دالة", line)
            vm["عند_مسح"].append(a[1])
            return True

        def _vm_dispose(a, line):
            vm = as_vm(a[0], "تخلص_نموذج", line)
            for fn in list(vm["عند_مسح"]):
                self._call_flexible(fn, [], line)
            vm["مستمعين"].clear()
            if vm["اسم"] and self._view_models.get(vm["اسم"]) is vm:
                del self._view_models[vm["اسم"]]
            return True

        def _di_scope(a, line):
            if a and as_container(a[0]) is not None:
                parent = a[0]
                name = to_text(a[1]) if len(a) > 1 else "نطاق"
            else:
                parent = self._di_global
                name = to_text(a[0])
            return {"__di": True, "اسم": name, "أب": parent,
                    "خدمات": {}}

        def _di_remove(a, line):
            container, rest = split_container(a, "امسح_خدمة", line)
            return container["خدمات"].pop(to_text(rest[0]), None) \
                is not None

        def _di_clear(a, line):
            container, _rest = split_container(a, "امسح_الخدمات", line)
            container["خدمات"].clear()
            return True

        def _di_list(a, line):
            container, _rest = split_container(a, "خدمات_مسجلة", line)
            names, cur = set(), container
            while cur is not None:
                names.update(cur["خدمات"])
                cur = cur["أب"]
            return sorted(names)

        def _click_node(a, line):
            node = find_node(a[0])
            if node is None:
                return False
            target = self._test_nodes.get(node["اسم"])
            if self._is_callable(target):
                self._call_flexible(target, [], line)
                return True
            if node["نوع"] == "صفحة":
                return self._nav_go(node["اسم"], _kind="اختبار")
            return False

        def _assert_page(a, line):
            if (self.current_page or "") != to_text(a[0]):
                raise SahlError(
                    f"تأكد فشل في «تأكد_صفحة»: الصفحة الحالية "
                    f"«{self.current_page or ''}» مش «{a[0]}»", line)
            return True

        for ar, en, _java, lo, hi in WAVE27_SPECS:
            fn = fns[ar]

            def make(fn=fn, lo=lo, hi=hi, name=ar):
                def builtin(a, line):
                    need(a, lo, hi, name, line)
                    return fn(a, line)
                return builtin
            builtin = make()
            self.globals.set(ar, ("builtin", builtin))
            self.globals.set(en, ("builtin", builtin))


    def _install_wave8(self):
        """انعكاس/تسلسل/تحقق ببيانات الأصناف + إتاحة wave8 كمدمجات."""
        def need(args, lo, hi, name, line):
            if not lo <= len(args) <= hi:
                want = str(lo) if lo == hi else f"من {lo} لـ {hi}"
                raise SahlError(
                    f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                    line)

        def members(a, line):
            need(a, 1, 1, "أعضاء_صنف", line)
            cls, _inst = self._resolve_class_target(a[0], line)
            return self._member_dicts(cls)

        def methods(a, line):
            need(a, 1, 1, "دوال_صنف", line)
            cls, _inst = self._resolve_class_target(a[0], line)
            return self._method_dicts(cls)

        def fields(a, line):
            need(a, 1, 1, "حقول_صنف", line)
            cls, _inst = self._resolve_class_target(a[0], line)
            return self._field_dicts(cls)

        def info(a, line):
            need(a, 1, 1, "معلومات_صنف", line)
            cls, _inst = self._resolve_class_target(a[0], line)
            return self._class_info(cls)

        def has_member(a, line):
            need(a, 2, 2, "هل_عنده_عضو", line)
            cls, _inst = self._resolve_class_target(a[0], line)
            return any(m["الاسم"] == to_text(a[1])
                       for m in self._member_dicts(cls))

        def get_member(a, line):
            need(a, 2, 2, "احصل_عضو", line)
            if not isinstance(a[0], SahlInstance):
                raise SahlError("«احصل_عضو» بتشتغل على نسخة صنف", line)
            return self._get_member(a[0], to_text(a[1]), line)

        def set_member(a, line):
            need(a, 3, 3, "عين_عضو", line)
            if not isinstance(a[0], SahlInstance):
                raise SahlError("«عين_عضو» بتشتغل على نسخة صنف", line)
            name = to_text(a[1])
            if name not in a[0].fields:
                raise SahlError(
                    f"الصنف «{a[0].cls.name}» مفيهوش حقل «{name}»"
                    + did_you_mean(name, list(a[0].fields)), line)
            self._check_const_field(a[0], name, line)
            for fname, _d, ftype, _o in a[0].cls.all_fields():
                if fname == name and ftype:
                    self.check_value_type(
                        a[2], ftype, line, f"«{name}»",
                        self.class_bindings(a[0].cls, a[0].type_args))
            self._validate_field(a[0], name, a[2], line)
            a[0].fields[name] = a[2]
            return a[2]

        def call_member(a, line):
            need(a, 2, 3, "نادي_عضو", line)
            if not isinstance(a[0], SahlInstance):
                raise SahlError("«نادي_عضو» بتشتغل على نسخة صنف", line)
            name = to_text(a[1])
            fn = a[0].cls.lookup_method(name)
            if fn is None:
                raise SahlError(
                    f"الصنف «{a[0].cls.name}» مفيهوش دالة «{name}»"
                    + did_you_mean(name, list(self._all_methods(a[0].cls))),
                    line)
            call_args = a[2] if len(a) > 2 else []
            if not isinstance(call_args, list):
                raise SahlError(
                    "«نادي_عضو» القيم لازم تكون قائمة: "
                    "نادي_عضو(نسخة، \"دالة\"، [قيم])", line)
            return self._call_function(fn, list(call_args), line, a[0])

        def to_dict(a, line):
            need(a, 1, 1, "الى_قاموس", line)
            if not isinstance(a[0], (SahlInstance, list, dict)) \
                    and not is_result(a[0]):
                raise SahlError(
                    "«الى_قاموس» بتشتغل على نسخة صنف (صنف_بيانات غالباً) "
                    "أو قائمة/قاموس فيه نسخ", line)
            return self._to_dict_value(a[0], line)

        def from_dict(a, line):
            need(a, 2, 3, "من_قاموس", line)
            cls, _inst = self._resolve_class_target(a[0], line, "الصنف")
            strict = truthy(a[2]) if len(a) > 2 else True
            return self._from_dict(cls, a[1], line, strict)

        def to_json_class(a, line):
            need(a, 1, 2, "الى_جيسون_صنف", line)
            pretty = truthy(a[1]) if len(a) > 1 else False
            return _json.dumps(self._to_dict_value(a[0], line),
                               ensure_ascii=False,
                               indent=2 if pretty else None,
                               separators=None if pretty else (", ", ": "))

        def from_json_class(a, line):
            need(a, 2, 3, "من_جيسون_صنف", line)
            cls, _inst = self._resolve_class_target(a[0], line, "الصنف")
            if not isinstance(a[1], str):
                raise SahlError("«من_جيسون_صنف» مستنية نص جيسون", line)
            try:
                data = _json.loads(a[1])
            except ValueError as e:
                raise SahlError(f"نص جيسون غلط: {e}", line)
            strict = truthy(a[2]) if len(a) > 2 else True
            return self._from_dict(cls, data, line, strict)

        def errors_of(a, line):
            need(a, 1, 1, "أخطاء_تحقق", line)
            if not isinstance(a[0], SahlInstance):
                raise SahlError("«أخطاء_تحقق» بتشتغل على نسخة صنف", line)
            return self._validation_errors_of(a[0])

        def is_valid(a, line):
            need(a, 1, 1, "هل_صالح", line)
            if not isinstance(a[0], SahlInstance):
                raise SahlError("«هل_صالح» بتشتغل على نسخة صنف", line)
            return not self._validation_errors_of(a[0])

        def validate_inst(a, line):
            need(a, 1, 1, "تحقق_من", line)
            if not isinstance(a[0], SahlInstance):
                raise SahlError("«تحقق_من» بتشتغل على نسخة صنف", line)
            errors = self._validation_errors_of(a[0])
            if errors:
                raise SahlError("تحقق فشل: " + "؛ ".join(errors), line)
            return a[0]

        reflection = {}
        for names, fn in (
                (("أعضاء_صنف", "class_members"), members),
                (("دوال_صنف", "class_methods"), methods),
                (("حقول_صنف", "class_fields"), fields),
                (("معلومات_صنف", "class_info"), info),
                (("هل_عنده_عضو", "has_member"), has_member),
                (("احصل_عضو", "get_member"), get_member),
                (("عين_عضو", "set_member"), set_member),
                (("نادي_عضو", "call_member"), call_member)):
            for name in names:
                reflection[name] = fn
        serialization = {}
        for names, fn in (
                (("الى_قاموس", "to_dict"), to_dict),
                (("من_قاموس", "from_dict"), from_dict),
                (("الى_جيسون_صنف", "to_json_class"), to_json_class),
                (("من_جيسون_صنف", "from_json_class"), from_json_class),
                (("أخطاء_تحقق", "validation_errors"), errors_of),
                (("هل_صالح", "is_valid"), is_valid),
                (("تحقق_من", "validate"), validate_inst)):
            for name in names:
                serialization[name] = fn
        self.modules.setdefault("انعكاس", {}).update(reflection)
        self.modules.setdefault("تسلسل", {}).update(serialization)
        # مدمجة من غير استيراد (تأكد/نتيجة/انعكاس/تسلسل/مناطق زمنية):
        # تعريف المستخدم بنفس الاسم بيغلبها عادي
        for mod in ("انعكاس", "تسلسل", "نتيجة", "اختبار"):
            for name, fn in self.modules.get(mod, {}).items():
                self.globals.set(name, ("builtin", fn))
        for name in ("وقت_في_منطقة", "time_in_zone", "نسق_في_منطقة",
                     "format_in_zone", "حلل_تاريخ_في_منطقة",
                     "parse_date_in_zone", "منطقة_زمنية_الحالية",
                     "current_timezone", "مناطق_زمنية", "timezones",
                     "فرق_منطقة", "zone_offset", "الان_في_منطقة",
                     "now_in_zone"):
            fn = self.modules.get("وقت", {}).get(name)
            if fn is not None:
                self.globals.set(name, ("builtin", fn))
        self.builtin_params.update({
            "أعضاء_صنف": ["هدف"], "دوال_صنف": ["هدف"],
            "حقول_صنف": ["هدف"], "معلومات_صنف": ["هدف"],
            "هل_عنده_عضو": ["هدف", "اسم"], "احصل_عضو": ["نسخة", "اسم"],
            "عين_عضو": ["نسخة", "اسم", "قيمة"],
            "نادي_عضو": ["نسخة", "اسم", "قيم"],
            "الى_قاموس": ["قيمة"], "من_قاموس": ["صنف", "قاموس", "صارم"],
            "الى_جيسون_صنف": ["قيمة", "جميل"],
            "من_جيسون_صنف": ["صنف", "نص", "صارم"],
            "نتيجة_نجاح": ["قيمة"], "نتيجة_فشل": ["خطأ"],
            "تأكد": ["شرط", "رسالة"], "تأكد_يساوي": ["فعلي", "متوقع", "رسالة"],
            "اختبار": ["اسم", "دالة"]})


    # ---------- حدود معاملات النوع (1.0) ----------
    def _type_name_is_subtype(self, arg_hint, bound_hint):
        """هل اسم نوع arg يحقق حد bound؟ (صنف/واجهة/أساسي/اي)"""
        arg = self.resolve_type(arg_hint)
        bound = self.resolve_type(bound_hint)
        abase, _aa, _an = split_type(arg)
        bbase, _ba, _bn = split_type(bound)
        if bbase in ("اي", "أي", "عنصر", "any"):
            return True
        aliases = {"number": "رقم", "string": "نص", "bool": "منطقي",
                   "list": "قائمة", "dict": "قاموس", "range": "مدى",
                   "set": "طقم"}
        abase = aliases.get(abase, abase)
        bbase = aliases.get(bbase, bbase)
        if abase in ("اي", "أي", "عنصر", "any"):
            return False
        if abase == bbase:
            return True
        if abase in self.classes and bbase in self.classes:
            return self.classes[abase].is_subtype_of(self.classes[bbase])
        return False

    def _check_type_bounds(self, owner_name, type_params, bounds, bindings,
                           line):
        for param in type_params:
            bound = (bounds or {}).get(param)
            bound_arg = bindings.get(param)
            if bound and bound_arg and not self._type_name_is_subtype(
                    bound_arg, bound):
                raise SahlError(
                    f"معامل النوع «{param}» في «{owner_name}» لازم يرث "
                    f"«{bound}» بس جاله «{bound_arg}»", line)

    # ---------- ربط معاملات: موضعية/مسماة/افتراضية (1.0) ----------
    def _bind_arguments(self, owner_name, params, defaults, args, kwargs,
                        line, eval_default, variadic=None,
                        kwargs_param=None, keyword_only=()):
        """يرجع {اسم: قيمة}؛ eval_default(اسم، المربوط_لحد_دلوقتي).

        variadic: ...باقي بيجمع الزيادة الموضعية في قائمة (وممكن
        يتبعت مسمى بقائمة كاملة). keyword_only: معاملات مسماة بس
        (بعد * أو ...باقي) ماينفعش تتبعت موضعية. kwargs_param:
        **خيارات بيجمع أي مسماة زيادة في قاموس.
        """
        kwargs = kwargs or {}
        keyword_only = list(keyword_only or ())
        fixed = [p for p in params
                 if p != variadic and p != kwargs_param
                 and p not in keyword_only]
        if variadic and variadic in kwargs:
            if len(args) > len(fixed):
                raise SahlError(
                    f"المعامل «{variadic}» في «{owner_name}» اتبعت مرتين "
                    f"(قيم زيادة ومسمى)", line)
            if not isinstance(kwargs[variadic], list):
                raise SahlError(
                    f"معامل متغير العدد «{variadic}» في «{owner_name}» "
                    f"لما يتبعت مسمى لازم يكون قائمة", line)
        if not variadic and len(args) > len(fixed):
            extra = (f" — والمعاملات المسماة بس "
                     f"({'، '.join(keyword_only)}) لازم تتبعت بالاسم"
                     if keyword_only else "")
            raise SahlError(
                f"«{owner_name}» بياخد {len(fixed)} قيمة موضعية "
                f"({'، '.join(fixed) if fixed else 'ولا حاجة'})، "
                f"جاله {len(args)}{extra}", line)
        bound = {}
        for pname, value in zip(fixed, args):
            bound[pname] = value
        if variadic and variadic not in kwargs:
            bound[variadic] = list(args[len(fixed):])
        extra_kwargs = {}
        for kname, value in kwargs.items():
            if kname == kwargs_param or kname not in params:
                if kwargs_param:
                    extra_kwargs[kname] = value
                    continue
                raise SahlError(
                    f"«{owner_name}» مفيهوش معامل اسمه «{kname}» — "
                    f"المعاملات: {'، '.join(params) if params else 'ولا حاجة'}",
                    line)
            if kname in bound:
                raise SahlError(
                    f"المعامل «{kname}» في «{owner_name}» اتبعت مرتين "
                    f"(موضعي ومسمى)", line)
            bound[kname] = value
        if kwargs_param:
            bound[kwargs_param] = extra_kwargs
        for pname in params:
            if pname not in bound:
                if pname in (defaults or {}):
                    bound[pname] = eval_default(pname, bound)
                else:
                    hint = (f" (دي مسماة بس: {pname} = ...)"
                            if pname in keyword_only else
                            f" (ابعتها موضعية أو مسماة: {pname} = ...)")
                    raise SahlError(
                        f"«{owner_name}» ناقصه قيمة المعامل «{pname}»"
                        f"{hint}", line)
        return bound

    def _call_builtin(self, fn, args, line):
        """نداء مدمجة/مكتبة: أي خطأ بايثون يتحول لخطأ سهل عربي، مش كراش."""
        try:
            return fn(args, line)
        except (SahlError, SahlThrow, ReturnSignal, BreakSignal,
                ContinueSignal, RecursionError, KeyboardInterrupt):
            raise
        except (TypeError, ValueError, IndexError, KeyError,
                AttributeError, ZeroDivisionError, OverflowError) as exc:
            raise SahlError(f"قيمة مش مناسبة للدالة دي: {exc}", line)

    def _call_value(self, fn, args, line, kwargs=None):
        """ينادي أي قيمة قابلة للنداء (دالة/طريقة/مدمجة/صنف)."""
        fn_type = type(fn)
        if fn_type is SahlFunction:
            return self._call_function(fn, args, line, kwargs=kwargs)
        if fn_type is BoundMethod:
            return self._call_function(fn.fn, args, line, fn.instance,
                                       kwargs=kwargs)
        if fn_type is tuple and fn and fn[0] == "builtin":
            if kwargs:
                raise SahlError("الدالة المدمجة دي مابتاخدش معاملات مسماة", line)
            result = self._call_builtin(fn[1], args, line)
            if isinstance(result, tuple) and result and \
                    result[0] == "__sahl_call__":
                return self._call_value(result[1], result[2], result[3])
            return result
        if fn_type is SahlClass:
            return self._instantiate(fn, args, None, line, kwargs)
        if isinstance(fn, SahlEmitter):
            check_arity(args, 1, "ابث", line)
            return fn.emit(args[0], line)
        raise SahlError("ده مش دالة عشان تتنادى", line)

    # ---------- عمليات المجموعات (1.0) ----------
    def _as_items(self, receiver, line, name):
        if isinstance(receiver, SahlRange):
            return receiver.to_list(line)
        if isinstance(receiver, list):
            return list(receiver)
        if isinstance(receiver, str):
            return list(receiver)
        if isinstance(receiver, dict):
            return list(receiver.keys())
        if isinstance(receiver, SahlSet):
            return list(receiver.items)
        if isinstance(receiver, SahlGenerator):
            return self._drain_generator(receiver, line)
        raise SahlError(
            f"«{name}» بتشتغل على قائمة أو مدى أو نص أو طقم أو مولد، مش على "
            f"«{self.value_type_name(receiver)}»", line)

    def _sum_items(self, items, line, name="مجموع"):
        # المنطقي بيتحسب 1/0 زي المدمج وJava (موجة DD): الطريقة
        # كانت بترفضه والمدمج بيقبله، ومتوسط كانت بتقول «مجموع»
        total = 0
        for item in items:
            if not isinstance(item, (int, float)):
                raise SahlError(f"«{name}» بيجمع أرقام بس", line)
            total += item
        return total

    def collection_op(self, op, receiver, args, line, name="مجموعة"):
        # عدد قيم صارم: قيمة زايدة غلطة بتتقال، مش بتتبلع بصمت
        _arity = {"length": (0, 0), "keys": (0, 0), "values": (0, 0),
                  "upper": (0, 0), "lower": (0, 0), "trim": (0, 0),
                  "reversed": (0, 0), "distinct": (0, 0), "sum": (0, 0),
                  "avg": (0, 0), "first": (0, 0), "last": (0, 0),
                  "split": (0, 1), "join": (0, 1), "any": (0, 1),
                  "all": (0, 1), "count": (0, 1), "sorted": (0, 2),
                  "startsWith": (1, 1), "endsWith": (1, 1),
                  "contains": (1, 1), "replace": (2, 2),
                  "map": (1, 1), "filter": (1, 1), "forEach": (1, 1),
                  "reduce": (1, 2), "fold": (1, 2)}
        if op in _arity:
            lo, hi = _arity[op]
            if not lo <= len(args) <= hi:
                want = str(lo) if lo == hi else f"{lo} لـ {hi}"
                raise SahlError(
                    f"«{name}» بتاخد {want} قيمة، جالها {len(args)}", line)
        if isinstance(receiver, SahlAsyncGenerator):
            return self._async_collection_op(
                op, receiver, args, line, name)
        if op == "length":
            if isinstance(receiver, SahlGenerator):
                raise SahlError(
                    "المولد الكسول طوله مش معروف قبل ما يخلص — "
                    "حوله قائمة بـ قائمة(م) لو متأكد إنه بيخلص", line)
            if isinstance(receiver, (list, str, dict, SahlRange, SahlSet)):
                return len(receiver)
            raise SahlError(f"«طول» مابتشتغلش على «{self.value_type_name(receiver)}»",
                            line)
        if op == "keys":
            if not isinstance(receiver, dict):
                raise SahlError("«مفاتيح» بتشتغل على قاموس بس", line)
            return list(receiver.keys())
        if op == "values":
            if not isinstance(receiver, dict):
                raise SahlError("«قيم» بتشتغل على قاموس بس", line)
            return list(receiver.values())
        if op in ("upper", "lower", "trim", "split", "startsWith",
                  "endsWith", "replace"):
            if not isinstance(receiver, str):
                raise SahlError(f"«{name}» بتشتغل على نص بس", line)
            if op in ("upper", "lower"):
                # ß->SS وİ->i̇ بيوسعوا النص (موجة DL): السقف على
                # الناتج زي التجميع، والمدخل فوق السقف مرفوض قبلها
                if len(receiver) > _MAX_SEQUENCE:
                    raise SahlError(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)",
                        line)
                out = (receiver.upper() if op == "upper"
                       else receiver.lower())
                if len(out) > _MAX_SEQUENCE:
                    raise SahlError(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)",
                        line)
                return out
            if op == "trim":
                return receiver.strip()
            if op == "split":
                if not args:
                    return receiver.split()
                sep = to_text(args[0])
                if sep == "":
                    raise SahlError(
                        "«قسم» الفاصل ماينفعش يكون نص فاضي — "
                        "قسم() من غير فاصل بتقسم على المسافات", line)
                return receiver.split(sep)
            if not args:
                raise SahlError(f"«{name}» بتاخد قيمة تقارن/تستبدل بيها", line)
            if op == "startsWith":
                return receiver.startswith(to_text(args[0]))
            if op == "endsWith":
                return receiver.endswith(to_text(args[0]))
            if len(args) < 2:
                raise SahlError("«استبدل» بتاخد القديم والجديد", line)
            old, new = to_text(args[0]), to_text(args[1])
            # سقف 10 مليون قبل التخصيص (موجة CH): استبدل كان
            # بيوسع النص بلا حد وبيعدي سقف التجميع/التكرار
            hits = receiver.count(old) if old else len(receiver) + 1
            if len(receiver) + hits * (len(new) - len(old)) \
                    > _MAX_SEQUENCE:
                raise SahlError(
                    "النص الناتج كبير قوي (أكتر من 10 مليون حرف)",
                    line)
            return receiver.replace(old, new)
        if op == "contains":
            if not args:
                raise SahlError(f"«{name}» بتاخد قيمة تدور عليها", line)
            return self._contains(receiver, args[0], line)
        if isinstance(receiver, SahlGenerator) and op in (
                "map", "filter", "distinct", "first", "any", "all"):
            # عمليات كسولة/مبكرة الوقوف على مولد: حول/صفي/فريدة
            # بترجع مولد مشتق مايسحبش غير عند الطلب، واول/يوجد/
            # الكل بتقف بدري (مهم مع مولد لا نهائي)
            fn0 = args[0] if args else None
            if op in ("map", "filter") and not self._is_callable(fn0):
                raise SahlError(
                    f"«{name}» بتاخد دالة", line)
            if op == "first":
                done, value = receiver._resume("next", None, line)
                if done:
                    raise SahlError(
                        "المجموعة فاضية، مفيهاش أول عنصر", line)
                return value
            if op in ("any", "all"):
                if fn0 is not None and not self._is_callable(fn0):
                    raise SahlError(
                        f"«{name}» بتاخد دالة شرط اختيارية", line)
                while True:
                    done, item = receiver._resume("next", None, line)
                    if done:
                        return op == "all"
                    hit = truthy(item) if fn0 is None else truthy(
                        self._call_value(fn0, [item], line))
                    if op == "any" and hit:
                        return True
                    if op == "all" and not hit:
                        return False
            def transform(outer, receiver=receiver, op=op,
                          fn0=fn0, line=line):
                seen = []
                while True:
                    done, item = receiver._resume("next", None, line)
                    if done:
                        return
                    if op == "map":
                        outer.yield_value(
                            self._call_value(fn0, [item], line), line)
                    elif op == "filter":
                        if truthy(self._call_value(
                                fn0, [item], line)):
                            outer.yield_value(item, line)
                    else:  # distinct
                        if not any(self._values_equal(item, x)
                                   for x in seen):
                            seen.append(item)
                            outer.yield_value(item, line)
            return self._derived_generator(
                receiver, f"{name}({receiver.name})", transform, line)

        items = self._as_items(receiver, line, name)
        fn = args[0] if args else None
        if op == "map":
            if not self._is_callable(fn):
                raise SahlError("«حول» بتاخد دالة تحول كل عنصر", line)
            return [self._call_value(fn, [item], line) for item in items]
        if op == "filter":
            if not self._is_callable(fn):
                raise SahlError("«صفي» بتاخد دالة شرط", line)
            return [item for item in items
                    if truthy(self._call_value(fn, [item], line))]
        if op == "forEach":
            if not self._is_callable(fn):
                raise SahlError("«لكل» بتاخد دالة تتنفذ على كل عنصر", line)
            for index, item in enumerate(items):
                self._call_value(fn, [item], line)
            return receiver
        if op in ("reduce", "fold"):
            # اختزل(دالة) / اختزل(ابتدائية، دالة) / اختزل(دالة، ابتدائية)
            if len(args) == 1:
                func, acc, rest = args[0], None, items
                if not items:
                    raise SahlError(
                        "«اختزل» على مجموعة فاضية محتاجة قيمة ابتدائية", line)
                acc, rest = items[0], items[1:]
            elif len(args) >= 2:
                if self._is_callable(args[0]) and not self._is_callable(args[1]):
                    func, acc = args[0], args[1]
                else:
                    acc, func = args[0], args[1]
                rest = items
            else:
                raise SahlError("«اختزل» بتاخد دالة تجميع", line)
            if not self._is_callable(func):
                raise SahlError("«اختزل» بتاخد دالة تجميع", line)
            for item in rest:
                acc = self._call_value(func, [acc, item], line)
            return acc
        if op in ("any", "all", "count") and fn is not None and \
                not self._is_callable(fn):
            raise SahlError(f"«{name}» بتاخد دالة شرط اختيارية", line)
        if op == "any":
            if fn is None:
                return any(truthy(item) for item in items)
            return any(truthy(self._call_value(fn, [item], line))
                       for item in items)
        if op == "all":
            if fn is None:
                return all(truthy(item) for item in items)
            return all(truthy(self._call_value(fn, [item], line))
                       for item in items)
        if op == "count":
            if fn is None:
                return len(items)
            return sum(1 for item in items
                       if truthy(self._call_value(fn, [item], line)))
        if op == "sorted":
            # مرتبة() / مرتبة(مفتاح) / مرتبة(صح) تنازلي /
            # مرتبة(مفتاح، صح) تنازلي بالمفتاح (الترتيب العكسي للوسيطين
            # مقبول كمان). فاضي = مش مبعوت (من معاملات مسماة).
            reverse = None
            key_fn = None
            for arg in args:
                if arg is None:
                    continue
                if isinstance(arg, bool):
                    if reverse is not None:
                        raise SahlError(
                            "«مرتبة» بتاخد قيمة تنازلي واحدة بس: "
                            "مرتبة(مفتاح، صح)", line)
                    reverse = arg
                elif self._is_callable(arg):
                    if key_fn is not None:
                        raise SahlError(
                            "«مرتبة» بتاخد دالة مفتاح واحدة بس: "
                            "مرتبة(مفتاح، صح)", line)
                    key_fn = arg
                else:
                    raise SahlError(
                        "«مرتبة» بتاخد دالة مفتاح و/أو صح للتنازلي: "
                        "ق.مرتبة(دالة(ع) { رجع ع[1] }، صح)", line)
            reverse = bool(reverse)
            try:
                if key_fn is not None:
                    return sorted(
                        items, reverse=reverse,
                        key=lambda item: self._sort_key(
                            self._call_value(key_fn, [item], line)))
                return sorted(items, reverse=reverse,
                              key=self._sort_key)
            except TypeError:
                raise SahlError(
                    "«مرتبة» مش قادرة تقارن العناصر دي ببعضها", line)
        if op == "reversed":
            return list(reversed(items))
        if op == "distinct":
            out = []
            for item in items:
                if not any(self._values_equal(item, seen) for seen in out):
                    out.append(item)
            return out
        if op == "sum":
            return self._sum_items(items, line)
        if op == "avg":
            if not items:
                return 0
            return self._sum_items(items, line, "متوسط") / len(items)
        if op in ("first", "last"):
            if not items:
                raise SahlError(
                    f"المجموعة فاضية، مفيهاش {'أول' if op == 'first' else 'آخر'} عنصر",
                    line)
            return items[0] if op == "first" else items[-1]
        if op == "join":
            sep = to_text(args[0]) if args else ""
            parts = [self.fmt(item) for item in items]
            total = sum(len(p) for p in parts) + \
                len(sep) * max(0, len(parts) - 1)
            if total > _MAX_SEQUENCE:  # سقف وصل (موجة CH)
                raise SahlError(
                    "النص الناتج كبير قوي (أكتر من 10 مليون حرف)",
                    line)
            return sep.join(parts)
        raise SahlError(f"عملية مجموعة مش معروفة: {name}", line)

    @staticmethod
    def _sort_key(value):
        if isinstance(value, bool):
            return (2, 0, int(value))
        if isinstance(value, (int, float)):
            # NaN آخر الأرقام زي Double.compare في Java: مفتاح
            # بايثون الخام كان بيخلي [2, nan, 1] من غير فرز فعلي
            # لأن مقارنات NaN كلها غلط (موجة CC)
            if isinstance(value, float) and math.isnan(value):
                return (0, 1, 0)
            return (0, 0, value)
        return (1, 0, to_text(value))

    def _is_callable(self, value):
        return isinstance(value, (SahlFunction, BoundMethod, SahlClass)) or \
            (isinstance(value, tuple) and bool(value)
             and value[0] == "builtin")

    def _check_dict_key(self, key, line):
        """مفتاح قاموس صالح: نص/رقم/فاضي بس (موجة 35).

        المنطقي كان بيندمج مع 1/0 في المفسر (صح == 1 في بايثون)
        وبيفضل مفتاح منفصل في Java، والقائمة/القاموس/الطقم
        مفاتيحها بتختلف دلالتها بين المسارين — كلها مرفوضة
        صراحة في الاتنين بدل نتيجة مختلفة بصمت."""
        if isinstance(key, bool) or isinstance(
                key, (list, dict, SahlSet)):
            raise SahlError(
                "مفتاح القاموس لازم يكون نص أو رقم أو فاضي، "
                f"مش «{self.value_type_name(key)}» — المنطقي "
                "والقائمة والقاموس والطقم ماينفعوش مفاتيح",
                line)
        if isinstance(key, float) and math.isnan(key):
            # NaN != نفسه: في بايثون بيتلقى بنفس المرجع بس وفي
            # Java HashMap بيساوي نفسه — مرفوض في الاتنين (CC)
            raise SahlError(
                "مفتاح القاموس ماينفعش يكون nan لأنه مش بيساوي "
                "نفسه", line)
        return key

    def _contains(self, container, item, line):
        if isinstance(container, SahlAsyncGenerator):
            raise SahlError(
                "«في» مابتشتغلش على مولد غير متزامن — استخدم "
                "انتظر م.يوجد(دالة(س) { رجع س == قيمة }) أو كرر في",
                line)
        if isinstance(container, SahlGenerator):
            while True:
                done, value = container._resume("next", None, line)
                if done:
                    return False
                if self._values_equal(item, value):
                    return True
        if isinstance(container, SahlRange):
            return container.contains(item)
        if isinstance(container, SahlSet):
            return any(self._values_equal(item, x)
                       for x in container.items)
        if isinstance(container, list):
            return any(self._values_equal(item, x) for x in container)
        if isinstance(container, dict):
            self._check_dict_key(item, line)
            return item in container
        if isinstance(container, str):
            if not isinstance(item, str):
                raise SahlError("البحث «في» جوه نص بياخد نص", line)
            return item in container
        raise SahlError(
            f"«في» مابتشتغلش على «{self.value_type_name(container)}» — "
            f"بتشتغل على قائمة/مدى/قاموس/نص/طقم", line)

    # ---------- دوال الامتداد (1.0) ----------
    def _receiver_matches(self, receiver_type, value):
        base, _args, _nullable = split_type(self.resolve_type(receiver_type))
        if base in ("اي", "أي", "عنصر", "any"):
            return True
        aliases = {"number": "رقم", "string": "نص", "bool": "منطقي",
                   "list": "قائمة", "dict": "قاموس", "range": "مدى",
                   "set": "طقم"}
        base = aliases.get(base, base)
        if isinstance(value, SahlInstance):
            target = self.classes.get(base)
            return target is not None and value.cls.is_subtype_of(target)
        if isinstance(value, SahlRange) and base == "قائمة":
            return True
        return self.value_type_name(value) == base

    def _extension_for(self, value, name):
        for fn in self.extensions:
            if fn.name == name and self._receiver_matches(fn.receiver_type,
                                                         value):
                return fn
        return None

    def _detached(self, fn, line):
        """بعد/خلفية: خطأ الدالة بيطبع عربي زي SahlRT في APK،
        مش traceback بايثون خام على stderr (موجة EG)."""
        try:
            self._call_value(fn, [], line)
        except SahlThrow as thrown:
            print(f"خطأ: {self.fmt(thrown.value)}", file=self.out)
        except SahlCancelled:
            pass
        except Exception as exc:  # noqa: BLE001 — بيتعرض للمستخدم
            print(f"خطأ: {exc}", file=self.out)

    def _after(self, args, line):
        import threading
        if len(args) != 2:
            raise SahlError(
                "«بعد» بتاخد ثواني ودالة: بعد(2، دالة() { ... })", line)
        seconds, fn = args
        if not isinstance(seconds, (int, float)) \
                or isinstance(seconds, bool) \
                or not math.isfinite(seconds) \
                or seconds < 0 or seconds > 86_400:
            raise SahlError(
                "«بعد» بتاخد ثواني (رقم صفر أو أكتر، لحد يوم "
                "واحد 86400) ودالة", line)
        if not self._is_callable(fn):
            raise SahlError(
                "«بعد» بتاخد دالة تنفذها بعدين: "
                "بعد(2، دالة() { ... })", line)
        timer = threading.Timer(
            float(seconds), lambda: self._detached(fn, line))
        timer.daemon = True
        timer.start()
        return None

    def _background(self, args, line):
        import threading
        if len(args) != 1 or not self._is_callable(args[0]):
            raise SahlError(
                "«خلفية» بتاخد دالة: خلفية(دالة() { ... })", line)
        fn = args[0]
        thread = threading.Thread(
            target=lambda: self._detached(fn, line), daemon=True)
        thread.start()
        return None

    # ---------- تزامن منظم: نطاق/اطلق/الغاء/مهمة ----------
    def _current_task(self):
        return getattr(self._local, "current_task", None)

    def _check_cancelled(self, line=None):
        # إغلاق مولد مطلوب وهو شغال بيتحقن عند نقاط الفحص
        # (نام/انتظر/اطلق) فـ اخيرا تشتغل — مش جوه اخيرا نفسها
        gen = getattr(self._local, "generator", None)
        if gen is not None and gen.close_requested.is_set() and \
                not getattr(self._local, "finally_depth", 0):
            gen._closing = True
            raise _GeneratorClose()
        task = self._current_task()
        if task is not None and task.cancelled and \
                not getattr(self._local, "finally_depth", 0):
            raise SahlCancelled()

    def _launch_callable(self, thunk, name, line):
        self._tasks_launched = True
        self._check_cancelled(line)
        stack = getattr(self._local, "scope_stack", [])
        scope = stack[-1] if stack else None
        task = SahlTask(self, thunk, name or "مهمة", scope,
                        parent_scopes=stack)
        if scope is not None:
            scope.register(task)
        parent = self._current_task()
        if parent is not None and parent is not task:
            with parent._lock:
                parent.children.add(task)
            if parent.cancelled:
                task.cancel()
        return task.start()

    def _cancel_value(self, value, line):
        if isinstance(value, SahlTask):
            return value.cancel()
        if isinstance(value, SahlFuture):
            if value.task is not None:
                return value.task.cancel()
            return value.future.cancel()
        if isinstance(value, SahlChannel):
            return value.close()
        if isinstance(value, SahlAsyncGenerator):
            # الغاء مولد غير متزامن = اقفله (اخيرا تشتغل)
            value.close_async(line)
            return True
        raise SahlError(
            "«الغاء» بياخد مهمة (أو قناة/مولد غير متزامن يقفله)، مش «"
            + self.value_type_name(value) + "»", line)

    def _await_value(self, value, line):
        """انتظر: مهمة/مستقبل يستنى نتيجته؛ أي قيمة تانية ترجع زي ما هي."""
        if isinstance(value, SahlAsyncGenerator):
            raise SahlError(
                "«انتظر» مايستناش مولد غير متزامن نفسه — استنى "
                "خطوته: انتظر م.التالي() أو انتظر م.الى_قائمة()",
                line)
        if isinstance(value, SahlGenerator):
            # كان بيرجع المولد نفسه بصمت (موجة 35): المولد المتزامن
            # مش قابل للانتظار، اسحبه أو حوله قائمة
            raise SahlError(
                "«انتظر» مايستناش مولد متزامن نفسه — اسحبه "
                "بـ م.التالي() أو حوله بـ قائمة(م)، أو عرفه "
                "غير_متزامن دالة لو عايز خطوات قابلة للانتظار",
                line)
        if isinstance(value, SahlFuture) and value.task is not None:
            value = value.task
        if isinstance(value, SahlTask):
            waiter = self._current_task()
            while not value.done:
                # إغلاق المولد وهو منتظر: الغي المنتظر واقفل
                gen = getattr(self._local, "generator", None)
                if gen is not None and \
                        gen.close_requested.is_set() and \
                        not getattr(self._local, "finally_depth", 0):
                    value.cancel()
                    gen._closing = True
                    raise _GeneratorClose()
                if waiter is not None and waiter.cancelled and \
                        not getattr(self._local, "finally_depth", 0):
                    value.cancel()
                    raise SahlCancelled()
                time.sleep(0.002)
            exc = value.future.exception()
            if exc is None:
                return value.future.result()
            if isinstance(exc, SahlCancelled):
                self._check_cancelled(line)
                raise SahlError("المهمة اتلغت قبل ما تخلص", line)
            raise exc
        if isinstance(value, SahlFuture):
            gen = getattr(self._local, "generator", None)
            while not value.future.done():
                if gen is not None and \
                        gen.close_requested.is_set() and \
                        not getattr(self._local, "finally_depth", 0):
                    value.future.cancel()
                    gen._closing = True
                    raise _GeneratorClose()
                time.sleep(0.002)
            try:
                return value.future.result()
            except (SahlError, SahlThrow, SahlCancelled):
                raise
            except Exception as exc:
                raise SahlError(f"خطأ في الدالة غير المتزامنة: {exc}", line)
        return value

    def _wait_scope_children(self, scope, line):
        """يستنى كل أولاد النطاق؛ يرجع أول خطأ غير إلغاء (أو None)."""
        while True:
            with scope.lock:
                tasks = list(scope.tasks)
            if all(t.done for t in tasks):
                break
            # ولد فشل؟ الغي إخواته فوراً (تزامن منظم) وكمل انتظار
            if not scope.cancelled.is_set() and any(
                    t.done and t.future.exception() is not None
                    and not isinstance(t.future.exception(), SahlCancelled)
                    for t in tasks):
                scope.cancel_children()
            task = self._current_task()
            if task is not None and task.cancelled and \
                    not getattr(self._local, "finally_depth", 0):
                scope.cancel_children()
                # نستنى الأولاد يخلصوا فعلاً قبل ما نرمي الإلغاء
                for child in tasks:
                    if child.thread is not None:
                        child.thread.join()
                raise SahlCancelled()
            time.sleep(0.002)
        for child in tasks:
            exc = child.future.exception()
            if exc is not None and not isinstance(exc, SahlCancelled):
                return exc
        return None

    def _push_emitter(self, emitter):
        stack = getattr(self._local, "emitter_stack", None)
        if stack is None:
            stack = self._local.emitter_stack = []
        if emitter is None:
            if stack:
                stack.pop()
        else:
            stack.append(emitter)

    def _exec_scope(self, body, env, line, as_expr=False):
        """نطاق_متزامن: الجسم + كل اطلق جواه يخلصوا قبل ما نكمل.

        خطأ في ولد يلغي إخواته ويطلع بعد ما الكل يقف؛ رجع جوه
        النطاق (كجملة) بيستنى الأولاد وبعدين يرجع من الدالة.
        """
        scope = SahlScope(self._current_task())
        task = self._current_task()
        if task is not None:
            with task._lock:
                task.active_scopes.add(scope)
        stack = getattr(self._local, "scope_stack", None)
        if stack is None:
            stack = self._local.scope_stack = []
        stack.append(scope)
        result, pending = None, None
        try:
            try:
                self.exec_block(body, Env(env))
            except ReturnSignal as ret:
                if as_expr:
                    result = ret.value
                else:
                    pending = ret
            except BaseException as exc:  # خطأ/إلغاء/اقطع: الغي الأولاد
                scope.cancel_children()
                pending = exc
            child_error = self._wait_scope_children(scope, line)
            if child_error is not None and \
                    (pending is None or isinstance(pending, ReturnSignal)):
                pending = child_error
            if pending is not None:
                raise pending
            return result
        finally:
            stack.pop()
            if task is not None:
                with task._lock:
                    task.active_scopes.discard(scope)

    _arity = staticmethod(check_arity)

    def _guarded(self, thunk):
        """اقطع/كمل/رجع بره مكانهم أو تداخل عميق قوي = خطأ عربي، مش كراش."""
        try:
            return thunk()
        except BreakSignal:
            raise SahlError("«اقطع» بتتستخدم جوه حلقة بس (كرر/طالما)")
        except ContinueSignal:
            raise SahlError("«كمل» بتتستخدم جوه حلقة بس (كرر/طالما)")
        except ReturnSignal:
            raise SahlError("«رجع» بتتستخدم جوه دالة بس")
        except SahlThrow as thrown:
            raise SahlError(
                f"خطأ اترمى ومحدش مسكه بـ «حاول/امسك»: "
                f"{self.fmt(thrown.value)}")
        except RecursionError:
            raise SahlError(
                "التداخل عميق قوي (دوال بتنادي نفسها أو أقواس كتير) — "
                "قلل العمق أو ضيف حالة توقف")
        except SahlCancelled:
            raise SahlError("التنفيذ اتلغى (الغاء) قبل ما يخلص")

    def _bind_trace(self, program):
        bind = getattr(self.trace, "bind_program", None)
        if bind is not None:
            bind(program)

    def run(self, source, base_dir=None, filename=None):
        """ينفذ مصدر؛ استورد "ملف.sahl" بيتحل نسبي لـ base_dir (أو مجلد العمل)."""
        from .project import load_source_program

        def go():
            program = load_source_program(source, base_dir=base_dir,
                                          name=filename or "<source>")
            if getattr(program, "strict", False):
                from .semantic import check as semantic_check
                semantic_check(program.stmts, strict=True,
                               imported_stmts=program.imported_stmts)
            self._bind_trace(program)
            self.exec_block(program.stmts, self.globals)
        return self._guarded(go)

    def run_file(self, path):
        """ينفذ ملف .sahl أو مجلد مشروع (sahl.json) مع كل مستورداته."""
        from .project import load_program, resolve_target
        from .semantic import check as semantic_check

        def go():
            target = resolve_target(path)
            program = load_program(target.entry,
                                   project_mode=target.is_project)
            strict = bool(getattr(program, "strict", False)) or bool(
                target.config is not None
                and getattr(target.config, "strict_mode", False))
            if target.is_project or strict:
                semantic_check(program.stmts,
                               project_mode=target.is_project,
                               imported_stmts=program.imported_stmts,
                               strict=strict)
            if target.config is not None:
                self.theme = target.config.theme
                # ترجمات locales من sahl.json لترجمة()/بدل_اللغة
                self._i18n["config"] = getattr(
                    target.config, "locales", None)
            self._bind_trace(program)
            self.exec_block(program.stmts, self.globals)
        return self._guarded(go)

    def exec_block(self, stmts, env):
        for stmt in stmts:
            self.exec_stmt(stmt, env)

    def _resolve_class_ref(self, name, env, line, what):
        try:
            ref = env.get(name, line)
        except SahlError:
            ref = self.classes.get(name)
        if not isinstance(ref, SahlClass):
            raise SahlError(f"{what} «{name}» مش معرف — عرفه قبل الصنف ده", line)
        return ref

    def _define_class(self, stmt, env, outer=None):
        _, name, body, line = stmt[:4]
        extras = stmt_extras(stmt)
        kind = extras.get("kind", "class")
        parent = None
        if extras.get("parent"):
            parent = self._resolve_class_ref(extras["parent"], env, line, "الأب")
            if parent.kind in ("interface", "enum"):
                raise SahlError(
                    f"ماينفعش ترث من {'واجهة' if parent.kind == 'interface' else 'تعداد'} "
                    f"«{parent.name}» — الواجهة بتتنفذ بـ ينفذ", line)
            if parent.is_sealed and outer is not parent \
                    and name not in parent.permitted:
                raise SahlError(
                    f"الصنف «{parent.name}» مختوم — «{name}» مش من أبنائه "
                    f"المسموحين ({'، '.join(parent.permitted) or 'المتداخلين جواه بس'})",
                    line)
        interfaces = []
        for iname in extras.get("interfaces", []):
            iface = self._resolve_class_ref(iname, env, line, "الواجهة")
            if iface.kind != "interface":
                raise SahlError(f"«{iname}» مش واجهة عشان تتنفذ بـ ينفذ", line)
            if iface.is_sealed and outer is not iface \
                    and name not in iface.permitted:
                raise SahlError(
                    f"الواجهة «{iface.name}» مختومة — «{name}» مش من "
                    f"منفذيها المسموحين", line)
            interfaces.append(iface)
        fields, methods, constants, nested_stmts = [], {}, {}, []
        const_fields = set()
        static_fields, static_consts, static_types = {}, set(), {}
        seen_members = {}  # اسم -> وصف، لمنع تصادم مشترك/عادي
        field_annotations = {}
        for member in body:
            if member[0] in ("let", "fun"):
                mex0 = stmt_extras(member)
                if mex0.get("is_static"):
                    if member[1] in seen_members:
                        raise SahlError(
                            f"العضو «{member[1]}» معرف قبل كده في "
                            f"«{name}» ({seen_members[member[1]]}) — "
                            f"المشترك والعادي مايتشاركوش نفس الاسم", line)
                    seen_members[member[1]] = "مشترك"
                elif member[1] in seen_members and \
                        seen_members[member[1]] == "مشترك":
                    raise SahlError(
                        f"العضو «{member[1]}» معرف مشترك قبل كده في "
                        f"«{name}» — المشترك والعادي مايتشاركوش نفس "
                        f"الاسم", line)
                else:
                    seen_members.setdefault(member[1], "عادي")
            if member[0] == "let":
                if stmt_extras(member).get("is_static"):
                    value = (self.eval(member[2], env)
                             if member[2] is not None else None)
                    ftype = member[4] if len(member) > 4 else None
                    if ftype and value is not None:
                        self.check_value_type(
                            value, ftype, line, f"«{member[1]}»")
                    static_fields[member[1]] = value
                    if ftype:
                        static_types[member[1]] = ftype
                    if is_const_decl(member):
                        static_consts.add(member[1])
                elif kind == "interface":
                    constants[member[1]] = (self.eval(member[2], env)
                                            if member[2] is not None else None)
                else:
                    if parent is not None and parent.is_const_field(member[1]):
                        raise SahlError(
                            f"الحقل «{member[1]}» ثابت في الأب "
                            f"«{parent.name}» ماينفعش يتعاد تعريفه في "
                            f"«{name}»", line)
                    if is_const_decl(member):
                        const_fields.add(member[1])
                    mex = stmt_extras(member)
                    if mex.get("annotations"):
                        annots = self._eval_annotations(mex, env)
                        # قواعد @تحقق غلط بتترفض عند التعريف نفسه
                        validation_rules(annots, line)
                        field_annotations[member[1]] = annots
                    fields.append((member[1], member[2],
                                   member[4] if len(member) > 4 else None))
            elif member[0] == "fun":
                if stmt_extras(member).get("is_static") and \
                        member[1] in INIT_NAMES:
                    raise SahlError(
                        "«انشئ» مابتكونش مشتركة — البناء لكل نسخة، "
                        "والمصنع المشترك سمّيه اسم تاني زي «من_قيمة»",
                        line)
                if stmt_extras(member).get("is_static") and \
                        member[3] is None:
                    raise SahlError(
                        f"الدالة المشتركة «{member[1]}» لازم يبقى "
                        f"ليها جسم", line)
                if kind == "data" and member[1] in INIT_NAMES:
                    raise SahlError(
                        "صنف_بيانات بيتبني لوحده من حقوله — مفيهوش دالة انشئ", line)
                mex = dict(stmt_extras(member))
                mex["annotations"] = self._eval_annotations(mex, env)
                methods[member[1]] = SahlFunction(
                    member[1], member[2], member[3], env, mex)
            elif member[0] == "class":
                nested_stmts.append(member)
            else:
                raise SahlError(
                    "الصنف بيحتوي متغيرات ودوال وأصناف متداخلة بس", line)
        cls = SahlClass(name, fields, methods, env, extras, parent, interfaces)
        cls.field_annotations = field_annotations
        cls.constants = constants
        cls.const_fields = const_fields
        cls.static_fields = static_fields
        cls.static_consts = static_consts
        cls.static_types = static_types
        cls.annotations = self._eval_annotations(extras, env)
        if kind == "enum":
            seen = set()
            for ordinal, (mname, mvalue) in enumerate(extras.get("enum_members", [])):
                if mname in seen:
                    raise SahlError(f"عضو تعداد مكرر: «{mname}»", line)
                seen.add(mname)
                value = self.eval(mvalue, env) if mvalue is not None else ordinal
                cls.enum_members[mname] = SahlEnumValue(cls, mname, value, ordinal)
            if not cls.enum_members:
                raise SahlError(f"التعداد «{name}» فاضي — حط عضو واحد على الأقل", line)
        # فرض التجريد: صنف خرساني لازم ينفذ دوال الواجهات والمجرد
        if kind in ("class", "data") and not cls.is_abstract:
            missing = sorted(cls.required_methods())
            if missing:
                raise SahlError(
                    f"الصنف «{name}» ناقصه تنفيذ: {'، '.join(missing)} "
                    f"(من واجهة أو صنف مجرد)", line)
        if kind == "class" and not cls.is_abstract:
            for mname, fn in methods.items():
                if fn.is_abstract:
                    raise SahlError(
                        f"الدالة المجردة «{mname}» لازم الصنف «{name}» يبقى "
                        f"مجرد صنف أو الدالة يبقى ليها جسم", line)
        if outer is None:
            env.check_not_const(name, line)
        env.set(name, cls)
        self.classes[name] = cls
        for nested in nested_stmts:
            child = self._define_class(nested, env, outer=cls)
            cls.nested[child.name] = child
            if cls.is_sealed and child.name not in cls.permitted:
                cls.permitted.append(child.name)
        return cls

    def _values_equal(self, a, b, _seen=None):
        # مساواة عميقة بنفس دلالات السطحي: صح != 1 حتى جوه قائمة
        # أو قاموس ([1] == [صح] غلط زي صح == 1)، وأمان ضد قيم
        # بتشير لنفسها (زوج شفناه قبل كده = متساوي مؤقتاً)
        if isinstance(a, float) and a != a:
            return False
        if a is b:
            return True
        if isinstance(a, bool) != isinstance(b, bool):
            return False
        if isinstance(a, SahlEnumValue) or isinstance(b, SahlEnumValue):
            return False
        if isinstance(a, (list, dict, SahlSet)) or \
                isinstance(b, (list, dict, SahlSet)) or (
                isinstance(a, SahlInstance) and isinstance(b, SahlInstance)):
            if _seen is None:
                _seen = set()
            pair = (id(a), id(b))
            if pair in _seen:
                return True
            _seen = _seen | {pair}
            if isinstance(a, list) and isinstance(b, list):
                return len(a) == len(b) and all(
                    self._values_equal(x, y, _seen) for x, y in zip(a, b))
            if isinstance(a, SahlSet) and isinstance(b, SahlSet):
                return len(a.items) == len(b.items) and all(
                    any(self._values_equal(x, y, _seen) for y in b.items)
                    for x in a.items)
            if isinstance(a, dict) and isinstance(b, dict):
                if len(a) != len(b):
                    return False
                rest = list(b.items())
                for key, value in a.items():
                    for i, (bkey, bvalue) in enumerate(rest):
                        if self._values_equal(key, bkey, _seen) and \
                                self._values_equal(value, bvalue, _seen):
                            del rest[i]
                            break
                    else:
                        return False
                return True
            if isinstance(a, SahlInstance) and isinstance(b, SahlInstance):
                if a.cls.kind == "data" and a.cls is b.cls:
                    return a.fields.keys() == b.fields.keys() and all(
                        self._values_equal(a.fields[k], b.fields[k], _seen)
                        for k in a.fields)
                return False
            return False
        return a == b

    def _match_pattern(self, pattern, value):
        """يرجع {ربط: قيمة} لو النمط طابق، أو None."""
        kind = pattern[0]
        if kind == "wildcard":
            return {}
        if kind == "var":
            return {pattern[1]: value}
        if kind == "lit":
            return {} if self._values_equal(value, self.eval(pattern[1], self.globals)) else None
        if kind == "range":
            rng = SahlRange(pattern[1], pattern[2], pattern[3])
            return {} if rng.contains(value) else None
        if kind == "enum":
            if isinstance(value, SahlEnumValue) and value.cls.name == pattern[1] \
                    and value.member == pattern[2]:
                return {}
            return None
        if kind == "type":
            try:
                self.check_value_type(value, pattern[1], None)
            except SahlError:
                return None
            return {pattern[2]: value} if pattern[2] != "_" else {}
        if kind == "list":
            if not isinstance(value, list) or len(value) != len(pattern[1]):
                return None
            bindings = {}
            for sub, item in zip(pattern[1], value):
                got = self._match_pattern(sub, item)
                if got is None:
                    return None
                bindings.update(got)
            return bindings
        return None

    def _body_reusable(self, body):
        """الجسم مايعرفش متغيرات جديدة في النطاق ولا يلتقطه في
        إغلاق/مهمة — تنفيذه في نطاق الأب/نطاق معاد استخدامه نفس
        الدلالات بالضبط. النتيجة متخزنة على هوية قائمة الجسم."""
        cached = self._reuse_cache.get(id(body))
        if cached is not None and cached[0] is body:
            return cached[1]
        reusable = True
        stack = [body]
        while stack and reusable:
            node = stack.pop()
            node_type = type(node)
            if node_type is tuple:
                if node and type(node[0]) is str and \
                        node[0] in _NO_REUSE_KINDS:
                    reusable = False
                else:
                    stack.extend(node[1:])
            elif node_type is list:
                stack.extend(node)
            elif node_type is dict:
                stack.extend(node.values())
        if len(self._reuse_cache) < 4096:
            self._reuse_cache[id(body)] = (body, reusable)
        return reusable

    def _loop_scope(self, body, env):
        """نطاق حلقة يعاد استخدامه بين اللفات لو الجسم قابل لإعادة
        الاستخدام — ساعتها النطاق فاضي دايماً إلا متغير الحلقة.
        غير كده يرجع None والمتصل يعمل نطاق جديد كل لفة زي الأصلي."""
        return Env(env) if self._body_reusable(body) else None

    def _destructure_pairs(self, pattern_kind, targets, value, line,
                           rest_dict):
        """[(اسم, قيمة)] من تفكيك قائمة/قاموس بأخطاء عربية واضحة."""
        if pattern_kind == "dict":
            if not isinstance(value, dict):
                raise SahlError(
                    f"تفكيك القاموس محتاج قاموس، مش "
                    f"«{self.value_type_name(value)}»", line)
            pairs, used = [], set()
            for name, key, is_rest in targets:
                if is_rest:
                    pairs.append((name, {k: v for k, v in value.items()
                                         if k not in used}))
                else:
                    if key not in value:
                        raise SahlError(
                            f"مفيش مفتاح «{key}» في القاموس عشان يتفكك "
                            f"— المفاتيح: {'، '.join(to_text(k) for k in value) or 'ولا حاجة'}",
                            line)
                    used.add(key)
                    pairs.append((name, value[key]))
            return pairs
        items = self._spread_items(value, line) \
            if not isinstance(value, dict) else None
        if items is None:
            raise SahlError(
                "تفكيك القائمة ماينفعش على قاموس — استخدم "
                "متغير {مفتاح} = قاموس", line)
        fixed = [t for t in targets if not t[2]]
        has_rest = len(fixed) != len(targets)
        if has_rest and len(items) < len(fixed):
            raise SahlError(
                f"التفكيك محتاج {len(fixed)} عنصر على الأقل، "
                f"القائمة فيها {len(items)}", line)
        if not has_rest and len(items) != len(targets):
            raise SahlError(
                f"التفكيك محتاج {len(targets)} عنصر بالظبط، "
                f"القائمة فيها {len(items)} — ضيف ...باقي لو الزيادة "
                f"مقصودة أو _ للتخطي", line)
        pairs = []
        for i, (name, _key, is_rest) in enumerate(targets):
            if is_rest:
                pairs.append((name, list(items[i:])))
            else:
                pairs.append((name, items[i]))
        return pairs

    def _pattern_pairs(self, pattern, value, line, out):
        """يجمع (هدف، قيمة) من نمط تعيين متداخل (موجة M) بنفس
        فحوص/أخطاء _destructure_pairs، من غير أي تعيين فعلي."""
        _tag, pattern_kind, items, _line = pattern
        fake = [(str(i), key, is_rest)
                for i, (_t, key, is_rest) in enumerate(items)]
        values = dict(self._destructure_pairs(
            pattern_kind, fake, value, line, rest_dict=True))
        for i, (target, _key, _rest) in enumerate(items):
            item = values[str(i)]
            if target is not None and target[0] == "ptarget":
                self._pattern_pairs(target, item, line, out)
            else:
                out.append((target, item))

    def exec_stmt(self, stmt, env):
        if self.trace is not None:
            self.trace({"kind": "stmt", "stmt": stmt, "env": env,
                        "line": stmt_line(stmt), "interp": self})
        kind = stmt[0]
        # نقطة إلغاء تعاونية عند حدود كل جملة (اخيرا مستثناة) —
        # بس لو اتطلقت مهمة أصلاً في التشغيلة دي (موجة 19)
        if self._tasks_launched:
            try:
                _task = self._local.current_task
            except AttributeError:
                _task = self._local.current_task = None
            if _task is not None and _task.cancelled and \
                    not getattr(self._local, "finally_depth", 0):
                raise SahlCancelled()
        if kind == "scope":
            self._exec_scope(stmt[1], env, stmt[2])
            return
        if kind == "cancel":
            if stmt[1] is not None:
                self._cancel_value(self.eval(stmt[1], env), stmt[2])
                return
            stack = getattr(self._local, "scope_stack", [])
            if stack:
                stack[-1].cancel_children()
                raise SahlCancelled()
            task = self._current_task()
            if task is not None:
                task.cancel()
                raise SahlCancelled()
            raise SahlError(
                "«الغاء» من غير هدف لازم تكون جوه نطاق_متزامن أو مهمة شغالة",
                stmt[2])
        if kind == "if":
            _, cond, then, otherwise, _ = stmt
            if truthy(self.eval(cond, env)):
                # فرع من غير تعريفات/التقاط: تنفيذه في نفس النطاق
                # نفس الدلالات من غير Env جديد كل مرة (موجة 19)
                scope = env if self._body_reusable(then) else Env(env)
                for _stmt in then:
                    self.exec_stmt(_stmt, scope)
            elif otherwise:
                scope = env if self._body_reusable(otherwise) else Env(env)
                for _stmt in otherwise:
                    self.exec_stmt(_stmt, scope)
        elif kind == "return":
            raise ReturnSignal(self.eval(stmt[1], env) if stmt[1] is not None else None)
        elif kind == "assign":
            _, target, op, value, line = stmt
            if target[0] == "var":
                # مسار سريع: مشية واحدة على النطاقات تجيب المالك والثبات
                # وتلميح النوع. ثابت يترفض قبل تقييم اليمين (مفيش آثار
                # جانبية على الفاضي) زي الأصلي بالضبط، والقيمة الحالية
                # للتعيين المركب بتتقرا قبل اليمين (موجة DW: زي Java
                # المولدة SahlRT.add(cur, rhs) — يمين بيغير المتغير
                # نفسه مايغيرش أساس المركب).
                name = target[1]
                owner, hint = env, None
                while owner is not None:
                    if hint is None and owner.types is not None:
                        hint = owner.types.get(name)
                    if name in owner.vars:
                        break
                    owner = owner.parent
                if owner is not None:
                    if owner.consts is not None and name in owner.consts:
                        raise SahlError(
                            f"«{name}» ثابت ماينفعش يتغير — عرفه بـ «متغير» "
                            f"لو عايز تغير قيمته", line)
                    cur = None
                    if op != "=":
                        cur = owner.vars.get(name, _MISSING)
                        if cur is _MISSING:
                            cur = env.get(name, line)
                    val = self.eval(value, env)
                    if op != "=":
                        if (type(cur) is int or type(cur) is float) and \
                                (type(val) is int or type(val) is float) \
                                and not (op in ("+=", "-=", "*=",
                                                "//=", "%=") and (
                                    (type(cur) is int
                                     and cur.bit_length() > 1024)
                                    or (type(val) is int
                                        and val.bit_length() > 1024))):
                            # الضخم يروح _binop وسقف بتاته (CW)
                            if op == "+=":
                                val = cur + val
                            elif op == "-=":
                                val = cur - val
                            elif op == "*=":
                                val = cur * val
                            elif op == "%=" or op == "//=" or op == "/=":
                                if val == 0:
                                    raise SahlError("قسمة على صفر!", line)
                                if op == "%=":
                                    val = cur % val
                                elif op == "//=":
                                    val = cur // val
                                else:
                                    try:
                                        r = cur / val
                                    except OverflowError:
                                        r = self._binop("/", cur, val, line)
                                    val = (int(r) if type(r) is float
                                           and r.is_integer() else r)
                            else:
                                val = self._binop(op[:-1], cur, val, line)
                        elif op == "+=" and type(cur) is str and \
                                type(val) is str:
                            if len(cur) + len(val) > _MAX_SEQUENCE:
                                raise SahlError(
                                    "النص الناتج كبير قوي "
                                    "(أكتر من 10 مليون حرف)", line)
                            val = cur + val
                        else:
                            val = self._binop(op[:-1], cur, val, line)
                    if hint:
                        self.check_value_type(val, hint, line, f"«{name}»")
                    annots = (env.lookup_annots(name)
                              if self._annots_seen else None)
                    if annots:
                        validate_value(val, annots, name, line)
                    if owner.consts is not None and name in owner.consts:
                        raise SahlError(
                            f"«{name}» ثابت ماينفعش يتغير — عرفه بـ «متغير» "
                            f"لو عايز تغير قيمته", line)
                    owner.vars[name] = val
                    return
                # مش معرف: الطريق العادي تحت بيرمي نفس الخطأ بعد اليمين
            if target[0] in ("index", "safe_index"):
                # موجة DW: الهدف (كائن + مفتاح) بيتقيم مرة واحدة
                # بس وبترتيب Java المولدة SahlRT.set(obj, key, val):
                # كائن، مفتاح، قيمة حالية للمركب، وبعدين اليمين.
                # قبل كده اليمين الأول والهدف مرتين في المركب
                # (قراءة وكتابة) فدالة مفتاح بآثار جانبية كانت
                # بتتنادى مرتين وممكن تقرا عنصر وتكتب غيره.
                obj = self.eval(target[1], env)
                key = self.eval(target[2], env)
                if target[0] == "safe_index" and obj is None:
                    # تعيين آمن على فاضي: اليمين بيتقيم (زي Java)
                    # ومفيش كتابة؛ المركب على فاضي خطأ زي Java.
                    val = self.eval(value, env)
                    if op != "=":
                        self._binop(op[:-1], None, val, line)
                    return
                cur = (self._get_member(obj, key, line)
                       if op != "=" else None)
                val = self.eval(value, env)
                if op != "=":
                    val = self._binop(op[:-1], cur, val, line)
                self._assign_target(target, val, env, line,
                                    obj_key=(obj, key))
            elif target[0] == "var":
                val = self.eval(value, env)
                if op != "=":
                    cur = self.eval(target, env)
                    val = self._binop(op[:-1], cur, val, line)
                hint = env.lookup_type(target[1])
                if hint:
                    self.check_value_type(val, hint, line, f"«{target[1]}»")
                annots = (env.lookup_annots(target[1])
                          if self._annots_seen else None)
                if annots:
                    validate_value(val, annots, target[1], line)
                env.assign(target[1], val, line)
            else:
                raise SahlError("هدف تعيين مش مفهوم", line)
        elif kind == "expr":
            self.eval(stmt[1], env)
        elif kind == "let":
            _, name, value, line = stmt[:4]
            type_hint = stmt[4] if len(stmt) > 4 else None
            val = self.eval(value, env) if value is not None else None
            if type_hint and value is not None:
                self.check_value_type(val, type_hint, line, f"«{name}»")
                # استنتاج وسائط النوع من التلميح: متغير ب: صندوق<رقم> = صندوق(5)
                _base, targs, _n = split_type(self.resolve_type(type_hint))
                if targs and isinstance(val, SahlInstance) and not val.type_args:
                    val.type_args = targs
            extras = stmt[-1] if len(stmt) > 5 else None
            env.declare(name, val,
                        bool(extras and extras.get("const")), line)
            if type_hint:
                env.set_type(name, type_hint)
            annots = (self._eval_annotations(extras, env)
                      if extras and extras.get("annotations") else None)
            if annots:
                validate_value(val, annots, name, line)
                self._annots_seen = True
                if env.annots is None:
                    env.annots = {}
                env.annots[name] = annots
        elif kind == "let_multi":
            _, pattern_kind, targets, value_node, line = stmt[:5]
            value = self.eval(value_node, env)
            is_const = bool(stmt_extras(stmt).get("const"))
            pairs = self._destructure_pairs(
                pattern_kind, targets, value, line, rest_dict=True)
            for name, item in pairs:
                if name is not None:
                    env.declare(name, item, is_const, line)
        elif kind == "assign_multi":
            _, targets, value_nodes, line = stmt
            values = [self.eval(v, env) for v in value_nodes]
            if len(values) == 1 and len(targets) > 1:
                pattern = [(f"__{i}", None, False)
                           for i in range(len(targets))]
                values = [item for _n, item in self._destructure_pairs(
                    "list", pattern, values[0], line, rest_dict=False)]
            for target, item in zip(targets, values):
                self._assign_target(target, item, env, line)
        elif kind == "assign_chain":
            # موجة M: أ = ب = 5 — القيمة مرة واحدة، تعيين بالترتيب
            _, targets, value_node, line = stmt
            value = self.eval(value_node, env)
            for target in targets:
                self._assign_target(target, value, env, line)
        elif kind == "assign_pattern":
            # موجة M: [أ، [ب، ج]، ...باقي] = ق / {مفتاح: س} = د
            # كل القيم بتتجمع الأول (تبديل آمن) وبعدين تتعين.
            _, pattern, value_node, line = stmt
            pairs = []
            self._pattern_pairs(pattern, self.eval(value_node, env),
                                line, pairs)
            for target, item in pairs:
                if target is not None:
                    self._assign_target(target, item, env, line)
        elif kind == "for_range":
            _, name, start, end, step, body, line = stmt
            s, e = self.eval(start, env), self.eval(end, env)
            if not all(isinstance(v, (int, float)) and
                       not isinstance(v, bool) for v in (s, e)):
                raise SahlError(
                    "«كرر من ... الى ...» بتاخد أرقام بس، مش "
                    f"{self.fmt(s)} و {self.fmt(e)}", line)
            st = self.eval(step, env) if step is not None else (1 if e >= s else -1)
            if not isinstance(st, (int, float)) or isinstance(st, bool):
                raise SahlError("خطوة الحلقة لازم تكون رقم", line)
            if st == 0:
                raise SahlError("خطوة الحلقة ماينفعش تكون صفر", line)
            i = s
            exec_stmt = self.exec_stmt
            shared = self._loop_scope(body, env)
            while (i <= e if st > 0 else i >= e):
                scope = shared if shared is not None else Env(env)
                scope.vars[name] = i
                try:
                    for _stmt in body:
                        exec_stmt(_stmt, scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                i += st
        elif kind == "while":
            _, cond, body, _ = stmt
            shared = self._loop_scope(body, env)
            while truthy(self.eval(cond, env)):
                scope = shared if shared is not None else Env(env)
                try:
                    for _stmt in body:
                        self.exec_stmt(_stmt, scope)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif kind == "for_in":
            _, name, iterable, body, line = stmt
            items = self.eval(iterable, env)
            if isinstance(items, SahlRange):
                items = items.to_list(line)
            if isinstance(items, SahlFlow):
                items = items.to_list(
                    line, cancel_check=self._check_cancelled,
                    on_emit=self._push_emitter)
            if isinstance(items, SahlAsyncGenerator):
                # كرر في على مولد غير متزامن = async-for: كل خطوة
                # بتتنتظر، والخروج بدري بيقفل المولد (اخيرا تشتغل).
                # بيحجب الخيط الحالي لحد الخطوة الجاية — شغله جوه
                # مهمة/دالة غير متزامنة لو الواجهة ماينفعش تقف.
                shared = self._loop_scope(body, env)
                completed = False
                waiter = self._current_task()
                cancel_event = waiter.cancel_event \
                    if waiter is not None else None
                try:
                    while True:
                        done, value = items.resume_locked(
                            "next", None, line,
                            cancel_event=cancel_event)
                        if done:
                            completed = True
                            break
                        scope = shared if shared is not None else Env(env)
                        scope.vars[name] = value
                        try:
                            for _stmt in body:
                                self.exec_stmt(_stmt, scope)
                        except ContinueSignal:
                            continue
                        except BreakSignal:
                            break
                finally:
                    if not completed:
                        items.close_locked(line)
                return
            if isinstance(items, SahlGenerator):
                shared = self._loop_scope(body, env)
                completed = False
                try:
                    while True:
                        done, value = items._resume("next", None, line)
                        if done:
                            completed = True
                            break
                        scope = shared if shared is not None else Env(env)
                        scope.vars[name] = value
                        try:
                            for _stmt in body:
                                self.exec_stmt(_stmt, scope)
                        except ContinueSignal:
                            continue
                        except BreakSignal:
                            break
                finally:
                    if not completed:
                        # خروج بدري (اقطع/رجع/خطأ) بيقفل المولد
                        # فاخيرا بتاعته تشتغل ومايفضلش خيط واقف
                        items.close(line)
                return
            shared = self._loop_scope(body, env)
            if isinstance(items, SahlChannel):
                while True:
                    value = items._receive(
                        line, cancel_check=self._check_cancelled)
                    from .builtins import _CLOSED
                    if value is _CLOSED:
                        break
                    scope = shared if shared is not None else Env(env)
                    scope.vars[name] = value
                    try:
                        for _stmt in body:
                            self.exec_stmt(_stmt, scope)
                    except ContinueSignal:
                        continue
                    except BreakSignal:
                        break
                return
            if not isinstance(items, (list, str, dict, SahlSet)):
                raise SahlError(
                    "«كرر في» بتشتغل على قائمة أو مدى أو نص أو قاموس "
                    "أو طقم أو قناة أو تدفق أو مولد", line)
            # لقطة ثابتة: تعديل القائمة/القاموس جوه الحلقة مايغيرش
            # اللفات (قبل كده ضيف جوه الحلقة = حلقة لا نهائية، وفي
            # Java كان ConcurrentModification) — نفس دلالة Java.
            snapshot = list(items.keys()) if isinstance(items, dict) \
                else list(items.items) if isinstance(items, SahlSet) \
                else list(items)
            for item in snapshot:
                scope = shared if shared is not None else Env(env)
                scope.vars[name] = item
                try:
                    for _stmt in body:
                        self.exec_stmt(_stmt, scope)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif kind == "print":
            print(" ".join(self.fmt(self.eval(a, env)) for a in stmt[1]), file=self.out)
        elif kind == "break":
            raise BreakSignal()
        elif kind == "continue":
            raise ContinueSignal()
        elif kind == "fun":
            _, name, params, body = stmt[:4]
            extras = dict(stmt_extras(stmt))
            extras["annotations"] = self._eval_annotations(extras, env)
            fn = SahlFunction(name, params, body, env, extras)
            if fn.receiver_type:
                for other in self.extensions:
                    if other.name == name and \
                            other.receiver_type == fn.receiver_type:
                        raise SahlError(
                            f"دالة الامتداد «{fn.receiver_type}.{name}» "
                            f"معرفة قبل كده", stmt[4])
                self.extensions.append(fn)
            else:
                env.check_not_const(name, stmt[4])
                env.set(name, fn)
        elif kind == "try":
            _, body, catch_name, catch_body, finally_body, _ = stmt
            try:
                try:
                    self.exec_block(body, Env(env))
                except (SahlThrow, _GeneratorThrow) as thrown:
                    if catch_body is None:
                        raise
                    scope = Env(env)
                    if catch_name:
                        scope.set(catch_name, thrown.value)
                    self.exec_block(catch_body, scope)
                except SahlError as err:
                    if catch_body is None:
                        raise
                    scope = Env(env)
                    if catch_name:
                        scope.set(catch_name, str(err))
                    self.exec_block(catch_body, scope)
            finally:
                if finally_body:
                    self._local.finally_depth = \
                        getattr(self._local, "finally_depth", 0) + 1
                    try:
                        self.exec_block(finally_body, Env(env))
                    finally:
                        self._local.finally_depth -= 1
        elif kind == "match":
            subject = self.eval(stmt[1], env)
            for patterns, guard, body in stmt[2]:
                bindings = None
                for pattern in patterns:
                    bindings = self._match_pattern(pattern, subject)
                    if bindings is not None:
                        break
                if bindings is None:
                    continue
                scope = Env(env)
                for bname, bvalue in bindings.items():
                    scope.set(bname, bvalue)
                if guard is not None and not truthy(self.eval(guard, scope)):
                    continue
                self.exec_block(body, scope)
                break
        elif kind == "class":
            self._define_class(stmt, env)
        elif kind == "throw":
            raise SahlThrow(self.eval(stmt[1], env))
        elif kind == "import":
            mod = canonical_module(stmt[1])
            if mod not in self.modules:
                raise SahlError(
                    f"مفيش مكتبة اسمها «{stmt[1]}» — المكتبات المتاحة: "
                    f"{'، '.join(STDLIB_MODULES)}، "
                    f"أو ملف: استورد \"screens/home.sahl\"", stmt[2])
            for fname, fn in self.modules[mod].items():
                self.globals.check_not_const(fname, stmt[2])
                self.globals.set(fname, ("builtin", fn))
            if mod == "رياضيات":
                self.globals.check_not_const("باي", stmt[2])
                self.globals.set("باي", math.pi)
                self.globals.check_not_const("أويلر", stmt[2])
                self.globals.set("أويلر", math.e)
        elif kind == "type_alias":
            _, name, target, line = stmt
            if name in self.type_aliases or name in self.classes:
                raise SahlError(f"اسم النوع «{name}» معرف قبل كده", line)
            self.type_aliases[name] = target
        elif kind == "app":
            self.exec_block(stmt[2], env)
        elif kind in ("card", "row", "column"):
            self.exec_block(stmt[1], Env(env))
        elif kind in ("glass", "gradientcard", "liquidglass"):
            # موجة 13: مواصفة اختيارية بتتقيّم وتتحقق (الرسم في APK)
            if stmt[1] is not None:
                from .wave13_design import validate_design_spec
                validate_design_spec(
                    self.eval(stmt[1], env),
                    "gradient" if kind == "gradientcard" else "glass",
                    stmt[3])
            if kind == "liquidglass":
                print("[زجاج سائل]", file=self.out)
            self.exec_block(stmt[2], Env(env))
        elif kind in ("grid", "absolute"):
            # موجة 1.1: كتلة شبكة/مطلق — المفسر بينفذ الأبناء
            # وبيطبع علامة بالمعامل (التخطيط الحقيقي في الـAPK)
            label = "شبكة" if kind == "grid" else "مطلق"
            arg = self.eval(stmt[1], env) if stmt[1] is not None else (
                2 if kind == "grid" else 220)
            print(f"[{label}: {to_text(arg)}]", file=self.out)
            self.exec_block(stmt[3], Env(env))
        elif kind == "group":
            if stmt[1] is not None:
                print(f"[مجموعة: {to_text(self.eval(stmt[1], env))}]", file=self.out)
            self.exec_block(stmt[2], Env(env))
        elif kind in ("heading", "subtitle"):
            print(to_text(self.eval(stmt[1], env)), file=self.out)
        elif kind == "button":
            print(f"[زر: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind in ("spacer", "lottie", "permission"):
            pass
        elif kind == "theme":
            self.theme = self.eval(stmt[1], env) if stmt[1][0] != "dict" else {
                self.eval(k, env): self.eval(v, env) for k, v in stmt[1][1]}
            self._dark_mode = self._theme_is_dark(self.theme)
        elif kind == "animate":
            self.exec_block(stmt[2], Env(env))
        elif kind == "page":
            name = to_text(self.eval(stmt[1], env))
            if name not in self._nav_pages:
                self._nav_pages.append(name)
            if self.current_page is None:
                self.current_page = name  # أول صفحة هي الحالية (زي أندرويد)
            print(f"[صفحة: {name}]", file=self.out)
            self.exec_block(stmt[3], Env(env))
        elif kind == "navigate":
            self._nav_go(to_text(self.eval(stmt[1], env)))
        elif kind == "back":
            self._nav_back()
        elif kind in ("bottomnav", "tabs"):
            labels = [to_text(self.eval(s[1], env)) for s in stmt[1]
                      if s[0] == "navitem"]
            label = "شريط تنقل" if kind == "bottomnav" else "تبويبات"
            print(f"[{label}: {' | '.join(labels)}]", file=self.out)
        elif kind == "navitem":
            pass
        elif kind == "drawer":
            print("[درج]", file=self.out)
            self.exec_block(stmt[1], Env(env))
        elif kind in ("dialog", "confirm"):
            label = "حوار" if kind == "dialog" else "تأكيد"
            print(f"[{label}: {to_text(self.eval(stmt[1], env))}] "
                  f"{to_text(self.eval(stmt[2], env))}", file=self.out)
            for b in stmt[3]:
                if b[0] == "button":
                    print(f"[زر: {to_text(self.eval(b[1], env))}]", file=self.out)
                else:
                    self.exec_stmt(b, env)
        elif kind == "sheet":
            print(f"[شيت: {to_text(self.eval(stmt[1], env))}]", file=self.out)
            self.exec_block(stmt[2], Env(env))
        elif kind == "toast":
            print(f"[تنبيه: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "listview":
            self.exec_block(stmt[1], Env(env))
        elif kind == "listitem":
            print(f"[عنصر: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "search":
            print(f"[بحث: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "avatar":
            sub = f" — {to_text(self.eval(stmt[2], env))}" if stmt[2] is not None else ""
            print(f"[بروفايل: {to_text(self.eval(stmt[1], env))}{sub}]", file=self.out)
        elif kind == "chip":
            print(f"[شريحة: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        elif kind == "divider":
            print("---", file=self.out)
        elif kind == "badge":
            print(f"[شارة: {to_text(self.eval(stmt[1], env))}]", file=self.out)
        else:
            raise SahlError(f"جملة مش معروفة: {kind}")

    @staticmethod
    def _check_const_field(instance, key, line):
        if isinstance(key, str) and instance.cls.is_const_field(key):
            raise SahlError(
                f"الحقل «{key}» ثابت في «{instance.cls.name}» "
                f"ماينفعش يتغير — عرفه بـ «متغير» لو عايز تغيره", line)

    def _get_member(self, obj, key, line):
        """وصول لعضو/عنصر: حقل، دالة، عملية مجموعة، امتداد، متداخل..."""
        if obj is None:
            raise SahlError(
                f"مش قادر أوصل لـ «{key}» على قيمة فاضية — "
                f"استخدم ?. أو ?: لو ممكن تبقى فاضية", line)
        if isinstance(obj, SuperProxy):
            if obj.start_class is not None:
                found = obj.start_class.lookup_static_field(key)
                if found is not None:
                    return found[1]
                fn = obj.start_class.lookup_method(key)
                if fn is not None:
                    return BoundMethod(
                        None if fn.is_static else obj.instance, fn)
            for iface in obj.interfaces:
                fn = iface.methods.get(key)
                if fn is not None and not fn.is_abstract:
                    return BoundMethod(obj.instance, fn)
            if key in obj.instance.fields:
                return obj.instance.fields[key]
            raise SahlError(f"الأب مفيهوش «{key}»", line)
        if isinstance(obj, (SahlTask, SahlFuture)) and isinstance(key, str):
            task = obj if isinstance(obj, SahlTask) else obj.task
            if key in ("انتظر", "wait", "await", "نتيجة"):
                def _wait(a, line, o=obj):
                    check_arity(a, 0, "انتظر", line)
                    return self._await_value(o, line)
                return ("builtin", _wait)
            if key in ("الغ", "الغاء", "إلغاء", "cancel"):
                def _cancel(a, line, o=obj):
                    check_arity(a, 0, "الغ", line)
                    return self._cancel_value(o, line)
                return ("builtin", _cancel)
            if key in ("منتهية", "انتهت", "done", "isDone"):
                return task.done if task else obj.future.done()
            if key in ("ملغاة", "isCancelled"):
                return bool(task and task.cancelled)
            raise SahlError(
                f"المهمة مفيهاش «{key}»"
                + did_you_mean(key, ["انتظر", "الغ", "منتهية", "ملغاة"]), line)
        if isinstance(obj, SahlChannel) and isinstance(key, str):
            if key in ("ابعت", "ارسال", "أرسل", "send"):
                def _send(a, line, ch=obj):
                    check_arity(a, 1, "ابعت", line)
                    return ch.send(a[0], line,
                                   cancel_check=self._check_cancelled)
                return ("builtin", _send)
            if key in ("استقبل", "receive"):
                def _receive(a, line, ch=obj):
                    check_arity(a, 0, "استقبل", line)
                    return ch.receive(
                        line, cancel_check=self._check_cancelled)
                return ("builtin", _receive)
            if key in ("حاول_ابعت", "trySend"):
                def _try_send(a, line, ch=obj):
                    check_arity(a, 1, "حاول_ابعت", line)
                    return ch.try_send(a[0], line)
                return ("builtin", _try_send)
            if key in ("حاول_استقبل", "tryReceive"):
                def _try_receive(a, line, ch=obj):
                    check_arity(a, 0, "حاول_استقبل", line)
                    return ch.try_receive(line)
                return ("builtin", _try_receive)
            if key in ("اقفل", "اغلق", "أغلق", "close"):
                def _close(a, line, ch=obj):
                    check_arity(a, 0, "اقفل", line)
                    return ch.close()
                return ("builtin", _close)
            if key in ("مقفولة", "closed", "isClosed"):
                return obj.closed
            if key in ("طول", "حجم", "length", "size"):
                return len(obj)
            if key in ("سعة", "capacity"):
                return obj.capacity
            raise SahlError(
                f"القناة مفيهاش «{key}»" + did_you_mean(
                    key, ["ابعت", "استقبل", "اقفل", "مقفولة", "طول"]), line)
        if isinstance(obj, SahlAsyncGenerator) and isinstance(key, str):
            agen = obj
            if key in ("منتهي", "منتهية", "خلص", "done", "finished"):
                return agen.finished
            if key in ("بدأ", "بدا", "started"):
                return agen.started
            if key in ("نتيجة", "result"):
                return agen.return_value
            if key in ("اسم", "name"):
                return agen.name
            if key in ("حالة", "state"):
                return {"new": "جديد", "suspended": "واقف",
                        "running": "شغال",
                        "finished": "خلص"}[agen.state]
            if key in ("طول", "length", "size"):
                raise SahlError(
                    "المولد غير المتزامن طوله مش معروف قبل ما "
                    "يخلص — اسحب بـ انتظر م.التالي() أو حوله "
                    "قائمة بـ انتظر م.الى_قائمة() لو متأكد إنه "
                    "بيخلص", line)
            def _agen_method(a, ln, k=key, g=agen):
                if k in ("التالي", "next"):
                    if len(a) > 1:
                        raise SahlError(
                            "«التالي» بتاخد بديل اختياري واحد بس", ln)
                    return g.next_async(
                        ln, a[0] if a else _MISSING)
                if k in ("خطوة", "step"):
                    check_arity(a, 0, k, ln)
                    return g.step_async(ln)
                if k in ("ارسل", "أرسل", "ابعت", "send"):
                    if not 1 <= len(a) <= 2:
                        raise SahlError(
                            "«ارسل» بتاخد قيمة وبديل اختياري", ln)
                    return g.send_async(
                        a[0], ln, a[1] if len(a) > 1 else _MISSING)
                if k in ("ارمي_في", "ارمي", "throw"):
                    check_arity(a, 1, k, ln)
                    return g.throw_async(a[0], ln)
                if k in ("اقفل", "اغلق", "أغلق", "close"):
                    check_arity(a, 0, k, ln)
                    return g.close_async(ln)
                if k in ("الى_قائمة", "اجمع_قائمة", "قائمة",
                         "to_list", "toList"):
                    check_arity(a, 0, k, ln)
                    return g.drain_async(ln)
                if k in ("اجمع", "collect"):
                    check_arity(a, 1, k, ln)
                    return self._async_collect(g, a[0], ln)
                if k in ("خد", "خذ", "take", "اسقط", "تخطى", "drop"):
                    check_arity(a, 1, k, ln)
                    return self._async_take_drop(g, k, a[0], ln)
                if k in COLLECTION_METHODS:
                    return self.collection_op(
                        COLLECTION_METHODS[k], g, a, ln, k)
                raise SahlError(
                    f"المولد غير المتزامن مفيهوش «{k}»"
                    + did_you_mean(
                        k, ["التالي", "خطوة", "ارسل", "ارمي_في",
                            "اقفل", "الى_قائمة", "حول", "صفي",
                            "خد", "اسقط", "منتهي", "نتيجة"]), ln)
            return ("builtin", _agen_method)
        if isinstance(obj, SahlGenerator) and isinstance(key, str):
            gen = obj
            if key in ("منتهي", "منتهية", "خلص", "done", "finished"):
                return gen.finished
            if key in ("بدأ", "بدا", "started"):
                return gen.started
            if key in ("نتيجة", "result"):
                return gen.return_value
            if key in ("اسم", "name"):
                return gen.name
            if key in ("حالة", "state"):
                return {"new": "جديد", "suspended": "واقف",
                        "running": "شغال",
                        "finished": "خلص"}[gen.state]
            if key in ("طول", "length", "size"):
                raise SahlError(
                    "المولد الكسول طوله مش معروف قبل ما يخلص — "
                    "اسحب بـ التالي/خطوة أو حوله قائمة بـ قائمة(م) "
                    "لو متأكد إنه بيخلص", line)
            def _gen_method(a, ln, k=key, g=gen):
                if k in ("التالي", "next"):
                    if len(a) > 1:
                        raise SahlError(
                            "«التالي» بتاخد بديل اختياري واحد بس", ln)
                    return g.next_value(
                        ln, a[0] if a else _MISSING)
                if k in ("خطوة", "step"):
                    check_arity(a, 0, k, ln)
                    return g.step(ln)
                if k in ("ارسل", "أرسل", "ابعت", "send"):
                    if not 1 <= len(a) <= 2:
                        raise SahlError(
                            "«ارسل» بتاخد قيمة وبديل اختياري", ln)
                    return g.send_value(
                        a[0], ln, a[1] if len(a) > 1 else _MISSING)
                if k in ("ارمي_في", "ارمي", "throw"):
                    check_arity(a, 1, k, ln)
                    return g.throw_value(a[0], ln)
                if k in ("اقفل", "اغلق", "أغلق", "close"):
                    check_arity(a, 0, k, ln)
                    return g.close(ln)
                if k in ("الى_قائمة", "اجمع_قائمة", "قائمة",
                         "to_list", "toList"):
                    check_arity(a, 0, k, ln)
                    return self._drain_generator(g, ln)
                if k in ("اجمع", "collect"):
                    check_arity(a, 1, k, ln)
                    count = 0
                    while True:
                        done, item = g._resume("next", None, ln)
                        if done:
                            return count
                        count += 1
                        self._call_value(a[0], [item], ln)
                if k in ("خد", "خذ", "take", "اسقط", "تخطى", "drop"):
                    check_arity(a, 1, k, ln)
                    n = a[0]
                    if not isinstance(n, (int, float)) or \
                            isinstance(n, bool) or n < 0 or \
                            (isinstance(n, float)
                             and not n.is_integer()):
                        raise SahlError(
                            f"«{k}» بتاخد عدد صحيح صفر أو أكتر", ln)
                    n = int(n)
                    take = k in ("خد", "خذ", "take")
                    def transform(outer, g=g, n=n, take=take, ln=ln):
                        skipped = 0
                        taken = 0
                        while True:
                            if take and taken >= n:
                                return
                            done, item = g._resume("next", None, ln)
                            if done:
                                return
                            if not take and skipped < n:
                                skipped += 1
                                continue
                            taken += 1
                            outer.yield_value(item, ln)
                    return self._derived_generator(
                        g, f"{k}({g.name})", transform, ln)
                if k in COLLECTION_METHODS:
                    return self.collection_op(
                        COLLECTION_METHODS[k], g, a, ln, k)
                raise SahlError(
                    f"المولد مفيهوش «{k}»" + did_you_mean(
                        k, ["التالي", "خطوة", "ارسل", "ارمي_في",
                            "اقفل", "الى_قائمة", "حول", "صفي",
                            "خد", "اسقط", "منتهي", "نتيجة"]), ln)
            return ("builtin", _gen_method)

        if isinstance(obj, SahlFlow) and isinstance(key, str):
            if key in ("اجمع", "collect"):
                def _collect(a, line, fl=obj):
                    check_arity(a, 1, "اجمع", line)
                    return fl.collect(
                        a[0], line, cancel_check=self._check_cancelled,
                        on_emit=self._push_emitter)
                return ("builtin", _collect)
            if key in ("اجمع_قائمة", "toList", "قائمة"):
                def _to_list(a, line, fl=obj):
                    check_arity(a, 0, "اجمع_قائمة", line)
                    return fl.to_list(
                        line, cancel_check=self._check_cancelled,
                        on_emit=self._push_emitter)
                return ("builtin", _to_list)
            if key in ("حول", "map", "صفي", "filter"):
                def _derive(a, line, fl=obj, k=key):
                    check_arity(a, 1, k, line)
                    if not self._is_callable(a[0]):
                        raise SahlError(
                            f"«{k}» على تدفق بتاخد دالة، جالها "
                            f"«{self.value_type_name(a[0])}»", line)
                    return fl.map(a[0]) if k in ("حول", "map") \
                        else fl.filter(a[0])
                return ("builtin", _derive)
            raise SahlError(
                f"التدفق مفيهوش «{key}»" + did_you_mean(
                    key, ["اجمع", "اجمع_قائمة", "حول", "صفي"]), line)
        if isinstance(obj, SahlEmitter) and isinstance(key, str):
            if key in ("ابث", "emit", "ابعت", "ارسال"):
                def _emit(a, line, em=obj):
                    check_arity(a, 1, "ابث", line)
                    return em.emit(a[0], line)
                return ("builtin", _emit)
            raise SahlError(f"الباث مفيهوش «{key}» — استخدم ابث(قيمة)", line)
        if isinstance(obj, SahlClass):
            if key in obj.nested:
                return obj.nested[key]
            if obj.kind == "enum":
                if key in obj.enum_members:
                    return obj.enum_members[key]
                if key in ("كل_القيم", "values"):
                    members = list(obj.enum_members.values())
                    return ("builtin", lambda a, line, m=members: list(m))
                if key in ("من_اسم", "valueOf"):
                    def _from_name(a, line, cls=obj):
                        check_arity(a, 1, "من_اسم", line)
                        if a[0] not in cls.enum_members:
                            raise SahlError(
                                f"التعداد «{cls.name}» مفيهوش عضو «{a[0]}»", line)
                        return cls.enum_members[a[0]]
                    return ("builtin", _from_name)
            if key in obj.constants:
                return obj.constants[key]
            found = obj.lookup_static_field(key)
            if found is not None:
                return found[1]
            fn = obj.lookup_static_method(key)
            if fn is not None:
                return BoundMethod(None, fn)
            if obj.lookup_method(key) is not None or \
                    any(key == f[0] for f in obj.all_fields()):
                raise SahlError(
                    f"«{key}» عضو عادي في «{obj.name}» محتاج نسخة — "
                    f"ابني نسخة الأول أو عرّفه مشترك", line)
            raise SahlError(
                f"الصنف «{obj.name}» مفيهوش «{key}»" + did_you_mean(
                    key, list(obj.nested) + list(obj.enum_members)
                    + list(obj.constants) + obj.static_member_names()),
                line)
        if isinstance(obj, SahlInstance):
            if key in obj.fields:
                return obj.fields[key]
            found = obj.cls.lookup_static_field(key)
            if found is not None:
                return found[1]
            fn = obj.cls.lookup_method(key)
            if fn is not None:
                return BoundMethod(None if fn.is_static else obj, fn)
            if key in ("الى_قاموس", "to_dict"):
                return ("builtin", lambda a, line, inst=obj:
                        self._to_dict_value(inst, line))
            if key in ("الى_جيسون", "to_json"):
                return ("builtin", lambda a, line, inst=obj:
                        self._instance_to_json(inst, a, line))
            if obj.cls.kind == "data" and key in ("انسخ", "copy"):
                def _copy(a, line, inst=obj):
                    overrides = a[0] if a else {}
                    if not isinstance(overrides, dict):
                        raise SahlError("انسخ بتاخد قاموس تعديلات أو ولا حاجة", line)
                    clone = SahlInstance(inst.cls, inst.type_args)
                    clone.fields = dict(inst.fields)
                    for k, v in overrides.items():
                        if k not in clone.fields:
                            raise SahlError(f"مفيش حقل «{k}» في «{inst.cls.name}»", line)
                        for fname, _d, ftype, _o in inst.cls.all_fields():
                            if fname == k and ftype:
                                self.check_value_type(
                                    v, ftype, line, f"«{k}»",
                                    self.class_bindings(inst.cls,
                                                        inst.type_args))
                        self._validate_field(clone, k, v, line)
                        clone.fields[k] = v
                    return clone
                return ("builtin", _copy)
            for iface in obj.cls.all_interfaces():
                if key in iface.constants:
                    return iface.constants[key]
            ext = self._extension_for(obj, key) if isinstance(key, str) else None
            if ext is not None:
                if ext.extension_property:
                    return self._call_function(ext, [], line, obj)
                return BoundMethod(obj, ext)
            raise SahlError(
                f"الصنف «{obj.cls.name}» مفيهوش «{key}»" + did_you_mean(
                    key, list(obj.fields) + obj.cls.static_member_names()
                    + [m for cls in [obj.cls] + obj.cls.ancestors()
                       for m in cls.methods]), line)
        if isinstance(obj, SahlSet) and isinstance(key, str):
            set_ops = {
                "ضيف": "add", "اضف": "add", "أضف": "add", "add": "add",
                "احذف": "discard", "شيل": "discard",
                "discard": "discard", "remove": "discard",
                "امسح": "clear", "فرغ": "clear", "clear": "clear",
                "اتحاد": "union", "union": "union",
                "تقاطع": "intersection", "intersection": "intersection",
                "فرق": "difference", "difference": "difference",
                "فرق_متماثل": "symdiff",
                "symmetric_difference": "symdiff",
                "جزئي_من": "subset", "issubset": "subset",
                "يحتوي_الكل": "superset", "issuperset": "superset",
                "الى_قائمة": "to_list", "قائمة": "to_list",
                "to_list": "to_list", "نسخة": "copy", "copy": "copy",
            }
            if key in set_ops:
                def _set_op(a, line, o=obj, op=set_ops[key], n=key):
                    if op in ("clear", "to_list", "copy"):
                        check_arity(a, 0, n, line)
                        if op == "clear":
                            o.items.clear()
                            return o
                        if op == "to_list":
                            return list(o.items)
                        return o.copy()
                    check_arity(a, 1, n, line)
                    if op == "add":
                        if len(o) >= _MAX_SEQUENCE and a[0] not in o:
                            raise SahlError(
                                "الطقم الناتج كبير قوي "
                                "(أكتر من 10 مليون عنصر)", line)
                        o.add(a[0])
                        return o
                    if op == "discard":
                        return o.discard(a[0])
                    other = a[0]
                    if isinstance(other, (list, SahlRange)):
                        other = SahlSet(
                            other.to_list(line)
                            if isinstance(other, SahlRange) else other)
                    if not isinstance(other, SahlSet):
                        raise SahlError(
                            f"«{n}» على طقم بتاخد طقم أو قائمة، جالها "
                            f"«{self.value_type_name(a[0])}»", line)
                    return {
                        "union": o.union,
                        "intersection": o.intersection,
                        "difference": o.difference,
                        "symdiff": o.symmetric_difference,
                        "subset": o.issubset,
                        "superset": lambda x: x.issubset(o),
                    }[op](other)
                return ("builtin", _set_op)
        if isinstance(key, str):
            if isinstance(obj, dict) and key in obj:
                return obj[key]
            if key in ("طول", "length") and isinstance(
                    obj, (list, str, dict, SahlRange, SahlSet)):
                return len(obj)
            if key in COLLECTION_METHODS and isinstance(
                    obj, (list, str, dict, SahlRange, SahlSet)):
                op = COLLECTION_METHODS[key]
                return ("builtin",
                        lambda a, line, o=obj, p=op, n=key:
                        self.collection_op(p, o, a, line, n))
            ext = self._extension_for(obj, key)
            if ext is not None:
                if ext.extension_property:
                    return self._call_function(ext, [], line, obj)
                return BoundMethod(obj, ext)
        if isinstance(obj, SahlRange) and isinstance(key, (int, float)):
            # فهرس كسري صحيح (1.0) مقبول زي Java والشرائح،
            # وكسري حقيقي (1.5) مرفوض مش بيتلجم بصمت (موجة CC)
            if isinstance(key, float) and not key.is_integer():
                raise SahlError(f"مفيش عنصر {self.fmt(key)} هنا", line)
            items = obj.to_list(line)
            try:
                return items[int(key)]
            except IndexError:
                raise SahlError(f"مفيش عنصر {self.fmt(key)} في المدى ده", line)
        if isinstance(obj, dict):
            self._check_dict_key(key, line)
        if isinstance(obj, (list, str)) and isinstance(key, float) \
                and key.is_integer():
            key = int(key)
        try:
            return obj[key]
        except (KeyError, IndexError, TypeError):
            raise SahlError(f"مفيش عنصر {self.fmt(key)} هنا", line)

    def _spread_items(self, value, line):
        """عناصر الانتشار ...ق: قائمة/مدى/نص (حروف)/قاموس (مفاتيح)."""
        if isinstance(value, SahlRange):
            return value.to_list(line)
        if isinstance(value, list):
            return list(value)
        if isinstance(value, str):
            return list(value)
        if isinstance(value, dict):
            return list(value.keys())
        if isinstance(value, SahlSet):
            return list(value.items)
        if isinstance(value, SahlAsyncGenerator):
            raise SahlError(
                "الانتشار (...قيمة) مايشتغلش على مولد غير متزامن "
                "— اجمعه الأول بـ انتظر م.الى_قائمة() وبعدين انشر "
                "القائمة", line)
        if isinstance(value, SahlGenerator):
            return self._drain_generator(value, line)
        raise SahlError(
            f"الانتشار (...قيمة) بيشتغل على قائمة أو مدى أو نص أو "
            f"قاموس أو طقم أو مولد، مش على "
            f"«{self.value_type_name(value)}»", line)

    def _assign_target(self, target, value, env, line, obj_key=None):
        """تعيين لقيمة جاهزة لهدف var/index/safe_index (تفكيك/تبديل/++).
        نفس فحوص جملة assign: ثابت، نوع معلن، حقل ثابت/نوعه، تحقق."""
        if target[0] == "var":
            hint = env.lookup_type(target[1])
            if hint:
                self.check_value_type(value, hint, line, f"«{target[1]}»")
            annots = (env.lookup_annots(target[1])
                      if self._annots_seen else None)
            if annots:
                validate_value(value, annots, target[1], line)
            env.assign(target[1], value, line)
            return
        if obj_key is not None:
            obj, key = obj_key
        else:
            obj = self.eval(target[1], env)
            if target[0] == "safe_index" and obj is None:
                return
            key = self.eval(target[2], env)
        if isinstance(obj, SuperProxy):
            if obj.start_class is not None:
                found = obj.start_class.lookup_static_field(key)
                if found is not None:
                    owner = found[0]
                    if key in owner.static_consts:
                        raise SahlError(
                            f"الحقل المشترك «{key}» ثابت في "
                            f"«{owner.name}» ماينفعش يتغير", line)
                    owner.static_fields[key] = value
                    return
            obj = obj.instance
        if isinstance(obj, SahlEnumValue):
            found = obj.cls.lookup_static_field(key)
            if found is not None:
                owner = found[0]
                if key in owner.static_consts:
                    raise SahlError(
                        f"الحقل المشترك «{key}» ثابت في «{owner.name}» "
                        f"ماينفعش يتغير", line)
                owner.static_fields[key] = value
                return
            raise SahlError("أعضاء التعداد ثوابت ماينفعش تتغير", line)
        if isinstance(obj, SahlClass):
            found = obj.lookup_static_field(key)
            if found is not None:
                owner = found[0]
                if key in owner.static_consts:
                    raise SahlError(
                        f"الحقل المشترك «{key}» ثابت في «{owner.name}» "
                        f"ماينفعش يتغير — عرفه مشترك متغير لو عايز "
                        f"تغيره", line)
                ftype = owner.static_types.get(key)
                if ftype:
                    self.check_value_type(value, ftype, line, f"«{key}»")
                owner.static_fields[key] = value
                return
            if any(key in cls.const_fields
                   for cls in [obj] + obj.ancestors()):
                raise SahlError(
                    f"«{key}» حقل ثابت في «{obj.name}» ماينفعش "
                    f"يتغير — ولا من اسم الصنف", line)
            raise SahlError(
                f"«{key}» مش حقل مشترك في «{obj.name}» ماينفعش "
                f"يتعين من الصنف — اعمل نسخة أو عرفه مشترك", line)
        if isinstance(obj, SahlInstance):
            found = obj.cls.lookup_static_field(key)
            if found is not None and key not in obj.fields:
                owner = found[0]
                if key in owner.static_consts:
                    raise SahlError(
                        f"الحقل المشترك «{key}» ثابت في «{owner.name}» "
                        f"ماينفعش يتغير", line)
                ftype = owner.static_types.get(key)
                if ftype:
                    self.check_value_type(value, ftype, line, f"«{key}»")
                owner.static_fields[key] = value
                return
            self._check_const_field(obj, key, line)
            for fname, _d, ftype, _owner in obj.cls.all_fields():
                if fname == key and ftype:
                    self.check_value_type(
                        value, ftype, line, f"«{key}»",
                        self.class_bindings(obj.cls, obj.type_args))
            self._validate_field(obj, key, value, line)
            obj.fields[key] = value
            return
        if isinstance(obj, dict):
            self._check_dict_key(key, line)
            # سقف نمو القاموس التدريجي (موجة DL) زي القائمة
            if len(obj) >= _MAX_SEQUENCE and key not in obj:
                raise SahlError(
                    "القاموس الناتج كبير قوي (أكتر من 10 مليون عنصر)",
                    line)
        if isinstance(obj, list) and isinstance(key, float) \
                and key.is_integer():
            key = int(key)
        try:
            obj[key] = value
        except Exception:
            raise SahlError(
                f"مش قادر أعين العنصر {self.fmt(key)}", line)

    def eval(self, node, env):
        kind = node[0]
        if kind == "var":
            # بحث النطاق مضمن (نفس Env.get بالضبط) — ده أسخن مسار
            _e = env
            while _e is not None:
                value = _e.vars.get(node[1], _MISSING)
                if value is not _MISSING:
                    return value
                _e = _e.parent
            raise SahlError(
                f"المتغير «{node[1]}» مش معرف"
                f"{did_you_mean(node[1], env.names())}", node[2])
        if kind == "bin":
            _, op, left, right, line = node
            if op == "and":
                lv = self.eval(left, env)
                return self.eval(right, env) if truthy(lv) else lv
            if op == "or":
                lv = self.eval(left, env)
                return lv if truthy(lv) else self.eval(right, env)
            if op in ("in", "notin"):
                found = self._contains(self.eval(right, env),
                                       self.eval(left, env), line)
                return found if op == "in" else not found
            # أوراق (متغير/ثابت) مضمنة من غير نداء eval تاني
            lk = left[0]
            if lk == "var":
                _e = env
                while _e is not None:
                    lv = _e.vars.get(left[1], _MISSING)
                    if lv is not _MISSING:
                        break
                    _e = _e.parent
                else:
                    raise SahlError(
                        f"المتغير «{left[1]}» مش معرف"
                        f"{did_you_mean(left[1], env.names())}", left[2])
            elif lk == "num" or lk == "str" or lk == "bool":
                lv = left[1]
            elif lk == "null":
                lv = None
            else:
                lv = self.eval(left, env)
            rk = right[0]
            if rk == "var":
                _e = env
                while _e is not None:
                    rv = _e.vars.get(right[1], _MISSING)
                    if rv is not _MISSING:
                        break
                    _e = _e.parent
                else:
                    raise SahlError(
                        f"المتغير «{right[1]}» مش معرف"
                        f"{did_you_mean(right[1], env.names())}", right[2])
            elif rk == "num" or rk == "str" or rk == "bool":
                rv = right[1]
            elif rk == "null":
                rv = None
            else:
                rv = self.eval(right, env)
            # حساب رقمي مباشر (bool مستبعد بـ type is) — نفس _binop،
            # و** وأي حاجة تانية بتروح لـ _binop زي ما هي
            if (type(lv) is int or type(lv) is float) and \
                    (type(rv) is int or type(rv) is float):
                if op in ("+", "-", "*", "//", "%") and (
                        (type(lv) is int and lv.bit_length() > 1024)
                        or (type(rv) is int
                            and rv.bit_length() > 1024)):
                    # المسار السريع كان بيعدي سقف بتات _binop
                    # (موجة CW): الضخم يروح للفحص الكامل
                    return self._binop(op, lv, rv, line)
                if op == "+":
                    return lv + rv
                if op == "-":
                    return lv - rv
                if op == "*":
                    return lv * rv
                if op == "<":
                    return lv < rv
                if op == ">":
                    return lv > rv
                if op == "<=":
                    return lv <= rv
                if op == ">=":
                    return lv >= rv
                if op == "==":
                    return lv == rv
                if op == "!=":
                    return lv != rv
                if op == "%":
                    if rv == 0:
                        raise SahlError("قسمة على صفر!", line)
                    return lv % rv
                if op == "//":
                    if rv == 0:
                        raise SahlError("قسمة على صفر!", line)
                    return lv // rv
                if op == "/":
                    if rv == 0:
                        raise SahlError("قسمة على صفر!", line)
                    try:
                        r = lv / rv
                    except OverflowError:
                        return self._binop(op, lv, rv, line)
                    return int(r) if type(r) is float and r.is_integer() \
                        else r
            elif op == "+" and type(lv) is str and type(rv) is str:
                if len(lv) + len(rv) > _MAX_SEQUENCE:
                    raise SahlError(
                        "النص الناتج كبير قوي (أكتر من 10 مليون حرف)", line)
                return lv + rv
            return self._binop(op, lv, rv, line)
        if kind in ("call", "safe_call"):
            _, callee_node, arg_nodes, line = node[:4]
            type_args = node[4] if len(node) > 4 else None
            kwarg_nodes = node[5] if len(node) > 5 else None
            if callee_node[0] == "var":
                _e = env
                while _e is not None:
                    callee = _e.vars.get(callee_node[1], _MISSING)
                    if callee is not _MISSING:
                        break
                    _e = _e.parent
                else:
                    raise SahlError(
                        f"المتغير «{callee_node[1]}» مش معرف"
                        f"{did_you_mean(callee_node[1], env.names())}",
                        callee_node[2])
            else:
                callee = self.eval(callee_node, env)
            if kind == "safe_call" and callee is None:
                return None  # المعاملات مابتتقييمش أصلاً
            args = []
            append = args.append
            for a in arg_nodes:
                if a[0] == "spread":
                    args.extend(self._spread_items(
                        self.eval(a[1], env), line))
                    continue
                ak = a[0]
                if ak == "var":
                    _e = env
                    while _e is not None:
                        value = _e.vars.get(a[1], _MISSING)
                        if value is not _MISSING:
                            break
                        _e = _e.parent
                    else:
                        raise SahlError(
                            f"المتغير «{a[1]}» مش معرف"
                            f"{did_you_mean(a[1], env.names())}", a[2])
                    append(value)
                elif ak == "num" or ak == "str" or ak == "bool":
                    append(a[1])
                elif ak == "null":
                    append(None)
                else:
                    append(self.eval(a, env))
            kwargs = ({k: self.eval(v, env)
                       for k, v in kwarg_nodes.items()}
                      if kwarg_nodes else None)
            callee_type = type(callee)
            if callee_type is SahlFunction:
                return self._call_function(callee, args, line,
                                           type_args=type_args, kwargs=kwargs)
            if callee_type is BoundMethod:
                return self._call_function(callee.fn, args, line, callee.instance,
                                           type_args=type_args, kwargs=kwargs)
            if callee_type is tuple and callee and callee[0] == "builtin":
                if kwargs:
                    args = self._bind_builtin_kwargs(
                        callee_node, args, kwargs, line)
                result = self._call_builtin(callee[1], args, line)
                if isinstance(result, tuple) and result and result[0] == "__sahl_call__":
                    # تكامل غير متزامن (اجلب_رابط/طقس) بينادي دالة سهل بالنتيجة
                    return self._call_function(result[1], result[2], result[3])
                return result
            if callee_type is SuperProxy:
                return self._call_super_init(callee, args, line, kwargs)
            if callee_type is SahlClass:
                return self._instantiate(callee, args, type_args, line, kwargs)
            raise SahlError("ده مش دالة عشان تتنادى", line)
        if kind in ("num", "str", "bool"):
            return node[1]
        if kind in ("index", "safe_index"):
            obj = self.eval(node[1], env)
            if kind == "safe_index" and obj is None:
                return None
            key = self.eval(node[2], env)
            return self._get_member(obj, key, node[3])
        if kind == "unary":
            _, op, sub, line = node
            v = self.eval(sub, env)
            if op == "-":
                try:
                    return -v
                except TypeError:
                    raise SahlError(
                        f"مش قادر أعكس إشارة «{self.fmt(v)}»", line)
            if op == "~":
                return self._bit_not(v, line)
            return not truthy(v)
        if kind == "incdec":
            _, target, delta, prefix, line = node
            obj_key = None
            if target[0] in ("index", "safe_index"):
                obj = self.eval(target[1], env)
                if target[0] == "safe_index" and obj is None:
                    return None  # ?. على فاضي: ولا حاجة زي التعيين الآمن
                key = self.eval(target[2], env)
                obj_key = (obj, key)
                current = self._get_member(obj, key, line)
            else:
                current = self.eval(target, env)
            if isinstance(current, bool) or \
                    not isinstance(current, (int, float)):
                raise SahlError(
                    f"«{'++' if delta > 0 else '--'}» بتشتغل على رقم، "
                    f"مش على «{self.value_type_name(current)}»", line)
            updated = current + delta
            self._assign_target(target, updated, env, line,
                                obj_key=obj_key)
            return updated if prefix else current
        if kind == "list":
            out = []
            for x in node[1]:
                if x[0] == "spread":
                    out.extend(self._spread_items(
                        self.eval(x[1], env), x[2]))
                else:
                    out.append(self.eval(x, env))
            return out
        if kind == "set":
            out = SahlSet()
            for x in node[1]:
                if x[0] == "spread":
                    for item in self._spread_items(
                            self.eval(x[1], env), x[2]):
                        out.add(item)
                else:
                    out.add(self.eval(x, env))
            return out
        if kind == "dict":
            result = {}
            try:
                for k, v in node[1]:
                    if k[0] == "spread":
                        spread = self.eval(k[1], env)
                        if not isinstance(spread, dict):
                            raise SahlError(
                                f"انتشار القاموس {{...قيمة}} محتاج قاموس، "
                                f"مش «{self.value_type_name(spread)}»", k[2])
                        result.update(spread)
                    else:
                        key = self._check_dict_key(
                            self.eval(k, env),
                            node[2] if len(node) > 2 else None)
                        result[key] = self.eval(v, env)
            except TypeError:
                raise SahlError(
                    "مفتاح القاموس لازم يكون نص أو رقم أو فاضي، "
                    "مش قائمة أو قاموس أو طقم أو منطقي",
                    node[2] if len(node) > 2 else None)
            return result
        if kind == "interp":
            return "".join(part if isinstance(part, str)
                           else self.fmt(self.eval(part, env))
                           for part in node[1])
        if kind == "null":
            return None
        if kind == "lambda":
            return SahlFunction("مجهولة", node[1], node[2], env, stmt_extras(node))
        if kind == "ternary":
            # شرط ? أ : ب — الفرع اللي مش مختار مايتقييمش أصلاً
            branch = node[2] if truthy(self.eval(node[1], env)) else node[3]
            return self.eval(branch, env)
        if kind == "elvis":
            value = self.eval(node[1], env)
            return value if value is not None else self.eval(node[2], env)
        if kind in ("slice", "safe_slice"):
            obj = self.eval(node[1], env)
            if kind == "safe_slice" and obj is None:
                return None
            bounds = [self.eval(part, env) if part is not None else None
                      for part in node[2:5]]
            return self._slice(obj, bounds, node[5])
        if kind == "range":
            _, start, end, inclusive, step, line = node
            return SahlRange(self.eval(start, env), self.eval(end, env),
                             inclusive,
                             self.eval(step, env) if step is not None else None,
                             line)
        if kind == "yield":
            return self._eval_yield(node, env)
        if kind == "await":
            return self._await_value(self.eval(node[1], env), node[2])
        if kind == "launch":
            operand, line = node[1], node[2]
            name = operand[1] if operand[0] == "var" else \
                (operand[1][1] if operand[0] == "call"
                 and operand[1][0] == "var" else "مهمة")
            def thunk(operand=operand, env=env, line=line):
                if operand[0] == "lambda":
                    fn = self.eval(operand, env)
                    return self._call_value(fn, [], line)
                if operand[0] == "call":
                    return self.eval(operand, env)
                value = self.eval(operand, env)
                if self._is_callable(value) or isinstance(value, SahlEmitter):
                    return self._call_value(value, [], line)
                # موجة EG: اطلق 5 / اطلق متغير_مش_دالة كان بيعدي
                # بصمت من غير ما يعمل حاجة
                raise SahlError(
                    "«اطلق» بتاخد دالة أو نداء دالة: "
                    "اطلق دالة() { ... } أو اطلق شغل()، مش «"
                    + self.value_type_name(value) + "»", line)
            return self._launch_callable(thunk, name, line)
        if kind == "cancel_expr":
            if node[1] is None:
                stack = getattr(self._local, "scope_stack", [])
                if stack:
                    stack[-1].cancel_children()
                    raise SahlCancelled()
                task = self._current_task()
                if task is not None:
                    task.cancel()
                    raise SahlCancelled()
                raise SahlError(
                    "«الغاء» من غير هدف لازم تكون جوه نطاق_متزامن أو مهمة",
                    node[2])
            return self._cancel_value(self.eval(node[1], env), node[2])
        if kind == "scope_expr":
            return self._exec_scope(node[1], env, node[2], as_expr=True)
        if kind == "match_expr":
            subject = self.eval(node[1], env)
            for patterns, guard, result in node[2]:
                bindings = None
                for pattern in patterns:
                    bindings = self._match_pattern(pattern, subject)
                    if bindings is not None:
                        break
                if bindings is None:
                    continue
                scope = Env(env)
                for bname, bvalue in bindings.items():
                    scope.set(bname, bvalue)
                if guard is not None and not truthy(self.eval(guard, scope)):
                    continue
                return self.eval(result, scope)
            raise SahlError(
                f"طابق مالقاش حالة تناسب «{self.fmt(subject)}» — "
                f"ضيف حالة شاملة: حالة _ => ...", node[3])
        raise SahlError(f"تعبير مش معروف: {kind}")

    # ---------- مولدات كسولة (موجة 31) ----------
    def _current_generator(self):
        return getattr(self._local, "generator", None)

    def _eval_yield(self, node, env):
        _kind, value_node, line, delegate = node
        gen = self._current_generator()
        if gen is None:
            raise SahlError(
                "«ولد» بتشتغل جوه دالة مولدة بس — الدالة اللي فيها "
                "ولد بتتنادى فترجع مولد، والمستهلك يسحب بـ التالي() "
                "أو كرر في", line)
        value = self.eval(value_node, env) \
            if value_node is not None else None
        if delegate:
            return self._yield_from(gen, value, line)
        return gen.yield_value(value, line)

    def _drain_generator(self, gen, line=None):
        out = []
        while True:
            done, value = gen._resume("next", None, line)
            if done:
                return out
            # مولد لا نهائي كان بيملأ الذاكرة بلا حد (موجة DL)
            if len(out) >= _MAX_SEQUENCE:
                raise SahlError(
                    "القائمة الناتجة كبيرة قوي (أكتر من 10 مليون عنصر)",
                    line)
            out.append(value)

    def _derived_generator(self, source, name, transform, line=None):
        """مولد مشتق كسول (حول/صفي/خد/اسقط/فريدة) فوق مصدر مولد."""
        def thunk():
            gen = self._current_generator()
            try:
                return transform(gen)
            finally:
                source.close(line)
        return SahlGenerator(self, name, thunk, line=line)

    # ---------- مولدات غير متزامنة (موجة 34) ----------
    def _derived_async_generator(self, source, name, transform,
                                 line=None):
        """مولد غير متزامن مشتق كسول فوق مصدر غير متزامن؛ قفله
        بيقفل المصدر (تحت قفل خطواته) فـ اخيرا بتاعته تشتغل."""
        def thunk():
            gen = self._current_generator()
            try:
                return transform(gen)
            finally:
                source.close_locked(line)
        core = SahlGenerator(self, name, thunk, line=line,
                             is_async=True)
        return SahlAsyncGenerator(self, core)

    def _async_collect(self, agen, fn, line):
        if not self._is_callable(fn):
            raise SahlError("«اجمع» بتاخد دالة واحدة", line)
        def work(cancel_event):
            count = 0
            while True:
                done, item = agen.core._resume(
                    "next", None, line, cancel_event=cancel_event)
                if done:
                    return count
                count += 1
                # رد نداء غير متزامن بيتنتظر قبل العنصر اللي بعده
                self._await_value(
                    self._call_value(fn, [item], line), line)
        return agen._submit(work, f"اجمع({agen.name})", line)

    def _async_take_drop(self, agen, name, count, line):
        if not isinstance(count, (int, float)) or \
                isinstance(count, bool) or count < 0 or \
                (isinstance(count, float)
                 and not count.is_integer()):
            raise SahlError(
                f"«{name}» بتاخد عدد صحيح صفر أو أكتر", line)
        n = int(count)
        take = name in ("خد", "خذ", "take")
        def transform(outer, agen=agen, n=n, take=take, line=line):
            skipped = 0
            taken = 0
            while True:
                if take and taken >= n:
                    return
                done, item = agen.resume_locked("next", None, line)
                if done:
                    return
                if not take and skipped < n:
                    skipped += 1
                    continue
                taken += 1
                outer.yield_value(item, line)
        return self._derived_async_generator(
            agen, f"{name}({agen.name})", transform, line)

    def _async_collection_op(self, op, receiver, args, line, name):
        """عمليات مجموعات على مولد غير متزامن: حول/صفي/فريدة
        كسولة بترجع مولد غير متزامن مشتق، والباقي مهام تتنتظر
        (اول/يوجد/الكل بتقف بدري)."""
        fn0 = args[0] if args else None
        if op == "length":
            raise SahlError(
                "المولد غير المتزامن طوله مش معروف قبل ما يخلص "
                "— حوله قائمة بـ انتظر م.الى_قائمة() لو متأكد "
                "إنه بيخلص", line)
        if op in ("map", "filter", "distinct"):
            if op in ("map", "filter") and not self._is_callable(fn0):
                raise SahlError(f"«{name}» بتاخد دالة", line)
            def transform(outer, receiver=receiver, op=op,
                          fn0=fn0, line=line):
                seen = []
                while True:
                    done, item = receiver.resume_locked(
                        "next", None, line)
                    if done:
                        return
                    if op == "map":
                        outer.yield_value(self._await_value(
                            self._call_value(fn0, [item], line),
                            line), line)
                    elif op == "filter":
                        if truthy(self._await_value(
                                self._call_value(fn0, [item], line),
                                line)):
                            outer.yield_value(item, line)
                    else:  # distinct
                        if not any(self._values_equal(item, x)
                                   for x in seen):
                            seen.append(item)
                            outer.yield_value(item, line)
            return self._derived_async_generator(
                receiver, f"{name}({receiver.name})", transform,
                line)
        if op in ("first", "any", "all"):
            if op in ("any", "all") and fn0 is not None and \
                    not self._is_callable(fn0):
                raise SahlError(
                    f"«{name}» بتاخد دالة شرط اختيارية", line)
            def work(cancel_event, op=op, fn0=fn0):
                while True:
                    done, item = receiver.core._resume(
                        "next", None, line,
                        cancel_event=cancel_event)
                    if done:
                        if op == "first":
                            raise SahlError(
                                "المجموعة فاضية، مفيهاش أول عنصر",
                                line)
                        return op == "all"
                    if op == "first":
                        return item
                    hit = truthy(item) if fn0 is None else truthy(
                        self._await_value(
                            self._call_value(fn0, [item], line),
                            line))
                    if op == "any" and hit:
                        return True
                    if op == "all" and not hit:
                        return False
            return receiver._submit(
                work, f"{name}({receiver.name})", line)
        # باقي العمليات بتجمع الباقي كله جوه مهمة (ماتعملهاش على
        # لا نهائي) وبعدين نفس دلالات القائمة بالظبط
        def drain_work(cancel_event, op=op, args=list(args)):
            items = []
            while True:
                done, item = receiver.core._resume(
                    "next", None, line, cancel_event=cancel_event)
                if done:
                    break
                items.append(item)
            return self.collection_op(op, items, args, line, name)
        return receiver._submit(
            drain_work, f"{name}({receiver.name})", line)

    def _yield_from(self, gen, value, line):
        """ولد من: تفويض كسول مع تمرير ارسل/ارمي_في/اقفل للمصدر.
        مصدر غير متزامن محتاج مولد خارجي غير متزامن (موجة 34)."""
        if isinstance(value, SahlAsyncGenerator) and not gen.is_async:
            raise SahlError(
                "«ولد من» على مولد غير متزامن لازم تكون جوه دالة "
                "غير_متزامن مولدة — المولد العادي مايقدرش يستنى "
                "خطوات غير متزامنة", line)
        if isinstance(value, (SahlGenerator, SahlAsyncGenerator)):
            if isinstance(value, SahlAsyncGenerator):
                resume = lambda kind, payload: value.resume_locked(
                    kind, payload, line)
                close_sub = lambda: value.close_locked(line)
            else:
                resume = lambda kind, payload: value._resume(
                    kind, payload, line)
                close_sub = lambda: value.close(line)
            send = None
            pending_throw = _MISSING
            while True:
                if pending_throw is not _MISSING:
                    done, item = resume("throw", pending_throw)
                    pending_throw = _MISSING
                else:
                    done, item = resume("send", send)
                if done:
                    return item
                try:
                    # قيمة مسك الخطأ بتتولد من نفس النقطة، فالقفل
                    # عندها بيقفل الفرعي برضه (اخيرا بتاعته تشتغل)
                    send = gen.yield_value(item, line)
                except _GeneratorThrow as thrown:
                    pending_throw = thrown.value
                except _GeneratorClose:
                    close_sub()
                    raise
        if isinstance(value, SahlChannel):
            while True:
                item = value._receive(
                    line, cancel_check=self._check_cancelled)
                from .builtins import _CLOSED
                if item is _CLOSED:
                    return None
                gen.yield_value(item, line)
        if isinstance(value, SahlFlow):
            def deliver(item):
                return gen.yield_value(item, line)
            marker = ("builtin", lambda a, ln: deliver(a[0]))
            value.collect(marker, line,
                          cancel_check=self._check_cancelled,
                          on_emit=self._push_emitter)
            return None
        items = self._spread_items(value, line) \
            if not isinstance(value, dict) else list(value.keys())
        for item in items:
            gen.yield_value(item, line)
        return None


    def _bind_builtin_kwargs(self, callee_node, args, kwargs, line):
        name = callee_node[1] if callee_node[0] == "var" else None
        if callee_node[0] in ("index", "safe_index") and \
                callee_node[2][0] == "str" and \
                callee_node[2][1] in ("انسخ", "copy"):
            # صنف_بيانات: ن.انسخ(ص = 9) = ن.انسخ({"ص": 9})
            merged = {}
            if args:
                if len(args) > 1 or not isinstance(args[0], dict):
                    raise SahlError(
                        "انسخ بتاخد قاموس تعديلات أو معاملات مسماة "
                        "بأسماء الحقول: ن.انسخ(ص = 9)", line)
                merged.update(args[0])
            merged.update(kwargs)
            return [merged]
        params = self.builtin_params.get(name)
        if params is None and callee_node[0] in ("index", "safe_index") \
                and callee_node[2][0] == "str" \
                and callee_node[2][1] in COLLECTION_METHODS:
            # عملية مجموعة كدالة عضو بمعاملات مسماة: ق.مرتبة(تنازلي = صح)
            name = callee_node[2][1]
            params = (["دالة", "تنازلي"]
                      if COLLECTION_METHODS[name] == "sorted"
                      else ["دالة", "ابتدائية"])
        if not params:
            raise SahlError(
                f"الدالة المدمجة «{name or 'دي'}» مابتاخدش معاملات مسماة", line)
        defaults = {p: None for p in params}
        bound = self._bind_arguments(
            name, params, defaults, args, kwargs, line,
            lambda pname, so_far: None)
        out = [bound[p] for p in params]
        while out and out[-1] is None and len(out) > len(args):
            out.pop()
        return out

    def _call_super_init(self, proxy, args, line, kwargs=None):
        parent = proxy.start_class
        if parent is None:
            raise SahlError("مفيش أب هنا عشان تنادي الأب(...)", line)
        init = None
        for cls in [parent] + parent.ancestors():
            init = cls.methods.get("انشئ") or cls.methods.get("بناء")
            if init is not None:
                break
        proxy.instance.super_inits_called.add(id(parent))
        if init is None:
            if args or kwargs:
                raise SahlError(f"الأب «{parent.name}» مفيهوش انشئ تستقبل قيم", line)
            return None
        return self._call_function(init, args, line, proxy.instance,
                                   kwargs=kwargs)

    def _infer_type_args(self, type_params, param_types, params, args):
        """args: قائمة قيم بترتيب params أو قاموس {اسم: قيمة}."""
        if isinstance(args, dict):
            pairs = [(p, args[p]) for p in params if p in args]
        else:
            pairs = list(zip(params, args))
        bindings = {p: None for p in type_params}
        for pname, arg in pairs:
            hint = param_types.get(pname)
            if hint:
                base, _a, _n = split_type(hint)
                if base in bindings and bindings[base] is None and arg is not None:
                    bindings[base] = self.value_type_name(arg)
        return [bindings[p] for p in type_params]

    def _instantiate(self, cls, args, type_args, line, kwargs=None):
        kwargs = kwargs or {}
        if cls.kind == "interface":
            raise SahlError(f"الواجهة «{cls.name}» ماينفعش تتبني — نفذها في صنف", line)
        if cls.kind == "enum":
            raise SahlError(
                f"التعداد «{cls.name}» أعضاؤه جاهزين: "
                f"{'، '.join(cls.name + '.' + m for m in cls.enum_members)}", line)
        if cls.is_sealed:
            raise SahlError(
                f"الصنف المختوم «{cls.name}» ماينفعش يتبني مباشرة — "
                f"ابني واحد من أبنائه: {'، '.join(cls.permitted) or 'المتداخلين جواه'}",
                line)
        if cls.is_abstract:
            raise SahlError(f"الصنف المجرد «{cls.name}» ماينفعش يتبني مباشرة", line)
        if type_args is not None and len(type_args) != len(cls.type_params):
            raise SahlError(
                f"الصنف «{cls.name}» بياخد {len(cls.type_params)} معامل نوع، "
                f"جاله {len(type_args)}", line)
        instance = SahlInstance(cls, type_args)
        bindings = self.class_bindings(cls, instance.type_args)
        self._check_type_bounds(cls.name, cls.type_params, cls.type_bounds,
                                bindings, line)
        if cls.kind == "data":
            fields = cls.all_fields()
            defaults = {f[0]: f[1] for f in fields if f[1] is not None}
            owners = {f[0]: f[3] for f in fields}

            def eval_field_default(fname, bound):
                scope = Env(owners[fname].closure)
                for bname, bvalue in bound.items():
                    scope.set(bname, bvalue)
                return self.eval(defaults[fname], scope)

            bound = self._bind_arguments(
                cls.name, [f[0] for f in fields], defaults, args, kwargs,
                line, eval_field_default)
            if not instance.type_args and cls.type_params:
                instance.type_args = self._infer_type_args(
                    cls.type_params,
                    {f[0]: f[2] for f in fields if f[2]},
                    [f[0] for f in fields], bound)
                bindings = self.class_bindings(cls, instance.type_args)
                self._check_type_bounds(cls.name, cls.type_params,
                                        cls.type_bounds, bindings, line)
            for fname, _fdefault, ftype, _owner in fields:
                value = bound[fname]
                if ftype:
                    self.check_value_type(value, ftype, line, f"«{fname}»",
                                          bindings)
                self._validate_field(instance, fname, value, line)
                instance.fields[fname] = value
            return instance
        for fname, fdefault, ftype, owner in cls.all_fields():
            value = self.eval(fdefault, owner.closure) if fdefault is not None else None
            if ftype and fdefault is not None:
                self.check_value_type(value, ftype, line, f"«{fname}»", bindings)
            instance.fields[fname] = value
        own_init = cls.methods.get("انشئ") or cls.methods.get("بناء")
        _any_init = own_init or cls.lookup_method("انشئ") \
            or cls.lookup_method("بناء")
        if _any_init is not None and _any_init.is_generator:
            raise SahlError(
                f"دالة «انشئ» في «{cls.name}» ماينفعش تولد (ولد) — "
                f"البناء لازم يخلص ويرجع نسخة؛ اعمل دالة مولدة "
                f"منفصلة", line)
        init = own_init or cls.lookup_method("انشئ") or cls.lookup_method("بناء")
        if init is not None:
            if not instance.type_args and cls.type_params:
                positional = {p: a for p, a in zip(init.params, args)}
                positional.update(kwargs)
                instance.type_args = self._infer_type_args(
                    cls.type_params, init.param_types, init.params, positional)
                self._check_type_bounds(
                    cls.name, cls.type_params, cls.type_bounds,
                    self.class_bindings(cls, instance.type_args), line)
            self._call_function(init, args, line, instance, kwargs=kwargs)
            # أب عنده انشئ بمعاملات والابن معرف انشئ: لازم ينادي الأب(...)
            if own_init is not None and cls.parent is not None:
                parent_init = (cls.parent.methods.get("انشئ")
                               or cls.parent.methods.get("بناء"))
                if parent_init is not None and parent_init.params and \
                        not all(p in parent_init.param_defaults
                                for p in parent_init.params) and \
                        id(cls.parent) not in instance.super_inits_called:
                    raise SahlError(
                        f"انشئ «{cls.name}» لازم تنادي الأب(...) الأول عشان "
                        f"الأب «{cls.parent.name}» يتبني", line)
        elif args or kwargs:
            raise SahlError(f"الصنف «{cls.name}» مفيهوش دالة «انشئ» تستقبل قيم", line)
        for fname in list(instance.fields):
            self._validate_field(instance, fname, instance.fields[fname],
                                 line)
        return instance

    def _call_function(self, fn, args, line, instance=None, type_args=None,
                       kwargs=None):
        # مسار سريع: دالة بسيطة (من غير أنواع/حدود/غير متزامن) بنداء
        # موضعي كامل — نفس الدلالات بالضبط، من غير ربط معاملات بقاموس
        # ولا استنتاج أنواع ولا فحص حدود كلها فاضية أصلاً في الحالة دي.
        # مع التتبع (مصحح) بنمشي على الطريق العادي عشان الأحداث تتسجل.
        if (fn.simple and type_args is None and not kwargs
                and len(args) == len(fn.params) and self.trace is None):
            scope = Env(fn.closure)
            vars_ = scope.vars
            if instance is not None:
                vars_["نفسه"] = instance
                vars_["this"] = instance
                if fn.owner is not None:
                    proxy = SuperProxy(instance, fn.owner.parent,
                                       fn.owner.interfaces)
                    for super_name in SUPER_NAMES:
                        vars_[super_name] = proxy
            _params = fn.params
            if len(_params) == 1:
                vars_[_params[0]] = args[0]
            elif _params:
                vars_.update(zip(_params, args))
            stack = getattr(self._local, "call_stack", None)
            if stack is None:
                stack = self._local.call_stack = []
            stack.append((fn.name, line))
            exec_stmt = self.exec_stmt
            try:
                try:
                    for stmt in fn.body:
                        exec_stmt(stmt, scope)
                    return None
                except ReturnSignal as r:
                    return r.value
                except BreakSignal:
                    raise SahlError(
                        f"«اقطع» جوه الدالة «{fn.name}» مالهاش حلقة تكسرها — "
                        f"اقطع بتكسر حلقة في نفس الدالة بس", line)
                except ContinueSignal:
                    raise SahlError(
                        f"«كمل» جوه الدالة «{fn.name}» مالهاش حلقة تكملها — "
                        f"كمل بتكمل حلقة في نفس الدالة بس", line)
                except SahlError as err:
                    err.with_stack(list(stack))
                    raise
            finally:
                stack.pop()
        if fn.is_abstract or fn.body is None:
            raise SahlError(f"الدالة المجردة «{fn.name}» مالهاش تنفيذ", line)
        if type_args is not None and len(type_args) != len(fn.type_params):
            raise SahlError(
                f"الدالة «{fn.name}» بتاخد {len(fn.type_params)} معامل نوع، "
                f"جالها {len(type_args)}", line)

        def eval_default(pname, bound):
            scope = Env(fn.closure)
            if instance is not None:
                scope.set("نفسه", instance)
                scope.set("this", instance)
            for bname, bvalue in bound.items():
                scope.set(bname, bvalue)
            return self.eval(fn.param_defaults[pname], scope)

        bound = self._bind_arguments(fn.name, fn.params, fn.param_defaults,
                                     args, kwargs, line, eval_default,
                                     variadic=fn.variadic,
                                     kwargs_param=fn.kwargs_param,
                                     keyword_only=fn.keyword_only)
        ordered = [bound[p] for p in fn.params]
        # ربط معاملات النوع: صريحة <...> أو مستنتجة من القيم أو من الصنف المالك
        bindings = {}
        if instance is not None and fn.owner is not None:
            bindings.update(self.class_bindings(instance.cls, instance.type_args))
        inferred = self._infer_type_args(fn.type_params, fn.param_types,
                                         fn.params, bound)
        for i, param in enumerate(fn.type_params):
            bindings[param] = (type_args[i] if type_args else inferred[i])
        self._check_type_bounds(fn.name, fn.type_params, fn.type_bounds,
                                bindings, line)
        # معامل نوع مش مربوط بس ليه حد: افحص القيمة ضد الحد نفسه
        check_bindings = dict(bindings)
        for param, bound_hint in fn.type_bounds.items():
            if not check_bindings.get(param):
                check_bindings[param] = bound_hint
        for pname in fn.params:
            hint = fn.param_types.get(pname)
            if hint:
                self.check_value_type(bound[pname], hint, line,
                                      f"معامل «{pname}» في «{fn.name}»",
                                      check_bindings)
        if fn.is_generator:
            yield_hint = None
            if fn.return_type:
                resolved = self.resolve_type(fn.return_type,
                                             check_bindings)
                base, type_args, _nullable = split_type(resolved)
                wanted = (("مولد_غير_متزامن", "async_generator")
                          if fn.is_async else ("مولد", "generator"))
                if base not in wanted:
                    raise SahlError(
                        f"الدالة المولدة «{fn.name}» نوع رجوعها لازم "
                        f"يكون {wanted[0]}<نوع_القيم>، مش "
                        f"«{resolved}»", line)
                yield_hint = type_args[0] if type_args else None
            core = SahlGenerator(
                self, fn.name,
                lambda: self._exec_function_body(
                    fn, ordered, line, instance, check_bindings),
                yield_hint=yield_hint, bindings=check_bindings,
                line=line, is_async=fn.is_async)
            if fn.is_async:
                return SahlAsyncGenerator(self, core)
            return core
        if fn.return_type:
            base = split_type(self.resolve_type(
                fn.return_type, check_bindings))[0]
            if base in ("مولد", "generator", "مولد_غير_متزامن",
                        "async_generator"):
                raise SahlError(
                    f"الدالة «{fn.name}» نوع رجوعها «{fn.return_type}» "
                    f"بس جسمها مفيهوش ولد — ضيف ولد أو غير نوع "
                    f"الرجوع", line)
        if fn.is_async:
            task = self._launch_callable(
                lambda: self._exec_function_body(
                    fn, ordered, line, instance, check_bindings),
                fn.name, line)
            return SahlFuture(task.future, task)
        return self._exec_function_body(fn, ordered, line, instance,
                                        check_bindings)

    def _exec_function_body(self, fn, args, line, instance, bindings):
        scope = Env(fn.closure)
        vars_ = scope.vars
        if instance is not None:
            vars_["نفسه"] = instance
            vars_["this"] = instance
            if fn.owner is not None:
                proxy = SuperProxy(instance, fn.owner.parent,
                                   fn.owner.interfaces)
                for super_name in SUPER_NAMES:
                    vars_[super_name] = proxy
        vars_.update(zip(fn.params, args))
        if fn.param_types:
            for p in fn.params:
                if p in fn.param_types:
                    scope.set_type(
                        p, self.resolve_type(fn.param_types[p], bindings))
        stack = getattr(self._local, "call_stack", None)
        if stack is None:
            stack = self._local.call_stack = []
        stack.append((fn.name, line))
        if self.trace is not None:
            self.trace({"kind": "call", "name": fn.name, "line": line,
                        "env": scope, "interp": self})
        try:
            try:
                self.exec_block(fn.body, scope)
                result = None
            except ReturnSignal as r:
                result = r.value
            except BreakSignal:
                raise SahlError(
                    f"«اقطع» جوه الدالة «{fn.name}» مالهاش حلقة تكسرها — "
                    f"اقطع بتكسر حلقة في نفس الدالة بس", line)
            except ContinueSignal:
                raise SahlError(
                    f"«كمل» جوه الدالة «{fn.name}» مالهاش حلقة تكملها — "
                    f"كمل بتكمل حلقة في نفس الدالة بس", line)
            except SahlError as err:
                err.with_stack(list(stack))
                raise
        finally:
            if self.trace is not None:
                self.trace({"kind": "return", "name": fn.name,
                            "line": line, "env": scope, "interp": self})
            stack.pop()
        if fn.return_type and not fn.is_generator:
            self.check_value_type(result, fn.return_type, line,
                                  f"رجوع «{fn.name}»", bindings)
        return result

    def _slice(self, obj, bounds, line):
        """شريحة ق[بداية:نهاية:خطوة] لنص/قائمة/مدى (نهاية مش شاملة،
        سالب من الآخر، وبره الحدود بيتلجم زي بايثون)."""
        if isinstance(obj, SahlRange):
            obj = obj.to_list(line)
        if not isinstance(obj, (list, str)):
            raise SahlError(
                f"الشريحة [أ:ب] بتشتغل على قائمة أو نص، مش على "
                f"«{self.value_type_name(obj)}»", line)
        cleaned = []
        for value in bounds:
            if value is None:
                cleaned.append(None)
            elif isinstance(value, bool) or not isinstance(
                    value, (int, float)) or (
                    isinstance(value, float) and not value.is_integer()):
                raise SahlError(
                    f"حدود الشريحة لازم تكون أرقام صحيحة، جالها "
                    f"«{self.fmt(value)}»", line)
            else:
                cleaned.append(int(value))
        if cleaned[2] == 0:
            raise SahlError("خطوة الشريحة ماينفعش تكون صفر", line)
        return obj[slice(*cleaned)]

    @staticmethod
    def _bit_int(value, op, line):
        """عدد صحيح لعملية بتات: منطقي بيتحول 1/0، وكسري غير صحيح مرفوض."""
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
        raise SahlError(
            f"«{op}» عملية بتات على أعداد صحيحة بس، جالها «{to_text(value)}»",
            line)

    def _bit_not(self, value, line):
        return ~self._bit_int(value, "~", line)

    def _bitwise(self, op, a, b, line):
        if isinstance(a, bool) and isinstance(b, bool) and \
                op in ("&", "|", "^"):
            return {"&": a and b, "|": a or b, "^": a != b}[op]
        x = self._bit_int(a, op, line)
        y = self._bit_int(b, op, line)
        if op == "&":
            return x & y
        if op == "|":
            return x | y
        if op == "^":
            return x ^ y
        if y < 0:
            raise SahlError(
                f"«{op}» مقدار الإزاحة ماينفعش يكون سالب", line)
        if y > 4096:
            raise SahlError(
                f"«{op}» مقدار الإزاحة كبير قوي (أكتر من 4096)", line)
        if op == "<<" and x.bit_length() + y > _MAX_INT_BITS:
            raise SahlError(
                "«<<» الناتج كبير قوي (أكتر من 8192 بت)", line)
        return x << y if op == "<<" else x >> y

    def _binop(self, op, a, b, line):
        if isinstance(a, SahlSet) or isinstance(b, SahlSet):
            if op in ("==", "!="):
                eq = self._values_equal(a, b)
                return eq if op == "==" else not eq
            if not (isinstance(a, SahlSet) and isinstance(b, SahlSet)):
                raise SahlError(
                    f"عملية الطقم «{op}» محتاجة طقمين، جالها "
                    f"«{self.value_type_name(a)}» و"
                    f"«{self.value_type_name(b)}» — حول القائمة بـ "
                    f"طقم(قائمة) الأول", line)
            if op in ("|", "+"):
                return a.union(b)
            if op == "&":
                return a.intersection(b)
            if op == "-":
                return a.difference(b)
            if op == "^":
                return a.symmetric_difference(b)
            if op == "<=":
                return a.issubset(b)
            if op == ">=":
                return b.issubset(a)
            if op == "<":
                return len(a) < len(b) and a.issubset(b)
            if op == ">":
                return len(a) > len(b) and b.issubset(a)
            raise SahlError(f"«{op}» مابتشتغلش على طقم", line)
        if op in ("+", "-", "*") and type(a) is int and type(b) is int:
            # سقف بتات قبل التخصيص (موجة CW): تربيع عدد 512 رقم
            # أربع مرات كان بيعدي حد تحويل Python النصي وبيوقع
            # ValueError إنجليزي خام من الطباعة، والنمو بلا حد
            # استنزاف ذاكرة/وقت. التقدير بالبتات قبل الحساب نفسه.
            est = (a.bit_length() + b.bit_length() if op == "*"
                   else max(a.bit_length(), b.bit_length()) + 1)
            if est > _MAX_INT_BITS:
                raise SahlError(
                    f"«{op}» الناتج كبير قوي (أكتر من 8192 بت)", line)
        try:
            if op == "+":
                if isinstance(a, str) or isinstance(b, str):
                    left, right = self.fmt(a), self.fmt(b)
                    if len(left) + len(right) > _MAX_SEQUENCE:
                        raise SahlError(
                            "النص الناتج كبير قوي (أكتر من 10 مليون حرف)",
                            line)
                    return left + right
                if type(a) is list and type(b) is list and \
                        len(a) + len(b) > _MAX_SEQUENCE:
                    raise SahlError(
                        "القائمة الناتجة كبيرة قوي (أكتر من 10 مليون عنصر)",
                        line)
                return a + b
            if op == "-": return a - b
            if op == "*":
                # تكرار نص/قائمة بسقف ذاكرة، زي سقف المدى بالضبط
                for seq, count in ((a, b), (b, a)):
                    if type(seq) in (str, list) and type(count) is int \
                            and count > 0 and \
                            len(seq) * count > _MAX_SEQUENCE:
                        raise SahlError(
                            "الناتج كبير قوي (أكتر من 10 مليون عنصر/حرف)",
                            line)
                return a * b
            if op == "**":
                if isinstance(a, bool) or isinstance(b, bool) or \
                        not isinstance(a, (int, float)) or \
                        not isinstance(b, (int, float)):
                    raise SahlError(
                        "«**» قوة للأرقام بس: 2 ** 3 = 8", line)
                if a == 0 and b < 0:
                    raise SahlError(
                        "صفر بأس سالب مالوش ناتج (قسمة على صفر)", line)
                if a < 0 and isinstance(b, float) and not b.is_integer():
                    raise SahlError(
                        "«**» لعدد سالب بأس كسري مالهاش ناتج حقيقي", line)
                # تقدير بالبتات: b الضخم الصحيح × float كان
                # OverflowError وبيتسرب في رسالة الخطأ (موجة CW)
                _base_bits = (a.bit_length() - 1 if type(a) is int
                              else math.log2(abs(a)))
                if abs(a) > 1 and b > 0 and b * _base_bits > 1024:
                    raise SahlError(
                        "«**» الناتج كبير قوي (أكبر من أكبر رقم)", line)
                r = a ** b
                if isinstance(r, complex):
                    raise SahlError(
                        "«**» مالهاش ناتج حقيقي للقيم دي", line)
                return int(r) if isinstance(r, float) and r.is_integer() \
                    else r
            if op == "/":
                if b == 0: raise SahlError("قسمة على صفر!", line)
                r = a / b
                return int(r) if isinstance(r, float) and r.is_integer() else r
            if op == "//":
                if b == 0: raise SahlError("قسمة على صفر!", line)
                return a // b
            if op == "%":
                if isinstance(a, str) or isinstance(b, str):
                    raise SahlError(
                        "«%» باقي قسمة للأرقام بس، مش للنصوص", line)
                if b == 0: raise SahlError("قسمة على صفر!", line)
                return a % b
            if op == "==": return self._values_equal(a, b)
            if op == "!=": return not self._values_equal(a, b)
            if op in ("&", "|", "^", "<<", ">>"):
                return self._bitwise(op, a, b, line)
            if op == "<": return a < b
            if op == ">": return a > b
            if op == "<=": return a <= b
            if op == ">=": return a >= b
        except SahlError:
            raise
        except (TypeError, ValueError, OverflowError, ZeroDivisionError):
            raise SahlError(
                f"مش قادر أعمل «{op}» بين {self.value_type_name(a)} "
                f"«{to_text(a)}» و {self.value_type_name(b)} "
                f"«{to_text(b)}»", line)
        raise SahlError(f"عملية مش معروفة: {op}", line)


# ---------- CLI المفسر (موجة 19: هنا مش في cli عشان sahl.py -e
# مايستوردش وحدة المترجم كلها عند بدء التشغيل) ----------
_INTERPRETER_HELP = """مفسر لغة سهل Sahl

الاستخدام:
  python3 sahl.py ملف.sahl        تشغيل ملف (أو مجلد مشروع)
  python3 sahl.py -e "اطبع 1 + 2"  تنفيذ كود مباشر
  python3 sahl.py                  REPL تفاعلي (:help للمساعدة)
  python3 sahl.py --version        الإصدار
  python3 sahl.py --help           المساعدة دي

لأوامر المشاريع والبناء والأدوات: python3 sahlc.py --help"""


def interpreter_main(argv):
    """CLI المفسر: sahl.py [--help | -e كود | ملف] أو REPL."""
    if len(argv) >= 2 and argv[1] in ("--help", "-h", "help"):
        print(_INTERPRETER_HELP)
        return 0
    if "--version" in argv or "-v" in argv:
        from . import __version__
        print(f"Sahl سهل {__version__}")
        return 0
    interp = Interpreter()
    try:
        if len(argv) >= 2 and argv[1] == "-e":
            if len(argv) < 3:
                print("خطأ: -e محتاجة كود بعدها، مثال: "
                      'python3 sahl.py -e "اطبع 1"', file=sys.stderr)
                return 2
            interp.run(argv[2])
        elif len(argv) >= 2 and argv[1].startswith("-"):
            print(f"خيار مش معروف: {argv[1]}\n\n{_INTERPRETER_HELP}",
                  file=sys.stderr)
            return 2
        elif len(argv) >= 2:
            interp.run_file(argv[1])
        else:
            from .repl import run_repl
            return run_repl()
    except SahlError as e:
        print("خطأ في سهل:", e, file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"الملف مش موجود: {argv[1]}", file=sys.stderr)
        return 1
    return 0
