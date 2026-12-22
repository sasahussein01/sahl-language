"""فحص دلالي (semantic): أسماء مكررة، استيراد مجهول، قواعد تطبيق/صفحات، أنواع، سمة/حركة."""
import re

from .ast_utils import (app_blocks, child_blocks, literal_type, stmt_line,
                        top_level_declarations, walk_stmts)
from .errors import SahlError
from .stdlib_registry import STDLIB_MODULES, is_stdlib_module

KNOWN_TYPES = {"رقم", "نص", "منطقي", "قائمة", "قاموس", "فاضي", "اي", "أي",
               "عنصر", "number", "string", "bool", "list", "dict", "any"}
_TYPE_ALIASES = {"number": "رقم", "string": "نص", "bool": "منطقي",
                 "list": "قائمة", "dict": "قاموس", "any": "اي"}
THEME_NAMES = ("sage", "night", "sand", "ocean", "هادي", "ليلي", "رملي", "بحري",
               "mono-light", "mono-dark", "ابيض", "أبيض", "اسود", "أسود",
               "aurora-light", "aurora-dark", "نور", "نور_داكن",
               "calm-light", "calm-dark", "هادي_فاتح", "هادي_داكن",
               "فاتح_مخصص", "داكن_مخصص")
ANIMATION_KINDS = ("ظهور", "انزلاق", "نبض", "تكبير", "دوران", "اهتزاز",
                   "fade", "slide", "pulse", "zoom", "rotate", "shake")
THEME_KEYS = {"accent", "background", "surface", "text", "لون_اساسي", "خلفية", "سطح", "نص"}
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")


def is_file_import(name):
    return "/" in name or "\\" in name or name.endswith(".sahl")


def _check_declarations(stmts, errors, scope_label):
    seen = {}
    for kind, name, line in top_level_declarations(stmts):
        if name in seen:
            errors.append(SahlError(
                f"اسم مكرر في {scope_label}: «{name}» معرف قبل كده (سطر {seen[name]})", line))
        else:
            seen[name] = line
    return seen


def _check_types_and_params(stmts, errors):
    for stmt in walk_stmts(stmts):
        if stmt[0] == "let" and len(stmt) > 4 and stmt[4]:
            hint = stmt[4]
            if hint not in KNOWN_TYPES:
                errors.append(SahlError(
                    f"نوع مش معروف: «{hint}» — المتاح: رقم، نص، منطقي، قائمة، قاموس، اي",
                    stmt_line(stmt)))
            elif stmt[2] is not None:
                got = literal_type(stmt[2])
                want = _TYPE_ALIASES.get(hint, hint)
                if got and want not in ("اي", "أي", "عنصر") and got != want:
                    errors.append(SahlError(
                        f"النوع غلط: «{stmt[1]}» مستني «{hint}» بس جاله «{got}»",
                        stmt_line(stmt)))
        if stmt[0] == "fun":
            params = stmt[2]
            if len(set(params)) != len(params):
                errors.append(SahlError(
                    f"معاملات مكررة في الدالة «{stmt[1]}»", stmt_line(stmt)))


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


def _check_control_flow(stmts, errors, in_function=False, in_loop=False):
    for stmt in stmts:
        kind = stmt[0]
        if kind == "return" and not in_function:
            errors.append(SahlError("«رجع» لازم تكون جوه دالة", stmt_line(stmt)))
        if kind in ("break", "continue") and not in_loop:
            errors.append(SahlError(
                f"«{'اقطع' if kind == 'break' else 'كمل'}» لازم تكون جوه حلقة كرر/طالما",
                stmt_line(stmt)))
        if kind == "app" and in_function:
            errors.append(SahlError("كتلة «تطبيق» ماينفعش تكون جوه دالة", stmt_line(stmt)))
        for block in child_blocks(stmt):
            _check_control_flow(
                block, errors,
                in_function=in_function or kind in ("fun", "button", "chip", "listitem"),
                in_loop=in_loop and kind not in ("fun", "button", "chip", "listitem")
                or kind in ("while", "for_range", "for_in"))


def analyze(stmts, project_mode=False, imported_stmts=None):
    """يرجع قائمة أخطاء دلالية (فاضية = سليم). imported_stmts: ASTs الملفات المستوردة."""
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
        for kind, name, line in top_level_declarations(app[2]):
            if name in seen:
                errors.append(SahlError(
                    f"اسم مكرر: «{name}» معرف بره وجوه «تطبيق» (سطر {seen[name]})", line))
            else:
                seen[name] = line
        _check_declarations(app[2], errors, "كتلة تطبيق")
    for stmt in walk_stmts(stmts):
        if stmt[0] == "import":
            name = stmt[1]
            if not is_stdlib_module(name) and not is_file_import(name):
                errors.append(SahlError(
                    f"استيراد مجهول: «{name}» — المكتبات: {'، '.join(STDLIB_MODULES)}، "
                    f"أو ملف: استورد \"screens/home.sahl\"", stmt[2]))
    _check_types_and_params(stmts, errors)
    _check_theme_animate(stmts, errors)
    _check_pages(stmts, errors)
    _check_control_flow(stmts, errors)
    return errors


def check(stmts, project_mode=False, imported_stmts=None):
    """يفحص ويرمي أول خطأ دلالي كـ SahlError."""
    errors = analyze(stmts, project_mode=project_mode, imported_stmts=imported_stmts)
    if errors:
        raise errors[0]
    return True
