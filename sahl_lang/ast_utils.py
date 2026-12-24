"""أدوات التعامل مع شجرة AST (tuples) من غير ما نعرف تفاصيل المفسر/المولد."""
UI_KINDS = ("heading", "subtitle", "card", "row", "column", "button",
            "spacer", "lottie", "permission", "theme", "animate", "page",
            "navigate", "back", "bottomnav", "tabs", "drawer", "dialog",
            "sheet", "toast", "confirm", "listview", "listitem", "search",
            "avatar", "chip", "divider", "badge", "group", "glass",
            "gradientcard", "liquidglass", "grid", "absolute")
CONTAINER_KINDS = ("card", "row", "column", "animate", "glass", "gradientcard",
                   "liquidglass", "grid", "absolute")

# عمليات المجموعات/النصوص كدوال عضو ومدمجة (1.0): اسم -> عملية قياسية
COLLECTION_METHODS = {
    "حول": "map", "map": "map",
    "صفي": "filter", "filter": "filter",
    "اختزل": "reduce", "reduce": "reduce",
    "اطوي": "fold", "fold": "fold",
    "يوجد": "any", "any": "any",
    "الكل": "all", "all": "all",
    "مرتبة": "sorted", "sorted": "sorted",
    "معكوسة": "reversed", "reversed": "reversed",
    "لكل": "forEach", "forEach": "forEach", "foreach": "forEach",
    "عدد": "count", "count": "count",
    "فريدة": "distinct", "distinct": "distinct",
    "مجموع": "sum", "sum": "sum",
    "متوسط": "avg", "avg": "avg",
    "اول": "first", "أول": "first", "first": "first",
    "اخر": "last", "آخر": "last", "last": "last",
    "فيه": "contains", "يحتوي": "contains", "contains": "contains",
    "وصل": "join", "join": "join",
    "طول": "length", "length": "length",
    "مفاتيح": "keys", "keys": "keys",
    "قيم": "values", "values": "values",
    "كبير": "upper", "upper": "upper",
    "صغير": "lower", "lower": "lower",
    "قص": "trim", "trim": "trim",
    "قسم": "split", "split": "split",
    "يبدأ_ب": "startsWith", "startsWith": "startsWith",
    "ينتهي_ب": "endsWith", "endsWith": "endsWith",
    "استبدل": "replace", "replace": "replace",
}
# الدوال المدمجة العالمية للمجموعات (المستقبل أول معامل)
COLLECTION_BUILTINS = {name: op for name, op in COLLECTION_METHODS.items()
                       if op in ("map", "filter", "reduce", "fold", "any",
                                 "all", "sorted", "reversed", "forEach",
                                 "count", "distinct")}
DECL_KINDS = ("let", "fun", "class", "type_alias")


def stmt_extras(stmt):
    """قاموس الإضافات الاختياري في آخر عقدة صنف/دالة/لامبدا (0.7) أو {}.

    العقد القديمة من غير إضافات تفضل زي ما هي بالظبط (توافق خلفي):
    class = (class, name, body, line[, extras]) حيث extras فيها
    kind/parent/interfaces/type_params/is_abstract/enum_members/data_fields.
    fun = (fun, name, params, body, line[, extras]) حيث extras فيها
    type_params/param_types/return_type/is_async/is_abstract.
    """
    if isinstance(stmt, tuple) and stmt and isinstance(stmt[-1], dict):
        return stmt[-1]
    return {}


def class_kind(stmt):
    return stmt_extras(stmt).get("kind", "class")


def is_const_decl(stmt):
    """هل عقدة let دي تعريف ثابت (ثابت/const) مش متغير؟"""
    return bool(stmt) and stmt[0] == "let" and bool(
        stmt_extras(stmt).get("const"))


