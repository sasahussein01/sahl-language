"""فحص دلالي (semantic): أسماء مكررة، استيراد مجهول، قواعد تطبيق/صفحات، أنواع، سمة/حركة."""
import re

from .ast_utils import (COLLECTION_BUILTINS, app_blocks,
                        body_is_generator, child_blocks,
                        find_stray_yields, is_const_decl, literal_type,
                        split_type, stmt_exprs, union_parts,
                        stmt_extras, stmt_line, top_level_declarations,
                        walk_exprs, walk_stmts)
from .errors import SahlError, did_you_mean
from .stdlib_registry import STDLIB_MODULES, is_stdlib_module
from .wave11_lang import check_wave11
from .wave13_design import check_wave13
from .wave15_ui import check_wave15
from .wave20_libs import check_wave20
from .wave21_media import check_wave21
from .wave22_security import check_wave22
from .wave23_ai_web import check_wave23
from .wave26_adaptive import check_wave26
from .wave27_arch import check_wave27
from .wave37_design import check_wave37
from .wave38_android import check_wave38
from .wave39_android import check_wave39
from .wave40_android import check_wave40
from .wave41_android import check_wave41
from .wave42_android import check_wave42
from .wave43_android import check_wave43
from .wave_s import check_wave_s
from .wave_e import check_wave_e
from .wave_g import check_wave_g
from .wave_j import check_wave_j
from .wave_p import check_wave_p
from .wave_v import check_wave_v
from .wave_y import check_wave_y
from .wave_ab_android import check_wave_ab
from .wave_ae_android import check_wave_ae
from .wave_ah_android import check_wave_ah
from .wave_ak_android import check_wave_ak
from .wave_an_android import check_wave_an
from .wave_aq_android import check_wave_aq
from .wave_at_android import check_wave_at
from .wave_aw_android import check_wave_aw
from .wave_az_android import check_wave_az
from .wave_bc_android import check_wave_bc
from .wave_bf_android import check_wave_bf
from .wave_bk_android import check_wave_bk
from .wave_bn_android import check_wave_bn
from .wave_bs_android import check_wave_bs
from .wave_bx_android import check_wave_bx
from .wave_cf_android import check_wave_cf
from .wave_cp_android import check_wave_cp
from .wave_ct_android import check_wave_ct
from .wave_cz_android import check_wave_cz
from .wave_df_android import check_wave_df
from .wave_dj_android import check_wave_dj
from .wave_do_android import check_wave_do
from .wave_dt_android import check_wave_dt
from .wave_dy_android import check_wave_dy
from .wave_ed_android import check_wave_ed
from .wave_ej_android import check_wave_ej
from .wave_m import check_wave_m

KNOWN_TYPES = {"رقم", "نص", "منطقي", "قائمة", "قاموس", "فاضي", "اي", "أي",
               "عنصر", "مدى", "دالة", "number", "string", "bool", "list",
               "dict", "any", "range", "function", "طقم", "set",
               # تزامن منظم: مهمة<رقم>، قناة<نص>، تدفق<رقم>
               "مهمة", "قناة", "تدفق", "مستقبل",
               "task", "channel", "flow", "future", "نتيجة", "result",
               "مولد", "generator", "مولد_غير_متزامن",
               "async_generator"}
_TYPE_ALIASES = {"number": "رقم", "string": "نص", "bool": "منطقي",
                 "list": "قائمة", "dict": "قاموس", "any": "اي",
                 "set": "طقم", "range": "مدى", "generator": "مولد",
                 "async_generator": "مولد_غير_متزامن"}
THEME_NAMES = ("sage", "night", "sand", "ocean", "هادي", "ليلي", "رملي", "بحري",
               "mono-light", "mono-dark", "ابيض", "أبيض", "اسود", "أسود",
               "aurora-light", "aurora-dark", "نور", "نور_داكن",
               "calm-light", "calm-dark", "هادي_فاتح", "هادي_داكن",
               "فاتح_مخصص", "داكن_مخصص",
               # ألوان نظام ديناميكية Material You (1.0)
               "dynamic", "dynamic-dark", "system",
               "ديناميكي", "ديناميكي_داكن", "ألوان_النظام", "الوان_النظام", "نظام")
ANIMATION_KINDS = ("ظهور", "انزلاق", "نبض", "تكبير", "دوران", "اهتزاز",
                   "fade", "slide", "pulse", "zoom", "rotate", "shake")
THEME_KEYS = {"accent", "background", "surface", "text", "لون_اساسي", "خلفية", "سطح", "نص"}
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")


def is_file_import(name):
    return "/" in name or "\\" in name or name.endswith(".sahl")


def _check_declarations(stmts, errors, scope_label):
    seen = {}
    decls = [(s[0], s[1], stmt_line(s)) for s in stmts
             if s[0] in ("let", "class", "type_alias")
             or (s[0] == "fun"
                 and not stmt_extras(s).get("receiver_type"))]
    for s in stmts:
        if s[0] == "let_multi":
            decls += [("let_multi", name, stmt_line(s))
                      for name, _k, _r in s[2] if name]
    for kind, name, line in decls:
        if name in seen:
            errors.append(SahlError(
                f"اسم مكرر في {scope_label}: «{name}» معرف قبل كده (سطر {seen[name]})", line))
        else:
            seen[name] = line
    return seen


def _collect_declarations(stmts, imported_stmts=None):
    """أصناف/واجهات/تعدادات وأسماء أنواع ودوال معلنة (للفحص الدلالي)."""
    classes, aliases, functions, type_params = {}, {}, {}, set()
    groups = [stmts] + list(imported_stmts or [])
    for group in groups:
        for stmt in walk_stmts(group):
            if stmt[0] == "class":
                classes.setdefault(stmt[1], stmt)
                type_params.update(stmt_extras(stmt).get("type_params", []))
            elif stmt[0] == "type_alias":
                aliases.setdefault(stmt[1], stmt[2])
            elif stmt[0] == "fun":
                if not stmt_extras(stmt).get("receiver_type"):
                    functions.setdefault(stmt[1], stmt)
                type_params.update(stmt_extras(stmt).get("type_params", []))
    return classes, aliases, functions, type_params


def _type_known(hint, classes, aliases, type_params):
    parts, _nullable = union_parts(hint)
    if parts:
        return all(_type_known(part, classes, aliases, type_params)
                   for part in parts)
    base, args, _nullable = split_type(hint)
    if base not in KNOWN_TYPES and base not in classes and base not in aliases \
            and base not in type_params:
        return False
    return all(_type_known(a, classes, aliases, type_params) for a in args)


def _check_hint(hint, line, errors, classes, aliases, type_params):
    if hint and not _type_known(hint, classes, aliases, type_params):
        parts, _n = union_parts(hint)
        unknown = [part for part in parts or [hint]
                   if not _type_known(part, classes, aliases, type_params)]
        base = split_type(unknown[0] if unknown else hint)[0]
        errors.append(SahlError(
            f"نوع مش معروف: «{hint}»"
            + did_you_mean(base, KNOWN_TYPES | set(classes) | set(aliases)
                           | set(type_params))
            + " — المتاح: رقم، نص، منطقي، قائمة، قاموس، مهمة، قناة، تدفق، "
            "اي، أو صنف/واجهة/تعداد/اسم_نوع معرف، و؟ للفراغ (نص؟)", line))