def union_parts(hint):
    """«رقم|نص؟» -> (["رقم", "نص"], True)؛ مش اتحاد -> (None, nullable).

    الاتحاد على المستوى الأعلى بس: قائمة<رقم|نص> مش اتحاد خارجي
    (الوسيط نفسه اتحاد وبيتفك لما نفحصه لوحده). ؟ في الآخر أو على
    أي جزء معناها الاتحاد كله يقبل فاضي.
    """
    if not hint or "|" not in hint:
        return None, bool(hint) and (hint.endswith("؟") or hint.endswith("?"))
    parts, depth, cur = [], 0, ""
    for ch in hint:
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        if ch == "|" and depth == 0:
            parts.append(cur.strip()); cur = ""
        else:
            cur += ch
    parts.append(cur.strip())
    if len(parts) < 2:
        return None, hint.endswith("؟") or hint.endswith("?")
    nullable = False
    cleaned = []
    for part in parts:
        if part.endswith("؟") or part.endswith("?"):
            nullable = True
            part = part[:-1].strip()
        cleaned.append(part)
    return cleaned, nullable


def split_type(hint):
    """«صندوق<رقم>؟» -> (الاسم الأساسي، [وسائط النوع]، قابل_للفراغ)."""
    if not hint:
        return None, [], False
    nullable = hint.endswith("؟") or hint.endswith("?")
    core = hint[:-1] if nullable else hint
    if "<" in core and core.endswith(">"):
        base, rest = core.split("<", 1)
        args, depth, cur = [], 0, ""
        for ch in rest[:-1]:
            if ch == "<":
                depth += 1
            elif ch == ">":
                depth -= 1
            if ch in "،," and depth == 0:
                args.append(cur.strip()); cur = ""
            else:
                cur += ch
        if cur.strip():
            args.append(cur.strip())
        return base.strip(), args, nullable
    return core.strip(), [], nullable

# أجزاء الجملة اللي فيها قوائم جمل فرعية، حسب النوع
_CHILD_BLOCKS = {
    "if": (2, 3), "while": (2,), "for_range": (5,), "for_in": (3,),
    "fun": (3,), "class": (2,), "try": (1, 3, 4), "app": (2,),
    "card": (1,), "row": (1,), "column": (1,), "button": (3,),
    "animate": (2,), "page": (3,), "bottomnav": (1,), "tabs": (1,),
    "drawer": (1,), "dialog": (3,), "sheet": (2,), "confirm": (3,),
    "listview": (1,), "listitem": (3,), "chip": (3,),
    "group": (2,), "glass": (2,), "gradientcard": (2,),
    "liquidglass": (2,),
    "grid": (3,), "absolute": (3,),
    "scope": (1,),
}


# موجة D (مراجعة/أداء): فحوص الدلالة والمولد بيمشوا على نفس AST
# عشرات المرات (كل فحص موجة بيعيد المشي)، فنتائج المشي النقية
# بتتكاش بهوية العقدة (id + مرجع للتحقق بـis عشان إعادة استخدام
# id بعد تحرير مايرجعش نتيجة عقدة تانية). AST بعد التحليل ثابت
# بالاتفاق في كل المترجم — اللي بيعدل عقدة لازم يبني عقدة جديدة.
# الكاش محدود وبيتفضى كله عند الامتلاء بدل ما يكبر بلا حد في
# عمليات طويلة (LSP/REPL بيحللوا برامج كتير ورا بعض).
_WALK_CACHE_MAX = 16384
_child_blocks_cache = {}
_stmt_exprs_cache = {}
_walk_exprs_cache = {}
_lambda_presence_cache = {}


def _walk_cache_put(cache, key, ref, value):
    if len(cache) >= _WALK_CACHE_MAX:
        cache.clear()
    cache[key] = (ref, value)
    return value


def child_blocks(stmt):
    """قوائم الجمل الفرعية المباشرة لجملة واحدة."""
    hit = _child_blocks_cache.get(id(stmt))
    if hit is not None and hit[0] is stmt:
        return list(hit[1])
    if stmt[0] == "match":
        out = [case[2] for case in stmt[2]]
    else:
        out = []
        for idx in _CHILD_BLOCKS.get(stmt[0], ()):
            if idx < len(stmt) and isinstance(stmt[idx], list):
                out.append(stmt[idx])
    _walk_cache_put(_child_blocks_cache, id(stmt), stmt, tuple(out))
    return out