def _check_types_and_params(stmts, errors, decls=None):
    classes, aliases, _functions, type_params = decls or _collect_declarations(stmts)
    for stmt in walk_stmts(stmts):
        if stmt[0] == "let" and len(stmt) > 4 and stmt[4]:
            hint = stmt[4]
            _check_hint(hint, stmt_line(stmt), errors, classes, aliases, type_params)
            if stmt[2] is not None:
                got = literal_type(stmt[2])
                resolved, seen_alias = hint, set()
                while True:
                    b, _a, _n = split_type(resolved)
                    if b in aliases and b not in seen_alias:
                        seen_alias.add(b)
                        target = aliases[b]
                        resolved = target + ("؟" if _n and not
                                             target.endswith("؟") else "")
                    else:
                        break
                parts, nullable = union_parts(resolved)
                wants = []
                for part in parts or [resolved]:
                    b, _a, n = split_type(part)
                    wants.append(_TYPE_ALIASES.get(b, b))
                    nullable = nullable or n
                if got and not any(w in ("اي", "أي", "عنصر") or got == w
                                   for w in wants) \
                        and not (got == "فاضي" and nullable):
                    errors.append(SahlError(
                        f"النوع غلط: «{stmt[1]}» مستني «{hint}» بس جاله «{got}»",
                        stmt_line(stmt)))
        if stmt[0] == "fun":
            params = stmt[2]
            if len(set(params)) != len(params):
                errors.append(SahlError(
                    f"معاملات مكررة في الدالة «{stmt[1]}»", stmt_line(stmt)))
            extras = stmt_extras(stmt)
            for hint in list(extras.get("param_types", {}).values()) + \
                    ([extras["return_type"]] if extras.get("return_type") else []):
                _check_hint(hint, stmt_line(stmt), errors, classes, aliases,
                            type_params)
            tp = extras.get("type_params", [])
            if len(set(tp)) != len(tp):
                errors.append(SahlError(
                    f"معاملات نوع مكررة في الدالة «{stmt[1]}»", stmt_line(stmt)))
            for bound in extras.get("type_bounds", {}).values():
                _check_hint(bound, stmt_line(stmt), errors, classes, aliases,
                            type_params)
            if extras.get("receiver_type"):
                _check_hint(extras["receiver_type"], stmt_line(stmt), errors,
                            classes, aliases, type_params)
            # قيمة افتراضية حرفية مخالفة لنوع المعامل
            for pname, default in extras.get("param_defaults", {}).items():
                hint = extras.get("param_types", {}).get(pname)
                got = literal_type(default)
                if hint and got:
                    parts, nullable = union_parts(hint)
                    wants = []
                    for part in parts or [hint]:
                        b, _a, n = split_type(part)
                        wants.append(_TYPE_ALIASES.get(b, b))
                        nullable = nullable or n
                    if not any(w in ("اي", "أي", "عنصر") or got == w
                               for w in wants) \
                            and not (got == "فاضي" and nullable):
                        errors.append(SahlError(
                            f"القيمة الافتراضية للمعامل «{pname}» في "
                            f"«{stmt[1]}» نوعها «{got}» بس المعامل «{hint}»",
                            stmt_line(stmt)))
        if stmt[0] == "type_alias":
            _check_hint(stmt[2], stmt_line(stmt), errors, classes, aliases,
                        type_params)
            if stmt[1] in KNOWN_TYPES:
                errors.append(SahlError(
                    f"اسم_نوع «{stmt[1]}» بيصطدم بنوع أساسي", stmt_line(stmt)))


def _class_methods(stmt):
    return {m[1]: m for m in stmt[2] if m[0] == "fun"}


def _check_classes(stmts, errors, decls):
    classes, _aliases, functions, _tp = decls

    def extras_of(name):
        return stmt_extras(classes[name]) if name in classes else {}

    def kind_of(name):
        return extras_of(name).get("kind", "class")

    def ancestors(name):
        out, seen, cur = [], set(), extras_of(name).get("parent")
        while cur and cur in classes and cur not in seen:
            seen.add(cur)
            out.append(cur)
            cur = extras_of(cur).get("parent")
        return out

    def all_interfaces(name):
        out, seen = [], set()

        def visit(iface):
            if iface in seen or iface not in classes:
                return
            seen.add(iface)
            out.append(iface)
            for parent_iface in extras_of(iface).get("interfaces", []):
                visit(parent_iface)

        for cls_name in [name] + ancestors(name):
            for iface in extras_of(cls_name).get("interfaces", []):
                visit(iface)
        return out

    for stmt in walk_stmts(stmts):
        if stmt[0] == "match":
            _check_match(stmt, errors, classes)
        # عدد وسائط النوع في نداء عام: صندوق<رقم>(...) / هوية<نص>(...)
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] in ("call", "safe_call") and len(node) > 4 \
                        and node[4] and node[1][0] == "var":
                    target = classes.get(node[1][1]) or functions.get(node[1][1])
                    if target is not None:
                        want = len(stmt_extras(target).get("type_params", []))
                        if len(node[4]) != want:
                            errors.append(SahlError(
                                f"«{node[1][1]}» بياخد {want} معامل نوع، "
                                f"جاله {len(node[4])}", stmt_line(stmt)))
        if stmt[0] != "class":
            continue
        name, extras, line = stmt[1], stmt_extras(stmt), stmt_line(stmt)
        kind = extras.get("kind", "class")
        tp = extras.get("type_params", [])
        if len(set(tp)) != len(tp):
            errors.append(SahlError(f"معاملات نوع مكررة في «{name}»", line))
        parent = extras.get("parent")
        if parent:
            if kind == "enum":
                errors.append(SahlError(f"التعداد «{name}» ماينفعش يرث", line))
            elif parent not in classes:
                errors.append(SahlError(
                    f"الأب «{parent}» مش معرف — عرفه قبل «{name}» أو استورده", line))
            elif kind_of(parent) in ("interface", "enum"):
                errors.append(SahlError(
                    f"ماينفعش ترث من «{parent}» — الواجهة بتتنفذ بـ ينفذ", line))
            if name in ancestors(name):
                errors.append(SahlError(f"وراثة دائرية حوالين «{name}»", line))
        for iface in extras.get("interfaces", []):
            if iface not in classes:
                errors.append(SahlError(
                    f"الواجهة «{iface}» مش معرفة — عرفها قبل «{name}» أو استوردها",
                    line))
            elif kind_of(iface) != "interface":
                errors.append(SahlError(f"«{iface}» مش واجهة عشان تتنفذ بـ ينفذ", line))
        # أعضاء مكررة
        member_names = [m[1] for m in stmt[2] if m[0] in ("let", "fun")]
        for mname in sorted({m for m in member_names if member_names.count(m) > 1}):
            errors.append(SahlError(f"عضو مكرر في «{name}»: «{mname}»", line))
        if kind == "enum":
            members = [m for m, _v in extras.get("enum_members", [])]
            if not members:
                errors.append(SahlError(f"التعداد «{name}» فاضي", line))
            for mname in sorted({m for m in members if members.count(m) > 1}):
                errors.append(SahlError(f"عضو تعداد مكرر في «{name}»: «{mname}»", line))
        if kind == "data" and any(m[0] == "fun" and m[1] in ("انشئ", "بناء")
                                  for m in stmt[2]):
            errors.append(SahlError(
                f"صنف_بيانات «{name}» بيتبني من حقوله — مفيهوش انشئ", line))
        # فرض المجرد/الواجهات على الأصناف الخرسانية
        if kind in ("class", "data") and not extras.get("is_abstract"):
            own = _class_methods(stmt)
            for mname, method in own.items():
                if stmt_extras(method).get("is_abstract") or method[3] is None:
                    errors.append(SahlError(
                        f"الدالة المجردة «{mname}» في صنف مش مجرد «{name}» — "
                        f"خليه مجرد صنف أو اديها جسم", line))
            required = {}
            for anc in ancestors(name):
                for mname, method in _class_methods(classes[anc]).items():
                    if stmt_extras(method).get("is_abstract") or method[3] is None:
                        required.setdefault(mname, method)
            for iface in all_interfaces(name):
                for mname, method in _class_methods(classes[iface]).items():
                    if stmt_extras(method).get("is_abstract") or method[3] is None:
                        required.setdefault(mname, method)
            implemented = dict(own)
            for anc in ancestors(name):
                for mname, method in _class_methods(classes[anc]).items():
                    implemented.setdefault(mname, method)
            for iface in all_interfaces(name):
                for mname, method in _class_methods(classes[iface]).items():
                    if method[3] is not None:
                        implemented.setdefault(mname, method)
            for mname, decl in sorted(required.items()):
                impl = implemented.get(mname)
                if impl is None or impl[3] is None:
                    errors.append(SahlError(
                        f"الصنف «{name}» ناقصه تنفيذ «{mname}» "
                        f"(من واجهة أو صنف مجرد)", line))
                elif len(impl[2]) != len(decl[2]):
                    errors.append(SahlError(
                        f"تنفيذ «{mname}» في «{name}» بياخد {len(impl[2])} معامل "
                        f"بس الإعلان بياخد {len(decl[2])}", line))
        # انشئ الابن لازم ينادي الأب(...) لو الأب عنده انشئ بمعاملات
        if kind == "class" and parent in classes:
            own_init = _class_methods(stmt).get("انشئ") or \
                _class_methods(stmt).get("بناء")
            parent_init = _class_methods(classes[parent]).get("انشئ") or \
                _class_methods(classes[parent]).get("بناء")
            if own_init is not None and parent_init is not None and parent_init[2]:
                calls_super = any(
                    node[0] == "call" and node[1][0] == "var"
                    and node[1][1] in ("الأب", "فوق", "super")
                    for inner in walk_stmts(own_init[3] or [])
                    for expr in stmt_exprs(inner)
                    for node in walk_exprs(expr))
                if not calls_super:
                    errors.append(SahlError(
                        f"انشئ «{name}» لازم تنادي الأب(...) عشان الأب "
                        f"«{parent}» يتبني", line))


def _check_match(stmt, errors, classes):
    seen_catch_all = False
    for patterns, _guard, _body in stmt[2]:
        if seen_catch_all:
            errors.append(SahlError(
                "حالة بعد حالة شاملة (_ أو ربط) مش هتتوصل أبداً", stmt_line(stmt)))
        for pattern in patterns:
            if pattern[0] in ("wildcard", "var") and _guard is None:
                seen_catch_all = True
            if pattern[0] == "enum" and pattern[1] in classes:
                members = [m for m, _v in
                           stmt_extras(classes[pattern[1]]).get("enum_members", [])]
                if members and pattern[2] not in members:
                    errors.append(SahlError(
                        f"التعداد «{pattern[1]}» مفيهوش عضو «{pattern[2]}»",
                        stmt_line(stmt)))


def _is_subtype_name(arg, bound, classes, aliases):
    """هل اسم نوع arg يحقق حد bound دلالياً؟"""
    def resolve(hint):
        for _ in range(10):
            base, _a, _n = split_type(hint)
            if base in aliases:
                hint = aliases[base]
            else:
                return hint
        return hint
    abase, _aa, _an = split_type(resolve(arg))
    bbase, _ba, _bn = split_type(resolve(bound))
    abase = _TYPE_ALIASES.get(abase, abase)
    bbase = _TYPE_ALIASES.get(bbase, bbase)
    if bbase in ("اي", "أي", "عنصر"):
        return True
    if abase in ("اي", "أي", "عنصر"):
        return False
    if abase == bbase:
        return True
    if abase not in classes or bbase not in classes:
        return False
    # أسلاف وواجهات abase
    seen, stack = set(), [abase]
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in classes:
            continue
        seen.add(cur)
        extras = stmt_extras(classes[cur])
        if extras.get("parent"):
            stack.append(extras["parent"])
        stack += extras.get("interfaces", [])
    return bbase in seen


def _ambiguous_call_names(stmts):
    """أسماء ماينفعش فحص ندائها ساكناً بسجل عالمي بالاسم (موجة 19):
    دالة/صنف بنفس الاسم في نطاقات مختلفة (دالة داخلية في دالتين)،
    أو اسم مظلل بمتغير/معامل/ربط في أي نطاق (معامل اسمه زي دالة
    عامة وبيتنادى كدالة). الفحص الساكن كان بيحكم بتوقيع أول تعريف
    ويرفض برامج سليمة؛ الأسماء دي بتتساب لفحص وقت التشغيل (المفسر
    وJava بيتحققوا من العدد والمسماة عند النداء نفسه)."""
    counts, shadows = {}, set()
    for stmt in walk_stmts(stmts):
        kind = stmt[0]
        if kind in ("fun", "class"):
            if not stmt_extras(stmt).get("receiver_type"):
                counts[stmt[1]] = counts.get(stmt[1], 0) + 1
            if kind == "fun":
                shadows.update(stmt[2])
        elif kind == "let":
            shadows.add(stmt[1])
        elif kind == "let_multi":
            shadows.update(t[0] for t in stmt[2] if t[0])
        elif kind in ("for_range", "for_in"):
            shadows.add(stmt[1])
        elif kind == "try" and stmt[2]:
            shadows.add(stmt[2])
        elif kind == "match":
            for patterns, _guard, _body in stmt[2]:
                for pattern in patterns:
                    if pattern[0] == "var":
                        shadows.add(pattern[1])
                    elif pattern[0] == "type" and len(pattern) > 2:
                        shadows.add(pattern[2])
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] == "lambda":
                    shadows.update(node[1])
                elif node[0] == "match_expr":
                    for patterns, _guard, _result in node[2]:
                        for pattern in patterns:
                            if pattern[0] == "var":
                                shadows.add(pattern[1])
                            elif pattern[0] == "type" and len(pattern) > 2:
                                shadows.add(pattern[2])
    return {name for name, count in counts.items()
            if count > 1 or name in shadows}