def walk_stmts(stmts):
    """يمر على كل الجمل بعمق (الأب قبل الأولاد)."""
    for stmt in stmts:
        if type(stmt) is not tuple or not stmt:
            continue
        yield stmt
        for block in child_blocks(stmt):
            yield from walk_stmts(block)
        # دالة مجهولة جوه تعبير ممكن تحتوي جمل واجهة/رجع — بس
        # أغلب التعبيرات مفيهاش لامبدا أصلاً، فبوابة حضور متكاشة
        # بتختصر مشي _lambda_stmts الكامل على كل تعبير كل مرة
        for expr in stmt_exprs(stmt):
            if _expr_has_lambda(expr):
                yield from _lambda_stmts(expr)


def _expr_has_lambda(expr):
    """هل شجرة التعبير فيها lambda/scope_expr في أي حتة؟ (متكاش)"""
    hit = _lambda_presence_cache.get(id(expr))
    if hit is not None and hit[0] is expr:
        return hit[1]
    found = False
    stack = [expr]
    while stack:
        node = stack.pop()
        if type(node) is not tuple or not node:
            continue
        if node[0] in ("lambda", "scope_expr"):
            found = True
            break
        for part in node[1:]:
            part_type = type(part)
            if part_type is tuple:
                stack.append(part)
            elif part_type is list:
                for item in part:
                    if type(item) is tuple:
                        stack.append(item)
            elif part_type is dict:
                for value in part.values():
                    if type(value) is tuple:
                        stack.append(value)
    return _walk_cache_put(_lambda_presence_cache, id(expr), expr, found)


def _lambda_stmts(expr):
    if type(expr) is not tuple or not expr:
        return
    if expr[0] == "lambda":
        yield from walk_stmts(expr[2])
        return
    if expr[0] == "scope_expr":
        yield from walk_stmts(expr[1])
        return
    for part in expr[1:]:
        part_type = type(part)
        if part_type is dict:
            for value in part.values():
                if type(value) is tuple:
                    yield from _lambda_stmts(value)
        elif part_type is tuple:
            yield from _lambda_stmts(part)
        elif part_type is list:
            for item in part:
                if type(item) is tuple:
                    # أزواج القاموس (مفتاح، قيمة)
                    if len(item) == 2 and type(item[0]) is tuple:
                        yield from _lambda_stmts(item[0])
                        yield from _lambda_stmts(item[1])
                    else:
                        yield from _lambda_stmts(item)


# موجة 19: كان بيتبني قاموس جديد في كل نداء stmt_exprs (أسخن دالة
# في المترجم) — ثابت على مستوى الوحدة دلوقتي.
_STMT_EXPR_IDX = {
    "let": (2,), "print": (), "if": (1,), "while": (1,),
    "for_range": (2, 3, 4), "for_in": (2,), "throw": (1,),
    "return": (1,), "assign": (1, 3), "expr": (1,), "app": (1,),
    "heading": (1,), "subtitle": (1,), "spacer": (1,),
    "lottie": (1,), "permission": (1,), "button": (1, 2),
    "theme": (1,), "animate": (1,), "page": (1, 2), "navigate": (1,),
    "navitem": (1, 2), "dialog": (1, 2), "sheet": (1,), "toast": (1,),
    "confirm": (1, 2), "listitem": (1, 2), "search": (1,),
    "avatar": (1, 2), "chip": (1, 2), "badge": (1,),
    "group": (1,), "glass": (1,), "gradientcard": (1,),
    "liquidglass": (1,), "match": (1,), "cancel": (1,),
    "grid": (1, 2), "absolute": (1, 2),
    # let_multi = (let_multi, نوع_النمط, الأهداف, القيمة, سطر):
    # القيمة في 3 مش 2 (كانت 2 = قائمة الأهداف فبتتفلتر وبتختفي
    # القيمة من كل المشيات والفحوص — موجة D)
    "let_multi": (3,)}


def stmt_exprs(stmt):
    """التعبيرات المباشرة في جملة (من غير نزول لجمل فرعية). متكاشة
    بهوية الجملة؛ بترجع قائمة جديدة كل مرة عشان اللي بينادي
    يقدر يعدل عليها من غير ما يلوث الكاش."""
    hit = _stmt_exprs_cache.get(id(stmt))
    if hit is not None and hit[0] is stmt:
        return list(hit[1])
    exprs = _stmt_exprs_uncached(stmt)
    _walk_cache_put(_stmt_exprs_cache, id(stmt), stmt, tuple(exprs))
    return exprs