def _check_v10(stmts, errors, decls):
    """فحوص 1.0: مسماة/افتراضية، حدود عامة، مختوم، امتدادات، طابق شامل."""
    classes, aliases, functions, _tp = decls
    ambiguous_calls = _ambiguous_call_names(stmts)
    nested_of = {}
    for stmt in walk_stmts(stmts):
        if stmt[0] == "class":
            for member in stmt[2]:
                if member[0] == "class":
                    nested_of[member[1]] = stmt[1]
    direct_children = {}
    for cname, cstmt in classes.items():
        parent = stmt_extras(cstmt).get("parent")
        if parent:
            direct_children.setdefault(parent, set()).add(cname)

    def check_hint_bounds(hint, line):
        if not hint:
            return
        base, args, _n = split_type(hint)
        if base in classes and args:
            extras = stmt_extras(classes[base])
            bounds = extras.get("type_bounds", {})
            for param, arg in zip(extras.get("type_params", []), args):
                if param in bounds and not _is_subtype_name(
                        arg, bounds[param], classes, aliases):
                    errors.append(SahlError(
                        f"معامل النوع «{param}» في «{base}» لازم يرث "
                        f"«{bounds[param]}» بس جاله «{arg}»", line))
        for arg in args:
            check_hint_bounds(arg, line)

    def check_match_cases(cases, line):
        # شمولية المختوم: حالات أنواع أبناء مختوم من غير شاملة
        covered, sealed_name, has_catch_all, only_sealed_types = \
            set(), None, False, True
        for patterns, guard, _body in cases:
            for pattern in patterns:
                if pattern[0] in ("wildcard", "var") and guard is None:
                    has_catch_all = True
                elif pattern[0] == "type":
                    for sname, sstmt in classes.items():
                        if stmt_extras(sstmt).get("is_sealed") and \
                                pattern[1] in direct_children.get(sname, set()):
                            sealed_name = sname
                            if guard is None:
                                covered.add(pattern[1])
                            break
                    else:
                        only_sealed_types = False
                else:
                    only_sealed_types = False
        if sealed_name and only_sealed_types and not has_catch_all:
            missing = sorted(direct_children.get(sealed_name, set()) - covered)
            if missing:
                errors.append(SahlError(
                    f"طابق على المختوم «{sealed_name}» ناقصه حالات: "
                    f"{'، '.join(missing)} (أو ضيف حالة _ شاملة)", line))

    # امتدادات: مكانها وتكرارها
    allowed_ids = {id(s) for s in stmts}
    for app in app_blocks(stmts):
        allowed_ids.update(id(s) for s in app[2])
    seen_extensions = {}
    for stmt in walk_stmts(stmts):
        if stmt[0] == "fun" and stmt_extras(stmt).get("receiver_type"):
            receiver = stmt_extras(stmt)["receiver_type"]
            key = (receiver, stmt[1])
            if key in seen_extensions:
                errors.append(SahlError(
                    f"دالة الامتداد «{receiver}.{stmt[1]}» معرفة قبل كده "
                    f"(سطر {seen_extensions[key]})", stmt_line(stmt)))
            seen_extensions[key] = stmt_line(stmt)
            if id(stmt) not in allowed_ids:
                errors.append(SahlError(
                    "دالة الامتداد بتتعرف في المستوى الأعلى أو جوه تطبيق بس",
                    stmt_line(stmt)))

    for stmt in walk_stmts(stmts):
        line = stmt_line(stmt)
        extras = stmt_extras(stmt)
        for bound in extras.get("type_bounds", {}).values():
            check_hint_bounds(bound, line)
        if stmt[0] == "let" and len(stmt) > 4:
            check_hint_bounds(stmt[4], line)
        if stmt[0] == "fun":
            for hint in list(extras.get("param_types", {}).values()) + \
                    ([extras["return_type"]] if extras.get("return_type") else []):
                check_hint_bounds(hint, line)
        if stmt[0] == "match":
            check_match_cases(stmt[2], line)
        if stmt[0] == "class":
            name, kind = stmt[1], extras.get("kind", "class")
            for member in stmt[2]:
                if member[0] == "let" and len(member) > 4:
                    check_hint_bounds(member[4], line)
            if extras.get("is_sealed"):
                permitted = extras.get("permitted", [])
                nested = [m[1] for m in stmt[2] if m[0] == "class"]
                children = direct_children.get(name, set())
                if not permitted and not nested and not children:
                    errors.append(SahlError(
                        f"المختوم «{name}» مالوش أبناء — عرف أبناء متداخلين "
                        f"جواه أو اكتب المسموحين: مختوم صنف {name}(ابن1، ابن2)",
                        line))
                for child in permitted:
                    if child not in classes:
                        errors.append(SahlError(
                            f"الابن المسموح «{child}» للمختوم «{name}» "
                            f"مش معرف", line))
                    elif stmt_extras(classes[child]).get("parent") != name \
                            and kind == "class":
                        errors.append(SahlError(
                            f"الابن المسموح «{child}» لازم يرث «{name}»", line))
            parent = extras.get("parent")
            if parent in classes and \
                    stmt_extras(classes[parent]).get("is_sealed"):
                permitted = stmt_extras(classes[parent]).get("permitted", [])
                if name not in permitted and nested_of.get(name) != parent:
                    errors.append(SahlError(
                        f"الصنف «{parent}» مختوم — «{name}» مش من أبنائه "
                        f"المسموحين", line))
            for iface in extras.get("interfaces", []):
                if iface in classes and \
                        stmt_extras(classes[iface]).get("is_sealed"):
                    permitted = stmt_extras(classes[iface]).get("permitted", [])
                    if name not in permitted and nested_of.get(name) != iface:
                        errors.append(SahlError(
                            f"الواجهة «{iface}» مختومة — «{name}» مش من "
                            f"منفذيها المسموحين", line))
        # نداءات: معاملات مسماة + حدود نوع صريحة + مدى حرفي + طابق تعبير
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] == "match_expr":
                    check_match_cases(node[2], node[3])
                    seen_catch_all = False
                    for patterns, guard, _result in node[2]:
                        if seen_catch_all:
                            errors.append(SahlError(
                                "حالة بعد حالة شاملة (_ أو ربط) مش هتتوصل أبداً",
                                node[3]))
                        if guard is None and any(
                                p[0] in ("wildcard", "var") for p in patterns):
                            seen_catch_all = True
                if node[0] == "range":
                    for bound_node in (node[1], node[2]):
                        got = literal_type(bound_node)
                        if got and got != "رقم":
                            errors.append(SahlError(
                                f"المدى بيشتغل على أرقام بس، جاله «{got}»",
                                node[5]))
                if node[0] not in ("call", "safe_call") or node[1][0] != "var":
                    continue
                callee = node[1][1]
                kwargs = node[5] if len(node) > 5 and \
                    isinstance(node[5], dict) else {}
                type_args = node[4] if len(node) > 4 else None
                target = functions.get(callee) or classes.get(callee)
                if callee in ambiguous_calls:
                    continue  # توقيع ملتبس/مظلل: الحسم وقت التشغيل
                if target is None:
                    if callee in COLLECTION_BUILTINS and kwargs:
                        for kname in kwargs:
                            if kname not in ("مجموعة", "دالة", "ابتدائية",
                                             "تنازلي"):
                                errors.append(SahlError(
                                    f"«{callee}» مفيهاش معامل اسمه «{kname}»",
                                    line))
                    continue
                textras = stmt_extras(target)
                if type_args and textras.get("type_bounds"):
                    for param, arg in zip(textras.get("type_params", []),
                                          type_args):
                        bound = textras["type_bounds"].get(param)
                        if bound and not _is_subtype_name(
                                arg, bound, classes, aliases):
                            errors.append(SahlError(
                                f"معامل النوع «{param}» في «{callee}» لازم "
                                f"يرث «{bound}» بس جاله «{arg}»", line))
                variadic = None
                kwargs_param = None
                keyword_only = []
                if target[0] == "fun":
                    params = target[2]
                    defaults = set(textras.get("param_defaults", {}))
                    variadic = textras.get("variadic")
                    kwargs_param = textras.get("kwargs_param")
                    keyword_only = list(textras.get("keyword_only", []))
                elif textras.get("kind") == "data":
                    fields = [m for m in target[2] if m[0] == "let"]
                    params = [m[1] for m in fields]
                    defaults = {m[1] for m in fields if m[2] is not None}
                else:
                    init = next((m for m in target[2]
                                 if m[0] == "fun"
                                 and m[1] in ("انشئ", "بناء")), None)
                    if init is None:
                        # انشئ موروث من أب
                        parent = textras.get("parent")
                        while init is None and parent in classes:
                            pextras = stmt_extras(classes[parent])
                            init = next((m for m in classes[parent][2]
                                         if m[0] == "fun"
                                         and m[1] in ("انشئ", "بناء")), None)
                            parent = pextras.get("parent")
                    params = init[2] if init else []
                    defaults = set(stmt_extras(init).get(
                        "param_defaults", {})) if init else set()
                    variadic = stmt_extras(init).get("variadic") \
                        if init else None
                    kwargs_param = stmt_extras(init).get("kwargs_param") \
                        if init else None
                    keyword_only = list(stmt_extras(init).get(
                        "keyword_only", [])) if init else []
                args = node[2]
                has_spread = any(a[0] == "spread" for a in args)
                fixed = [p for p in params
                         if p != variadic and p != kwargs_param
                         and p not in keyword_only]
                if not variadic and not has_spread and \
                        len(args) > len(fixed):
                    errors.append(SahlError(
                        f"«{callee}» بياخد {len(fixed)} قيمة موضعية، "
                        f"جاله {len(args)}", line))
                covered = set(fixed[:len(args)]) if not has_spread \
                    else set()  # الانتشار: التغطية تتحسم وقت التشغيل
                for kname in kwargs:
                    if kwargs_param and (kname == kwargs_param
                                         or kname not in params):
                        continue
                    if kname not in params:
                        errors.append(SahlError(
                            f"«{callee}» مفيهوش معامل اسمه «{kname}» — "
                            f"المعاملات: {'، '.join(params) or 'ولا حاجة'}",
                            line))
                    elif kname in covered:
                        errors.append(SahlError(
                            f"المعامل «{kname}» في «{callee}» اتبعت مرتين",
                            line))
                    covered.add(kname)
                for pname in params:
                    if pname in (variadic, kwargs_param) or has_spread:
                        continue
                    if pname not in covered and pname not in defaults:
                        errors.append(SahlError(
                            f"«{callee}» ناقصه قيمة المعامل «{pname}»", line))


def _hint_contains(hint, name):
    if not hint:
        return False
    base, args, _n = split_type(hint)
    return base == name or any(_hint_contains(a, name) for a in args)


def _is_nullable_hint(hint, aliases):
    if not hint:
        return True
    parts, nullable = union_parts(hint)
    if parts:
        return nullable or any(
            _is_nullable_hint(part, aliases) for part in parts)
    base, _a, nullable = split_type(hint)
    if nullable or base in ("اي", "أي", "عنصر", "any", "فاضي"):
        return True
    if base in aliases:
        return _is_nullable_hint(aliases[base], aliases)
    return False


def _declared_var_types(stmts):
    """اسم متغير/معامل/حقل -> نوعه المعلن (أول إعلان يكسب)."""
    types = {}
    for stmt in walk_stmts(stmts):
        if stmt[0] == "let" and len(stmt) > 4 and stmt[4]:
            types.setdefault(stmt[1], stmt[4])
        if stmt[0] == "fun":
            for pname, hint in stmt_extras(stmt).get("param_types", {}).items():
                types.setdefault(pname, hint)
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] == "lambda":
                    for pname, hint in stmt_extras(node).get(
                            "param_types", {}).items():
                        types.setdefault(pname, hint)
    return types