def _stmt_exprs_uncached(stmt):
    kind = stmt[0]
    idx = _STMT_EXPR_IDX.get(kind, ())
    exprs = [stmt[i] for i in idx
             if i < len(stmt) and type(stmt[i]) is tuple]
    if kind == "print":
        exprs += list(stmt[1])
    if kind == "assign_multi":
        exprs += list(stmt[1]) + list(stmt[2] or [])
    if kind == "assign_chain":  # (assign_chain, أهداف, قيمة, سطر) موجة M
        exprs += list(stmt[1]) + [stmt[2]]
    if kind == "assign_pattern":  # (assign_pattern, نمط, قيمة, سطر)
        def _targets(pattern):
            for target, _key, _rest in pattern[2]:
                if target is None:
                    continue
                if target[0] == "ptarget":
                    yield from _targets(target)
                else:
                    yield target
        exprs += list(_targets(stmt[1])) + [stmt[2]]
    if kind == "match":
        for _patterns, guard, _body in stmt[2]:
            if guard is not None:
                exprs.append(guard)
    if kind == "class":
        for _mname, mvalue in stmt_extras(stmt).get("enum_members", []):
            if mvalue is not None:
                exprs.append(mvalue)
    if type(stmt[-1]) is dict:  # إضافات: افتراضيات/تعليقات بس
        extras = stmt[-1]
        defaults = extras.get("param_defaults")
        if defaults:
            exprs += list(defaults.values())
        for _aname, aargs, akwargs, _aline in extras.get("annotations", []):
            exprs += list(aargs) + list(akwargs.values())
    return exprs


def walk_exprs(node):
    """يمر على تعبير وكل تعبيراته الفرعية (الأب قبل الأولاد).

    بترجع tuple متكاش بهوية العقدة (موجة D): فحوص كتير بتمشي
    على نفس التعبير، وإعادة بناء مولد متداخل كل مرة كانت أسخن
    تكلفة في analyze. التكرار الداخلي بيعدي على المولد غير
    المتكاش عشان الكاش يفضل لجذور التعبيرات اللي الفحوص
    بتطلبها فعلاً، مش لكل عقدة فرعية."""
    if type(node) is not tuple or not node:
        return ()
    hit = _walk_exprs_cache.get(id(node))
    if hit is not None and hit[0] is node:
        return hit[1]
    result = tuple(_walk_exprs_uncached(node))
    return _walk_cache_put(_walk_exprs_cache, id(node), node, result)


def _walk_exprs_uncached(node):
    """يمر على تعبير وكل تعبيراته الفرعية."""
    if type(node) is not tuple or not node:
        return
    yield node
    if node[0] in ("call", "safe_call"):
        yield from _walk_exprs_uncached(node[1])
        for arg in node[2]:
            yield from _walk_exprs_uncached(arg)
        if len(node) > 5 and isinstance(node[5], dict):
            for arg in node[5].values():
                yield from _walk_exprs_uncached(arg)
        return
    if node[0] == "interp":
        for part in node[1]:
            if isinstance(part, tuple):
                yield from _walk_exprs_uncached(part)
        return
    if node[0] == "match_expr":
        yield from _walk_exprs_uncached(node[1])
        for patterns, guard, result in node[2]:
            for pattern in patterns:
                if pattern[0] == "lit":
                    yield from _walk_exprs_uncached(pattern[1])
            if guard is not None:
                yield from _walk_exprs_uncached(guard)
            yield from _walk_exprs_uncached(result)
        return
    if node[0] == "scope_expr":
        for inner in walk_stmts(node[1]):
            for expr in stmt_exprs(inner):
                yield from walk_exprs(expr)
        return
    if node[0] == "lambda":
        for default in stmt_extras(node).get("param_defaults", {}).values():
            yield from _walk_exprs_uncached(default)
        for inner in walk_stmts(node[2]):
            for expr in stmt_exprs(inner):
                yield from walk_exprs(expr)
        return
    for part in node[1:]:
        part_type = type(part)
        if part_type is dict:
            for value in part.values():
                if type(value) is tuple:
                    yield from _walk_exprs_uncached(value)
            continue
        if part_type is tuple:
            yield from _walk_exprs_uncached(part)
        elif part_type is list:
            for item in part:
                if type(item) is tuple and len(item) == 2 \
                        and type(item[0]) is tuple:
                    yield from _walk_exprs_uncached(item[0])
                    yield from _walk_exprs_uncached(item[1])
                elif type(item) is tuple:
                    yield from _walk_exprs_uncached(item)