def _check_strict(stmts, errors, decls):
    """الوضع الصارم (#صارم / وضع_صارم في sahl.json): التحذيرات أخطاء.

    متغير/معامل من غير نوع، وتعيين فاضي (أو قيمة قابلة للفراغ)
    لهدف نوعه مش قابل للفراغ.
    """
    _classes, aliases, _functions, _tp = decls
    var_types = _declared_var_types(stmts)

    def null_problem(target_hint, value_node, what, line):
        if not target_hint or _is_nullable_hint(target_hint, aliases):
            return
        if value_node is not None and value_node[0] == "null":
            errors.append(SahlError(
                f"الوضع الصارم: {what} نوعه «{target_hint}» مش قابل للفراغ، "
                f"ماينفعش ياخد فاضي (اكتب {target_hint}؟ لو ممكن يبقى فاضي)",
                line))
        elif value_node is not None and value_node[0] == "var":
            source_hint = var_types.get(value_node[1])
            if source_hint and _is_nullable_hint(source_hint, aliases) \
                    and split_type(source_hint)[2]:
                errors.append(SahlError(
                    f"الوضع الصارم: {what} نوعه «{target_hint}» مش قابل "
                    f"للفراغ، بس «{value_node[1]}» نوعه «{source_hint}» "
                    f"ممكن يبقى فاضي — استخدم ?: أو ?.", line))

    def visit(block, return_type=None):
        for stmt in block or []:
            kind, line = stmt[0], stmt_line(stmt)
            extras = stmt_extras(stmt)
            if kind == "let":
                hint = stmt[4] if len(stmt) > 4 else None
                if not hint:
                    errors.append(SahlError(
                        f"الوضع الصارم: المتغير «{stmt[1]}» من غير نوع — "
                        f"اكتب: متغير {stmt[1]}: رقم = ... (أو نص/منطقي/اي)",
                        line))
                # فاضي حرفي في let بيتمسك أصلاً في فحص الأنواع العام
            if kind == "fun":
                param_types = extras.get("param_types", {})
                for pname in stmt[2]:
                    if pname not in param_types:
                        errors.append(SahlError(
                            f"الوضع الصارم: المعامل «{pname}» في الدالة "
                            f"«{stmt[1]}» من غير نوع — اكتب {pname}: رقم",
                            line))
                visit(stmt[3], extras.get("return_type"))
                continue
            if kind == "class":
                for member in stmt[2]:
                    visit([member])
                continue
            if kind == "assign" and stmt[2] == "=":
                target = stmt[1]
                if target[0] == "var":
                    null_problem(var_types.get(target[1]), stmt[3],
                                 f"«{target[1]}»", line)
                elif target[0] == "index" and target[2][0] == "str":
                    null_problem(var_types.get(target[2][1]), stmt[3],
                                 f"الحقل «{target[2][1]}»", line)
            if kind == "return" and return_type:
                null_problem(return_type, stmt[1], "قيمة الرجوع", line)
            # معاملات لامبدا من غير نوع
            for expr in stmt_exprs(stmt):
                for node in walk_exprs(expr):
                    if node[0] == "lambda":
                        ptypes = stmt_extras(node).get("param_types", {})
                        for pname in node[1]:
                            if pname not in ptypes:
                                errors.append(SahlError(
                                    f"الوضع الصارم: معامل الدالة المجهولة "
                                    f"«{pname}» من غير نوع — اكتب {pname}: رقم",
                                    node[3]))
            for child in child_blocks(stmt):
                visit(child, return_type)
    visit(stmts)


def analyze_warnings(stmts, imported_stmts=None):
    """تحذيرات الوضع الصارم من غير ما تبقى أخطاء (للمدقق/المحرر)."""
    errors = []
    _check_strict(stmts, errors, _collect_declarations(stmts, imported_stmts))
    return errors


def _check_variance(stmts, errors, decls):
    """تباين عام: منتج (out) مخرجات بس، مستهلك (in) مدخلات بس.

    + توافق تعيين: مصدر<منتج نوع> يقبل ابن، مستقبل<مستهلك نوع>
    يقبل أب، والثابت لازم نفس النوع.
    """
    classes, aliases, _functions, _tp = decls
    var_types = _declared_var_types(stmts)

    def position_problem(owner, variance, hint, where, line):
        for param, kind in (variance or {}).items():
            if not _hint_contains(hint, param):
                continue
            if kind == "out" and where == "in":
                errors.append(SahlError(
                    f"تباين غلط: «{param}» منتج (out) في «{owner}» بيطلع "
                    f"قيم بس، ماينفعش يبقى معامل/حقل بيستقبل «{hint}»", line))
            if kind == "in" and where == "out":
                errors.append(SahlError(
                    f"تباين غلط: «{param}» مستهلك (in) في «{owner}» بيستقبل "
                    f"قيم بس، ماينفعش يرجع/يطلع «{hint}»", line))

    for stmt in walk_stmts(stmts):
        line, extras = stmt_line(stmt), stmt_extras(stmt)
        variance = extras.get("type_variance", {})
        if stmt[0] == "class" and variance:
            for member in stmt[2]:
                if member[0] == "let" and len(member) > 4 and member[4]:
                    # حقل متغير = مدخل ومخرج معاً: أي تباين ممنوع فيه
                    position_problem(stmt[1], variance, member[4], "in", line)
                    position_problem(stmt[1], variance, member[4], "out", line)
                if member[0] == "fun":
                    mextras = stmt_extras(member)
                    for hint in mextras.get("param_types", {}).values():
                        position_problem(stmt[1], variance, hint, "in", line)
                    if mextras.get("return_type"):
                        position_problem(stmt[1], variance,
                                         mextras["return_type"], "out", line)
        if stmt[0] == "fun" and variance:
            for hint in extras.get("param_types", {}).values():
                position_problem(stmt[1], variance, hint, "in", line)
            if extras.get("return_type"):
                position_problem(stmt[1], variance, extras["return_type"],
                                 "out", line)

    def assignment_problem(target_hint, value_node, line):
        if not target_hint or value_node is None:
            return
        tbase, targs, _tn = split_type(target_hint)
        if tbase not in classes or not targs:
            return
        source_hint = None
        if value_node[0] == "var":
            source_hint = var_types.get(value_node[1])
        elif value_node[0] == "call" and value_node[1][0] == "var" \
                and value_node[1][1] == tbase and len(value_node) > 4 \
                and value_node[4]:
            source_hint = f"{tbase}<{'، '.join(value_node[4])}>"
        if not source_hint:
            return
        sbase, sargs, _sn = split_type(source_hint)
        if sbase != tbase or len(sargs) != len(targs):
            return
        info = stmt_extras(classes[tbase])
        variance = info.get("type_variance", {})
        for param, want, got in zip(info.get("type_params", []), targs, sargs):
            kind = variance.get(param)
            ok = (_is_subtype_name(got, want, classes, aliases)
                  if kind == "out" else
                  _is_subtype_name(want, got, classes, aliases)
                  if kind == "in" else
                  split_type(got)[0] == split_type(want)[0])
            if not ok:
                label = {"out": "منتج (out)", "in": "مستهلك (in)"}.get(
                    kind, "ثابت")
                errors.append(SahlError(
                    f"تباين غلط: «{tbase}» معاملها «{param}» {label} — "
                    f"«{source_hint}» ماينفعش يتعين في «{target_hint}»", line))

    for stmt in walk_stmts(stmts):
        if stmt[0] == "let" and len(stmt) > 4:
            assignment_problem(stmt[4], stmt[2], stmt_line(stmt))
        if stmt[0] == "assign" and stmt[1][0] == "var":
            assignment_problem(var_types.get(stmt[1][1]), stmt[3],
                               stmt_line(stmt))


def _check_concurrency(stmts, errors):
    """فحص تزامن: اطلق/الغاء/قناة/تدفق/مهمة بوسائط معقولة."""
    for stmt in walk_stmts(stmts):
        line = stmt_line(stmt)
        if stmt[0] == "cancel" and stmt[1] is not None \
                and stmt[1][0] in ("num", "str", "bool", "list", "dict"):
            errors.append(SahlError(
                "«الغاء» بياخد مهمة: الغاء م (أو م.الغ())", line))
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] == "launch" and node[1][0] in (
                        "num", "str", "bool", "list", "dict", "null"):
                    errors.append(SahlError(
                        "«اطلق» بياخد دالة أو نداء دالة: "
                        "اطلق دالة() { ... } أو اطلق شغل()", node[2]))
                if node[0] == "cancel_expr" and node[1] is not None \
                        and node[1][0] in ("num", "str", "bool", "list", "dict"):
                    errors.append(SahlError(
                        "«الغاء» بياخد مهمة: الغاء م (أو م.الغ())", node[2]))
                if node[0] == "call" and node[1][0] == "var":
                    name, args = node[1][1], node[2]
                    if name in ("قناة", "channel") and args:
                        got = literal_type(args[0])
                        if got and got != "رقم":
                            errors.append(SahlError(
                                "سعة «قناة» لازم تكون رقم: قناة(2)", line))
                        if (args[0][0] == "num" and args[0][1] < 0) or \
                                (args[0][0] == "unary" and args[0][1] == "-"
                                 and args[0][2][0] == "num"):
                            errors.append(SahlError(
                                "سعة «قناة» ماينفعش تكون سالبة", line))
                    if name in ("مهمة", "task") and not args:
                        errors.append(SahlError(
                            "«مهمة» بتاخد دالة تشغلها: "
                            "مهمة(دالة() { ... })", line))
                    if name in ("تدفق", "flow") and args \
                            and literal_type(args[0]) in ("رقم", "نص", "منطقي"):
                        errors.append(SahlError(
                            "«تدفق» بياخد دالة منتجة أو قائمة: "
                            "تدفق(دالة(باث) { باث.ابث(1) })", line))


def _check_theme_animate(stmts, errors):
    for stmt in walk_stmts(stmts):
        if stmt[0] == "theme":
            expr = stmt[1]
            if expr[0] == "str":
                if expr[1] not in THEME_NAMES and not _HEX.match(expr[1]):
                    errors.append(SahlError(
                        f"سمة مش معروفة: «{expr[1]}» — المتاح: {', '.join(THEME_NAMES)} أو لون #RRGGBB",
                        stmt_line(stmt)))
            elif expr[0] == "dict":
                for key, value in expr[1]:
                    if key[0] == "str" and key[1] not in THEME_KEYS:
                        errors.append(SahlError(
                            f"مفتاح سمة مش معروف: «{key[1]}» — المتاح: accent/background/surface/text",
                            stmt_line(stmt)))
                    if value[0] == "str" and not _HEX.match(value[1]):
                        errors.append(SahlError(
                            f"لون سمة غلط: «{value[1]}» لازم يكون #RRGGBB", stmt_line(stmt)))
        if stmt[0] == "animate" and stmt[1][0] == "str" \
                and stmt[1][1] not in ANIMATION_KINDS:
            errors.append(SahlError(
                f"حركة مش معروفة: «{stmt[1][1]}» — المتاح: {', '.join(ANIMATION_KINDS)}",
                stmt_line(stmt)))


def _check_pages(stmts, errors):
    pages = {}
    for stmt in walk_stmts(stmts):
        if stmt[0] == "page" and stmt[1][0] == "str":
            name = stmt[1][1]
            if name in pages:
                errors.append(SahlError(f"صفحة مكررة: «{name}»", stmt_line(stmt)))
            pages[name] = stmt_line(stmt)
    for stmt in walk_stmts(stmts):
        target = None
        if stmt[0] == "navigate" and stmt[1][0] == "str":
            target = stmt[1][1]
        elif stmt[0] == "navitem" and stmt[1][0] == "str":
            target = stmt[1][1]
        if target is not None and target not in pages:
            errors.append(SahlError(
                f"تنقل لصفحة مش موجودة: «{target}» — الصفحات المعرفة: "
                f"{'، '.join(pages) if pages else 'مفيش'}", stmt_line(stmt)))
    return pages


def _check_control_flow(stmts, errors, in_function=False, in_loop=False,
                        in_scope=False):
    for stmt in stmts:
        kind = stmt[0]
        if kind == "return" and not in_function:
            errors.append(SahlError("«رجع» لازم تكون جوه دالة", stmt_line(stmt)))
        if kind in ("break", "continue") and not in_loop:
            errors.append(SahlError(
                f"«{'اقطع' if kind == 'break' else 'كمل'}» لازم تكون جوه حلقة كرر/طالما",
                stmt_line(stmt)))
        if kind == "cancel" and stmt[1] is None \
                and not in_scope and not in_function:
            errors.append(SahlError(
                "«الغاء» من غير هدف لازم تكون جوه نطاق_متزامن أو دالة "
                "شغالة كمهمة", stmt_line(stmt)))
        if kind == "app" and in_function:
            errors.append(SahlError("كتلة «تطبيق» ماينفعش تكون جوه دالة", stmt_line(stmt)))
        for block in child_blocks(stmt):
            _check_control_flow(
                block, errors,
                in_function=in_function or kind in ("fun", "button", "chip", "listitem"),
                in_loop=in_loop and kind not in ("fun", "button", "chip", "listitem")
                or kind in ("while", "for_range", "for_in"),
                in_scope=in_scope or kind == "scope")


class _ConstFrame:
    """نطاق دلالي: declared = اللي اتعرف لحد دلوقتي بالترتيب،
    all_decls = كل تعريفات الكتلة المباشرة (لأجسام مؤجلة التنفيذ زي
    دالة/زر/لامبدا ممكن تتنادى بعد ما الثابت يتعرف)."""

    def __init__(self, stmts, level, seed=None):
        self.level = level
        self.declared = dict(seed or {})
        self.all_decls = dict(seed or {})
        for stmt in stmts or []:
            if stmt[0] == "let":
                self.all_decls[stmt[1]] = (
                    self.all_decls.get(stmt[1], False)
                    or is_const_decl(stmt))
            elif stmt[0] == "let_multi":
                for name, _k, _r in stmt[2]:
                    if name:
                        self.all_decls[name] = (
                            self.all_decls.get(name, False)
                            or bool(stmt_extras(stmt).get("const")))
            elif stmt[0] in ("class", "type_alias") or (
                    stmt[0] == "fun"
                    and not stmt_extras(stmt).get("receiver_type")):
                self.all_decls.setdefault(stmt[1], False)