def stmt_line(stmt):
    """رقم سطر الجملة (آخر عنصر int في أغلب الجمل)."""
    for part in reversed(stmt):
        if isinstance(part, int):
            return part
    return None


def top_level_declarations(stmts):
    """[(النوع، الاسم، السطر)] للتعريفات المباشرة في المستوى الأعلى."""
    out = []
    for stmt in stmts:
        if stmt[0] in DECL_KINDS:
            out.append((stmt[0], stmt[1], stmt_line(stmt)))
    return out


def app_blocks(stmts):
    return [s for s in stmts if s[0] == "app"]


def app_name_of(stmts, default=None):
    for stmt in app_blocks(stmts):
        if stmt[1][0] == "str":
            return stmt[1][1]
    return default


def contains_ui(stmts):
    """هل قائمة الجمل فيها عناصر واجهة (مكون بصري)؟"""
    return any(s[0] in UI_KINDS for s in walk_stmts(stmts))


def component_functions(stmts):
    """أسماء الدوال اللي جسمها فيه واجهة (مكونات قابلة لإعادة الاستخدام)."""
    return [s[1] for s in walk_stmts(stmts)
            if s[0] == "fun" and s[3] and contains_ui(s[3])]


def icon_names(stmts):
    """أسماء الأيقونات الحرفية المستخدمة في أزرار الواجهة."""
    icons = []
    for stmt in walk_stmts(stmts):
        if stmt[0] == "button" and stmt[2] is not None and stmt[2][0] == "str":
            if stmt[2][1] not in icons:
                icons.append(stmt[2][1])
    return icons


def literal_type(expr):
    """نوع سهل لقيمة حرفية، أو None لو مش حرفية."""
    if not isinstance(expr, tuple) or not expr:
        return None
    return {"num": "رقم", "str": "نص", "interp": "نص", "bool": "منطقي",
            "list": "قائمة", "dict": "قاموس", "set": "طقم",
            "null": "فاضي",
            "range": "مدى"}.get(expr[0])


# ---------- مولدات كسولة (موجة 31): ولد/yield ----------
# عقدة التعبير: ("yield", قيمة|None, سطر, من؟) — «ولد من ق» تفويض.
# كجملة بتتغلف ("expr", عقدة_ولد, سطر) زي أي تعبير، فالمشي العام
# بيشوفها من غير نوع جملة جديد.
_YIELD_BARRIER_STMTS = frozenset(
    ("fun", "class"))  # جسمهم مولد/سياق مستقل، مش بتاع اللي بره
_YIELD_UI_STMTS = frozenset(UI_KINDS) | {"app"}


def _yield_in_expr(node):
    """هل التعبير فيه ولد بتاع الدالة الحالية (مش لامبدا داخلية)؟"""
    if type(node) is not tuple or not node:
        return False
    kind = node[0]
    if kind == "yield":
        return True
    if kind == "lambda":
        return False  # اللامبدا مولدها لوحدها لو فيها ولد
    if kind == "scope_expr":
        return body_is_generator(node[1])
    if kind == "match_expr":
        if _yield_in_expr(node[1]):
            return True
        return any((guard is not None and _yield_in_expr(guard))
                   or _yield_in_expr(result)
                   for _p, guard, result in node[2])
    for part in node[1:]:
        if type(part) is tuple and _yield_in_expr(part):
            return True
        if type(part) is list:
            for item in part:
                if type(item) is tuple:
                    if len(item) == 2 and type(item[0]) is tuple:
                        if _yield_in_expr(item[0]) or \
                                _yield_in_expr(item[1]):
                            return True
                    elif _yield_in_expr(item):
                        return True
        elif type(part) is dict:
            # إضافات عقدة (افتراضيات/تعليقات): مش جسم الدالة الحالية
            continue
    return False