def _check_consts(stmts, errors, imported_stmts=None):
    """ثابت مايتغيرش: إعادة تعيين/تعريف في نفس النطاق، وحقول ثابت.

    التظليل في نطاق داخلي بمتغير/معامل/متغير حلقة مسموح، والتعيين
    من جوه دالة/لامبدا/زر لثابت خارجي ممنوع حتى لو الدالة اتعرفت
    قبل الثابت (بتتنادى بعده). تعديل محتوى قائمة ثابت مسموح —
    الثبات على الربط مش على المحتوى.
    """
    classes = {}
    for group in [stmts] + list(imported_stmts or []):
        for stmt in walk_stmts(group):
            if stmt[0] == "class":
                classes.setdefault(stmt[1], stmt)

    def const_fields(name, seen=None):
        seen = seen or set()
        if name in seen or name not in classes:
            return set()
        seen.add(name)
        stmt = classes[name]
        extras = stmt_extras(stmt)
        out = {m[1] for m in stmt[2] if m[0] == "let" and (
            is_const_decl(m) or extras.get("kind") == "interface")}
        if extras.get("parent"):
            out |= const_fields(extras["parent"], seen)
        for iface in extras.get("interfaces", []):
            out |= const_fields(iface, seen)
        return out

    # إعادة تعريف حقل ثابت الأب في ابن
    for name, stmt in classes.items():
        parent = stmt_extras(stmt).get("parent")
        if parent:
            inherited = const_fields(parent)
            for member in stmt[2]:
                if member[0] == "let" and member[1] in inherited:
                    errors.append(SahlError(
                        f"الحقل «{member[1]}» ثابت في الأب «{parent}» "
                        f"ماينفعش يتعاد تعريفه في «{name}»",
                        stmt_line(stmt)))

    obj_types = {}
    for hint_name, hint in _declared_var_types(stmts).items():
        base = split_type(hint)[0]
        if base in classes:
            obj_types[hint_name] = base
    for stmt in walk_stmts(stmts):
        if stmt[0] == "let" and isinstance(stmt[2], tuple) \
                and stmt[2][0] == "call" and stmt[2][1][0] == "var" \
                and stmt[2][1][1] in classes:
            obj_types.setdefault(stmt[1], stmt[2][1][1])

    frames = []
    state = {"deferred": 0, "class": None}

    def lookup_const(name):
        for frame in reversed(frames):
            if name in frame.declared:
                return frame.declared[name]
            if state["deferred"] > frame.level \
                    and name in frame.all_decls:
                return frame.all_decls[name]
        return None

    def declare(name, is_const, line):
        frame = frames[-1]
        if name in frame.declared and (frame.declared[name] or is_const):
            # المستوى الأعلى/تطبيق: فحص الاسم المكرر بيغطيه أصلاً،
            # فمانكررش نفس الخطأ بصياغة تانية
            if len(frames) > 1:
                errors.append(SahlError(
                    f"«{name}» معرف قبل كده في نفس النطاق"
                    + (" وهو ثابت ماينفعش يتعاد تعريفه"
                       if frame.declared[name]
                       else " — الثابت ماينفعش يعيد تعريف اسم موجود"),
                    line))
            return
        frame.declared[name] = is_const

    def visit_block(block, seed=None, frame=None):
        frames.append(frame or _ConstFrame(block, state["deferred"], seed))
        try:
            for stmt in block or []:
                visit_stmt(stmt)
        finally:
            frames.pop()

    def visit_deferred(block, seed=None):
        state["deferred"] += 1
        try:
            visit_block(block, seed=seed)
        finally:
            state["deferred"] -= 1

    def pattern_binds(pattern):
        if pattern[0] == "var":
            return [pattern[1]]
        if pattern[0] == "type":
            return [pattern[2]] if pattern[2] != "_" else []
        if pattern[0] == "list":
            return [b for sub in pattern[1] for b in pattern_binds(sub)]
        return []

    def visit_fun(stmt, declare_name=True):
        if declare_name and not stmt_extras(stmt).get("receiver_type"):
            declare(stmt[1], False, stmt_line(stmt))
        extras = stmt_extras(stmt)
        state["deferred"] += 1
        try:
            for default in extras.get("param_defaults", {}).values():
                visit_expr(default)
        finally:
            state["deferred"] -= 1
        if stmt[3] is not None:
            visit_deferred(stmt[3],
                           seed={p: False for p in stmt[2]})

    def visit_class(stmt):
        declare(stmt[1], False, stmt_line(stmt))
        extras = stmt_extras(stmt)
        for _mname, mvalue in extras.get("enum_members", []):
            if mvalue is not None:
                visit_expr(mvalue)
        previous = state["class"]
        state["class"] = stmt[1]
        try:
            for member in stmt[2]:
                if member[0] == "let":
                    if member[2] is not None:
                        state["deferred"] += 1
                        try:
                            visit_expr(member[2])
                        finally:
                            state["deferred"] -= 1
                elif member[0] == "fun":
                    visit_fun(member, declare_name=False)
                elif member[0] == "class":
                    visit_class(member)
                else:
                    visit_stmt(member)
        finally:
            state["class"] = previous

    def check_assign_target(target, line):
        if target[0] == "var":
            if lookup_const(target[1]):
                errors.append(SahlError(
                    f"«{target[1]}» ثابت ماينفعش يتغير — عرفه بـ "
                    f"«متغير» لو عايز تغير قيمته", line))
            return
        if target[0] in ("index", "safe_index") \
                and target[2][0] == "str":
            obj, key = target[1], target[2][1]
            owner = None
            if obj[0] == "var" and obj[1] in ("نفسه", "this", "الأب",
                                              "فوق", "super"):
                owner = state["class"]
            elif obj[0] == "var" and obj[1] in classes:
                owner = obj[1]
            elif obj[0] == "var" and obj[1] in obj_types:
                owner = obj_types[obj[1]]
            if owner and key in const_fields(owner):
                errors.append(SahlError(
                    f"الحقل «{key}» ثابت في «{owner}» ماينفعش يتغير "
                    f"— عرفه بـ «متغير» لو عايز تغيره", line))

    def visit_stmt(stmt):
        kind, line = stmt[0], stmt_line(stmt)
        for _aname, aargs, akwargs, _aline in stmt_extras(stmt).get(
                "annotations", []):
            for expr in list(aargs) + list(akwargs.values()):
                visit_expr(expr)
        if kind == "let":
            if stmt[2] is not None:
                visit_expr(stmt[2])
            declare(stmt[1], is_const_decl(stmt), line)
        elif kind == "let_multi":
            visit_expr(stmt[3])
            for name, _k, _r in stmt[2]:
                if name:
                    declare(name, bool(stmt_extras(stmt).get("const")),
                            line)
        elif kind == "assign_multi":
            for target in stmt[1]:
                check_assign_target(target, line)
            for value in stmt[2]:
                visit_expr(value)
            for target in stmt[1]:
                visit_expr(target)
        elif kind in ("assign_chain", "assign_pattern"):
            # موجة M: أهداف التعيين المتسلسل/التفكيكي بتخضع
            # لنفس فحص الثوابت زي assign/assign_multi
            if kind == "assign_chain":
                targets = list(stmt[1])
            else:
                targets = []

                def _collect(pattern):
                    for target, _k, _r in pattern[2]:
                        if target is None:
                            continue
                        if target[0] == "ptarget":
                            _collect(target)
                        else:
                            targets.append(target)
                _collect(stmt[1])
            for target in targets:
                check_assign_target(target, line)
            visit_expr(stmt[2])
            for target in targets:
                visit_expr(target)
        elif kind == "fun":
            visit_fun(stmt)
        elif kind == "class":
            visit_class(stmt)
        elif kind == "type_alias":
            declare(stmt[1], False, line)
        elif kind == "assign":
            check_assign_target(stmt[1], line)
            visit_expr(stmt[3])
            visit_expr(stmt[1])
        elif kind == "app":
            for inner in stmt[2]:
                visit_stmt(inner)
        elif kind == "if":
            visit_expr(stmt[1])
            visit_block(stmt[2])
            if stmt[3]:
                visit_block(stmt[3])
        elif kind == "while":
            visit_expr(stmt[1])
            visit_block(stmt[2])
        elif kind == "for_range":
            for expr in stmt[2:5]:
                if expr is not None:
                    visit_expr(expr)
            visit_block(stmt[5], seed={stmt[1]: False})
        elif kind == "for_in":
            visit_expr(stmt[2])
            visit_block(stmt[3], seed={stmt[1]: False})
        elif kind == "try":
            visit_block(stmt[1])
            if stmt[3] is not None:
                visit_block(stmt[3],
                            seed={stmt[2]: False} if stmt[2] else None)
            if stmt[4] is not None:
                visit_block(stmt[4])
        elif kind == "match":
            visit_expr(stmt[1])
            for patterns, guard, body in stmt[2]:
                seed = {b: False for p in patterns
                        for b in pattern_binds(p)}
                frame = _ConstFrame(body, state["deferred"], seed)
                frames.append(frame)
                try:
                    if guard is not None:
                        visit_expr(guard)
                    for inner in body:
                        visit_stmt(inner)
                finally:
                    frames.pop()
        elif kind == "scope":
            visit_block(stmt[1])
        elif kind in ("button", "chip", "listitem"):
            for expr in stmt_exprs(stmt):
                visit_expr(expr)
            visit_deferred(stmt[3])
        elif kind in ("dialog", "confirm"):
            for expr in stmt_exprs(stmt):
                visit_expr(expr)
            visit_deferred(stmt[3])
        else:
            for expr in stmt_exprs(stmt):
                visit_expr(expr)
            for block in child_blocks(stmt):
                visit_block(block)

    def visit_expr(node):
        if not isinstance(node, tuple) or not node:
            return
        kind = node[0]
        if kind == "incdec":
            check_assign_target(node[1], node[4])
        if kind == "lambda":
            extras = stmt_extras(node)
            state["deferred"] += 1
            try:
                for default in extras.get("param_defaults", {}).values():
                    visit_expr(default)
            finally:
                state["deferred"] -= 1
            visit_deferred(node[2], seed={p: False for p in node[1]})
            return
        if kind == "match_expr":
            visit_expr(node[1])
            for patterns, guard, result in node[2]:
                seed = {b: False for p in patterns
                        for b in pattern_binds(p)}
                frame = _ConstFrame([], state["deferred"], seed)
                frames.append(frame)
                try:
                    if guard is not None:
                        visit_expr(guard)
                    visit_expr(result)
                finally:
                    frames.pop()
            return
        if kind == "scope_expr":
            visit_block(node[1])
            return
        if kind == "dict":
            for key, value in node[1]:
                visit_expr(key)
                visit_expr(value)
            return
        for part in node[1:]:
            if isinstance(part, dict):
                for value in part.values():
                    visit_expr(value)
            elif isinstance(part, tuple):
                visit_expr(part)
            elif isinstance(part, list):
                for item in part:
                    if isinstance(item, tuple):
                        visit_expr(item)

    top = _ConstFrame(stmts, 0)
    for group in list(imported_stmts or []):
        for name, flag in _ConstFrame(group, 0).all_decls.items():
            top.all_decls[name] = top.all_decls.get(name, False) or flag
    for app in app_blocks(stmts):
        for name, flag in _ConstFrame(app[2], 0).all_decls.items():
            top.all_decls[name] = top.all_decls.get(name, False) or flag
    # المستورد والمحلي نفس النطاق الأعلى بعد الدمج: ثابت مستورد
    # مايتغيرش من الملف الرئيسي، والعكس في أجسام الدوال المؤجلة
    frames.append(top)
    try:
        for group in list(imported_stmts or []):
            for stmt in group:
                visit_stmt(stmt)
        for stmt in stmts:
            visit_stmt(stmt)
    finally:
        frames.pop()

    # أخطاء حرفية واضحة في الشريحة ومرتبة (الباقي وقت التشغيل)
    seen_nodes = set()
    for stmt in walk_stmts(
            list(stmts) + [s for group in (imported_stmts or [])
                           for s in group]):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if id(node) in seen_nodes:
                    continue
                seen_nodes.add(id(node))
                if node[0] in ("slice", "safe_slice") \
                        and isinstance(node[4], tuple) \
                        and node[4][0] == "num" and node[4][1] == 0:
                    errors.append(SahlError(
                        "خطوة الشريحة ماينفعش تكون صفر", node[5]))
                if node[0] in ("call", "safe_call") \
                        and node[1][0] in ("index", "safe_index") \
                        and node[1][2][0] == "str" \
                        and node[1][2][1] in ("مرتبة", "sorted"):
                    for arg in node[2]:
                        if literal_type(arg) in ("رقم", "نص", "قائمة",
                                                 "قاموس"):
                            errors.append(SahlError(
                                "«مرتبة» بتاخد دالة مفتاح و/أو صح "
                                "للتنازلي: ق.مرتبة(مفتاح، صح)",
                                node[3]))
                            break


def _check_generators(stmts, errors):
    """مولدات كسولة (موجة 31) وغير متزامنة (موجة 34): ولد في
    مكانه الصح بس، ونوع الرجوع على قد نوع المولد."""
    for line, reason in find_stray_yields(stmts):
        if reason == "ui":
            errors.append(SahlError(
                "«ولد» ماينفعش جوه واجهة (زر/صفحة) — رد النداء "
                "بيتنفذ بعدين؛ اعمل دالة مولدة واسحب منها في الزر",
                line))
        elif reason == "default":
            errors.append(SahlError(
                "«ولد» ماينفعش في قيمة افتراضية لمعامل — "
                "الافتراضية بتتقييم عند النداء قبل ما المولد يبدأ",
                line))
        else:
            errors.append(SahlError(
                "«ولد» لازم تكون جوه دالة (الدالة اللي فيها ولد "
                "بتبقى مولدة كسولة)", line))
    for stmt in walk_stmts(stmts):
        if stmt[0] != "fun" or stmt[3] is None:
            continue
        extras = stmt_extras(stmt)
        if not body_is_generator(stmt[3]):
            return_type = extras.get("return_type")
            if return_type and split_type(return_type)[0] in (
                    "مولد", "generator", "مولد_غير_متزامن",
                    "async_generator"):
                errors.append(SahlError(
                    f"الدالة «{stmt[1]}» نوع رجوعها "
                    f"«{return_type}» بس جسمها مفيهوش ولد — ضيف "
                    f"ولد أو غير نوع الرجوع", stmt[4]))
            continue
        if stmt[1] in ("انشئ", "بناء"):
            errors.append(SahlError(
                "دالة «انشئ» ماينفعش تولد (ولد) — البناء لازم "
                "يخلص ويرجع نسخة؛ اعمل دالة مولدة منفصلة", stmt[4]))
        if extras.get("extension_property"):
            errors.append(SahlError(
                f"خاصية الامتداد «{stmt[1]}» ماينفعش تولد — "
                f"اعملها دالة امتداد بمعاملات ()", stmt[4]))
        return_type = extras.get("return_type")
        if return_type:
            base = split_type(return_type)[0]
            wanted = (("مولد_غير_متزامن", "async_generator")
                      if extras.get("is_async")
                      else ("مولد", "generator"))
            if base not in wanted:
                errors.append(SahlError(
                    f"الدالة المولدة «{stmt[1]}» نوع رجوعها لازم "
                    f"يكون {wanted[0]}<نوع_القيم>، مش "
                    f"«{return_type}»", stmt[4]))
    # لامبدا مولدة: نوع رجوعها على قد غير_متزامن ولا لأ
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] != "lambda":
                    continue
                extras = stmt_extras(node)
                return_type = extras.get("return_type")
                if not return_type:
                    continue
                base = split_type(return_type)[0]
                if body_is_generator(node[2]):
                    wanted = (("مولد_غير_متزامن", "async_generator")
                              if extras.get("is_async")
                              else ("مولد", "generator"))
                    if base not in wanted:
                        errors.append(SahlError(
                            "الدالة المجهولة المولدة نوع رجوعها "
                            f"لازم يكون {wanted[0]}<نوع_القيم>، مش "
                            f"«{return_type}»", node[3]))
                elif base in ("مولد", "generator",
                              "مولد_غير_متزامن",
                              "async_generator"):
                    errors.append(SahlError(
                        "الدالة المجهولة نوع رجوعها "
                        f"«{return_type}» بس جسمها مفيهوش ولد",
                        node[3]))


def analyze(stmts, project_mode=False, imported_stmts=None, strict=None):
    """يرجع قائمة أخطاء دلالية (فاضية = سليم).

    strict=None يعني خد الوضع الصارم من توجيه #صارم في المصدر؛
    strict=True (من وضع_صارم في sahl.json) بيحول تحذيرات الأنواع لأخطاء.
    """
    if strict is None:
        strict = bool(getattr(stmts, "strict", False))
    errors = []
    apps = app_blocks(stmts)
    if len(apps) > 1:
        errors.append(SahlError("كتلة «تطبيق» واحدة بس في الملف الرئيسي",
                                stmt_line(apps[1])))
    nested = [s for s in walk_stmts(stmts) if s[0] == "app" and s not in apps]
    for stmt in nested:
        errors.append(SahlError("كتلة «تطبيق» لازم تكون في المستوى الأعلى",
                                stmt_line(stmt)))
    if project_mode and imported_stmts:
        for file_stmts in imported_stmts:
            for stmt in app_blocks(file_stmts):
                errors.append(SahlError(
                    "الملفات المستوردة ماينفعش فيها كتلة «تطبيق» — دي في الملف الرئيسي بس",
                    stmt_line(stmt)))
    # أسماء المستوى الأعلى + تعريفات جوه تطبيق مباشرة (نفس نطاق الحقول/الدوال في Java)
    seen = _check_declarations(stmts, errors, "المستوى الأعلى")
    for app in apps:
        app_seen = _check_declarations(app[2], errors, "كتلة تطبيق")
        for name, line in app_seen.items():
            if name in seen:
                errors.append(SahlError(
                    f"اسم مكرر: «{name}» معرف بره وجوه «تطبيق» (سطر {seen[name]})", line))
            else:
                seen[name] = line
    for stmt in walk_stmts(stmts):
        if stmt[0] == "import":
            name = stmt[1]
            if not is_stdlib_module(name) and not is_file_import(name):
                errors.append(SahlError(
                    f"استيراد مجهول: «{name}» — المكتبات: {'، '.join(STDLIB_MODULES)}، "
                    f"أو ملف: استورد \"screens/home.sahl\"", stmt[2]))
    decls = _collect_declarations(stmts, imported_stmts)
    _check_types_and_params(stmts, errors, decls)
    _check_classes(stmts, errors, decls)
    _check_v10(stmts, errors, decls)
    _check_variance(stmts, errors, decls)
    _check_concurrency(stmts, errors)
    _check_generators(stmts, errors)
    _check_consts(stmts, errors, imported_stmts)
    if strict:
        _check_strict(stmts, errors, decls)
    _check_theme_animate(stmts, errors)
    check_wave11(stmts, errors)
    check_wave13(stmts, errors)
    check_wave15(stmts, errors)
    check_wave20(stmts, errors)
    check_wave21(stmts, errors)
    check_wave22(stmts, errors)
    check_wave23(stmts, errors)
    check_wave26(stmts, errors)
    check_wave27(stmts, errors)
    check_wave37(stmts, errors)
    check_wave38(stmts, errors)
    check_wave39(stmts, errors)
    check_wave40(stmts, errors)
    check_wave41(stmts, errors)
    check_wave42(stmts, errors)
    check_wave43(stmts, errors)
    check_wave_s(stmts, errors)
    check_wave_e(stmts, errors)
    check_wave_g(stmts, errors)
    check_wave_j(stmts, errors)
    check_wave_p(stmts, errors)
    check_wave_v(stmts, errors)
    check_wave_y(stmts, errors)
    check_wave_ab(stmts, errors)
    check_wave_ae(stmts, errors)
    check_wave_ah(stmts, errors)
    check_wave_ak(stmts, errors)
    check_wave_an(stmts, errors)
    check_wave_aq(stmts, errors)
    check_wave_at(stmts, errors)
    check_wave_aw(stmts, errors)
    check_wave_az(stmts, errors)
    check_wave_bc(stmts, errors)
    check_wave_bf(stmts, errors)
    check_wave_bk(stmts, errors)
    check_wave_bn(stmts, errors)
    check_wave_bs(stmts, errors)
    check_wave_bx(stmts, errors)
    check_wave_cf(stmts, errors)
    check_wave_cp(stmts, errors)
    check_wave_ct(stmts, errors)
    check_wave_cz(stmts, errors)
    check_wave_df(stmts, errors)
    check_wave_dj(stmts, errors)
    check_wave_do(stmts, errors)
    check_wave_dt(stmts, errors)
    check_wave_dy(stmts, errors)
    check_wave_ed(stmts, errors)
    check_wave_ej(stmts, errors)
    check_wave_m(stmts, errors)  # موجة M: أخطاء حرفية مؤكدة
    _check_pages(stmts, errors)
    _check_control_flow(stmts, errors)
    return errors


def check(stmts, project_mode=False, imported_stmts=None, strict=None):
    """يفحص ويرمي أول خطأ دلالي كـ SahlError."""
    errors = analyze(stmts, project_mode=project_mode,
                     imported_stmts=imported_stmts, strict=strict)
    if errors:
        raise errors[0]
    return True