def body_is_generator(body):
    """هل جسم دالة/لامبدا فيه «ولد» بتاعه هو (فيخليه مولد كسول)؟

    ماينزلش لدالة/صنف/لامبدا داخلية (كل واحد مولده لوحده)، ولا
    لكتل واجهة (زر/صفحة: رد نداء مؤجل، ولد فيها خطأ دلالي)،
    وبينزل لنطاق_متزامن وطابق وحلقات وحاول عادي.
    """
    for stmt in body or ():
        if type(stmt) is not tuple or not stmt:
            continue
        kind = stmt[0]
        if kind in _YIELD_BARRIER_STMTS or kind in _YIELD_UI_STMTS:
            continue
        if kind == "match":
            if _yield_in_expr(stmt[1]):
                return True
            for _patterns, guard, case_body in stmt[2]:
                if guard is not None and _yield_in_expr(guard):
                    return True
                if body_is_generator(case_body):
                    return True
            continue
        for expr in stmt_exprs(stmt):
            if _yield_in_expr(expr):
                return True
        for block in child_blocks(stmt):
            if body_is_generator(block):
                return True
    return False


def find_stray_yields(stmts, in_generator=False):
    """[(سطر، سبب)] لولد في مكان غلط: بره دالة مولدة، أو جوه واجهة،
    أو في افتراضية معامل. الدالة/اللامبدا اللي فيها ولد سياق مولد
    صحيح لأولادها المباشرين بس."""
    out = []

    def expr_yields(node):
        if type(node) is not tuple or not node:
            return
        if node[0] == "yield":
            yield node
            if node[1] is not None:
                yield from expr_yields(node[1])
            return
        if node[0] == "lambda":
            for default in stmt_extras(node).get(
                    "param_defaults", {}).values():
                for bad in expr_yields(default):
                    out.append((bad[2], "default"))
            out.extend(find_stray_yields(
                node[2], in_generator=body_is_generator(node[2])))
            return
        if node[0] == "scope_expr":
            out.extend(find_stray_yields(node[1],
                                         in_generator=in_generator))
            return
        if node[0] == "match_expr":
            yield from expr_yields(node[1])
            for _p, guard, result in node[2]:
                if guard is not None:
                    yield from expr_yields(guard)
                yield from expr_yields(result)
            return
        for part in node[1:]:
            if type(part) is tuple:
                yield from expr_yields(part)
            elif type(part) is list:
                for item in part:
                    if type(item) is tuple:
                        if len(item) == 2 and type(item[0]) is tuple:
                            yield from expr_yields(item[0])
                            yield from expr_yields(item[1])
                        else:
                            yield from expr_yields(item)

    def visit(block, gen_ctx, ui_ctx=False):
        for stmt in block or ():
            if type(stmt) is not tuple or not stmt:
                continue
            kind = stmt[0]
            if kind == "fun":
                extras = stmt_extras(stmt)
                for default in extras.get("param_defaults",
                                          {}).values():
                    for bad in expr_yields(default):
                        out.append((bad[2], "default"))
                if stmt[3] is not None:
                    visit(stmt[3],
                          gen_ctx=body_is_generator(stmt[3]))
                continue
            if kind == "class":
                for member in stmt[2]:
                    visit([member], gen_ctx=False)
                continue
            here_ui = ui_ctx or kind in _YIELD_UI_STMTS
            for expr in stmt_exprs(stmt):
                for bad in expr_yields(expr):
                    if here_ui:
                        out.append((bad[2], "ui"))
                    elif not gen_ctx:
                        out.append((bad[2], "outside"))
            if kind == "match":
                for _p, guard, case_body in stmt[2]:
                    if guard is not None:
                        for bad in expr_yields(guard):
                            if here_ui:
                                out.append((bad[2], "ui"))
                            elif not gen_ctx:
                                out.append((bad[2], "outside"))
                    visit(case_body, gen_ctx, here_ui)
                continue
            for child in child_blocks(stmt):
                visit(child, gen_ctx, here_ui)

    visit(stmts, in_generator)
    return out
