"""مكتبة سهل wave7: تقويم عربي، ملفات خاصة بالتطبيق، CSV/XML/ZIP،
صور (Bitmap في APK)، PDF بسيط، حقن تبعيات (DI)، ومخزن حالة.

نفس الدلالات في المفسر وفي APK (runtime SahlStd.java):
- الملفات دايماً نسبية جوه مجلد خاص: في APK هو getFilesDir()، وفي
  المفسر $SAHL_FILES_DIR أو ./.sahl-files. المسارات المطلقة والهروب
  بـ «..» مرفوضة بخطأ عربي في الاتنين — مفيش وصول لملفات بره التطبيق.
- كل دالة بتاخد (args, line) وبترمي SahlError عربي عند غلط عدد/نوع/
  قيمة؛ مفيش استثناءات بايثون بتتسرب.
- الصور في المفسر: Pillow لو موجودة (PNG/JPEG/WebP...)، ومن غيرها
  محرك PNG/BMP مدمج. في APK: BitmapFactory/Bitmap الحقيقي.
- PDF في المفسر: صفحات مرسومة كصور لو Pillow+خط عربي موجودين (النص
  مش قابل للتحديد)، وإلا PDF نصي لاتيني بس وخطأ عربي واضح للعربي.
  في APK: PdfDocument + Canvas (العربي بيترسم ويتشكل من أندرويد).
"""
import base64
import binascii
import calendar as _calendar
import csv as _csv
import datetime
import io
import os
import re
import shutil
import struct
import zipfile
import zlib
# xml كسول جوه دواله (موجة 19): xml.sax بيشد urllib.request/http
# لبدء كل تشغيلة مفسر على الفاضي.

from .builtins import to_text
from .errors import SahlError

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_ZIP_TOTAL = 50 * 1024 * 1024
MAX_XML_BYTES = 5 * 1024 * 1024
MAX_IMAGE_DIM = 8000
MAX_IMAGE_PIXELS = 40_000_000

MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
# weekday(): 0 = الاثنين
DAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة",
           "السبت", "الأحد"]


def _need(args, lo, hi, name, line):
    if not lo <= len(args) <= hi:
        want = str(lo) if lo == hi else f"من {lo} لـ {hi}"
        raise SahlError(f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(args)}",
                        line)


def _text(args, i, name, line):
    if not isinstance(args[i], str):
        raise SahlError(f"الدالة «{name}» مستنية نص في القيمة رقم {i + 1}، "
                        f"جالها {type(args[i]).__name__}", line)
    return args[i]


def _num(args, i, name, line):
    v = args[i]
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SahlError(f"الدالة «{name}» مستنية رقم في القيمة رقم {i + 1}",
                        line)
    return v


def _int(args, i, name, line):
    v = _num(args, i, name, line)
    if isinstance(v, float) and not v.is_integer():
        raise SahlError(f"الدالة «{name}» مستنية رقم صحيح في القيمة "
                        f"رقم {i + 1}، جالها {v}", line)
    return int(v)


def _both(fn, *names):
    return {name: fn for name in names}


def _is_callable(v):
    return type(v).__name__ in ("SahlFunction", "BoundMethod", "SahlClass") \
        or (isinstance(v, tuple) and bool(v) and v[0] == "builtin")


def _sahl_equal(a, b):
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(
            _sahl_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return len(a) == len(b) and all(
            k in b and _sahl_equal(v, b[k]) for k, v in a.items())
    from .builtins import SahlSet
    if isinstance(a, SahlSet) and isinstance(b, SahlSet):
        return len(a.items) == len(b.items) and all(
            any(_sahl_equal(x, y) for y in b.items) for x in a.items)
    return a == b


# ================= تقويم عربي (امتداد «وقت») =================

def _dt_from_ts(ts, name, line):
    try:
        return datetime.datetime.fromtimestamp(ts)
    except (OverflowError, OSError, ValueError):
        raise SahlError(f"طابع زمني بره النطاق المعقول: {ts}", line)


def _ts_arg(args, i, name, line):
    if len(args) <= i or args[i] is None:
        return datetime.datetime.now()
    return _dt_from_ts(_num(args, i, name, line), name, line)


def _month_name(a, line):
    _need(a, 1, 1, "اسم_الشهر", line)
    m = _int(a, 0, "اسم_الشهر", line)
    if not 1 <= m <= 12:
        raise SahlError(f"رقم الشهر لازم يكون من 1 لـ 12، جاله {m}", line)
    return MONTHS_AR[m - 1]


def _weekday_name(a, line):
    _need(a, 0, 1, "يوم_الاسبوع_عربي", line)
    return DAYS_AR[_ts_arg(a, 0, "يوم_الاسبوع_عربي", line).weekday()]


def _arabic_date(a, line):
    _need(a, 0, 1, "تاريخ_عربي", line)
    dt = _ts_arg(a, 0, "تاريخ_عربي", line)
    return (f"{DAYS_AR[dt.weekday()]} {dt.day} "
            f"{MONTHS_AR[dt.month - 1]} {dt.year}")


def _arabic_time(a, line):
    _need(a, 0, 1, "وقت_عربي", line)
    dt = _ts_arg(a, 0, "وقت_عربي", line)
    suffix = "صباحاً" if dt.hour < 12 else "مساءً"
    hour12 = dt.hour % 12 or 12
    return f"{hour12:02d}:{dt.minute:02d} {suffix}"


def _is_leap(a, line):
    _need(a, 1, 1, "هل_سنة_كبيسة", line)
    y = _int(a, 0, "هل_سنة_كبيسة", line)
    if y < 1:
        raise SahlError(f"السنة لازم تكون موجبة، جالها {y}", line)
    return _calendar.isleap(y)


def _days_in_month(a, line):
    _need(a, 2, 2, "ايام_في_الشهر", line)
    y = _int(a, 0, "ايام_في_الشهر", line)
    m = _int(a, 1, "ايام_في_الشهر", line)
    if y < 1 or not 1 <= m <= 12:
        raise SahlError(f"سنة/شهر غلط: {y}/{m} — الشهر من 1 لـ 12", line)
    return _calendar.monthrange(y, m)[1]


def _month_calendar(a, line):
    """تقويم_شهر(سنة، شهر): قائمة أسابيع، كل أسبوع 7 أرقام تبدأ
    بالاثنين، والصفر مكان فاضي قبل أول الشهر وبعده."""
    _need(a, 2, 2, "تقويم_شهر", line)
    y = _int(a, 0, "تقويم_شهر", line)
    m = _int(a, 1, "تقويم_شهر", line)
    if y < 1 or not 1 <= m <= 12:
        raise SahlError(f"سنة/شهر غلط: {y}/{m} — الشهر من 1 لـ 12", line)
    return _calendar.monthcalendar(y, m)


def _add_months(a, line, per, name):
    _need(a, 2, 2, name, line)
    dt = _dt_from_ts(_num(a, 0, name, line), name, line)
    n = _int(a, 1, name, line) * per
    total = (dt.year * 12 + (dt.month - 1)) + n
    year, month = divmod(total, 12)
    month += 1
    if year < 1 or year > 9999:
        raise SahlError(f"الناتج بره نطاق السنين المعقول: {year}", line)
    day = min(dt.day, _calendar.monthrange(year, month)[1])
    try:
        out = dt.replace(year=year, month=month, day=day)
    except ValueError as e:
        raise SahlError(f"تاريخ ناتج غلط: {e}", line)
    return int(out.timestamp())


def _start_of_day(a, line):
    _need(a, 0, 1, "بداية_اليوم", line)
    dt = _ts_arg(a, 0, "بداية_اليوم", line)
    return int(dt.replace(hour=0, minute=0, second=0,
                          microsecond=0).timestamp())


def _days_between(a, line):
    _need(a, 2, 2, "فرق_ايام_بين", line)
    d1 = _dt_from_ts(_num(a, 0, "فرق_ايام_بين", line),
                     "فرق_ايام_بين", line).date()
    d2 = _dt_from_ts(_num(a, 1, "فرق_ايام_بين", line),
                     "فرق_ايام_بين", line).date()
    return (d2 - d1).days


def _age_from(a, line):
    _need(a, 1, 2, "حساب_العمر", line)
    birth = _dt_from_ts(_num(a, 0, "حساب_العمر", line),
                        "حساب_العمر", line).date()
    at = _ts_arg(a, 1, "حساب_العمر", line).date()
    if at < birth:
        raise SahlError("تاريخ الميلاد بعد تاريخ الحساب — العمر ماينفعش "
                        "يكون سالب", line)
    years = at.year - birth.year
    months = at.month - birth.month
    days = at.day - birth.day
    if days < 0:
        months -= 1
        prev_month = at.month - 1 or 12
        prev_year = at.year if at.month > 1 else at.year - 1
        days += _calendar.monthrange(prev_year, prev_month)[1]
    if months < 0:
        years -= 1
        months += 12
    return {"سنين": years, "شهور": months, "ايام": days,
            "years": years, "months": months, "days": days}


def _format_duration(a, line):
    _need(a, 1, 1, "تنسيق_مدة", line)
    total = _int(a, 0, "تنسيق_مدة", line)
    if total < 0:
        raise SahlError("المدة ماينفعش تكون سالبة", line)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _arabic_unit(n, one, two, few, many):
    if n == 1:
        return one
    if n == 2:
        return two
    if 3 <= n <= 10:
        return f"{n} {few}"
    return f"{n} {many}"


def _arabic_duration(a, line):
    _need(a, 1, 1, "مدة_عربية", line)
    total = _int(a, 0, "مدة_عربية", line)
    if total < 0:
        raise SahlError("المدة ماينفعش تكون سالبة", line)
    if total == 0:
        return "صفر ثانية"
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    parts = []
    if days:
        parts.append(_arabic_unit(days, "يوم", "يومين", "أيام", "يوماً"))
    if hours:
        parts.append(_arabic_unit(hours, "ساعة", "ساعتين", "ساعات", "ساعة"))
    if minutes:
        parts.append(_arabic_unit(minutes, "دقيقة", "دقيقتين",
                                  "دقائق", "دقيقة"))
    if seconds:
        parts.append(_arabic_unit(seconds, "ثانية", "ثانيتين",
                                  "ثوانٍ", "ثانية"))
    return " و".join(parts[:2])


# ================= ملفات خاصة بالتطبيق =================

def files_root():
    env = os.environ.get("SAHL_FILES_DIR")
    root = os.path.abspath(env) if env else os.path.join(
        os.getcwd(), ".sahl-files")
    return root


def _safe_path(name, fn_name, line, create_parent=False):
    if not isinstance(name, str) or not name.strip():
        raise SahlError(f"الدالة «{fn_name}» مستنية اسم ملف نصي مش فاضي",
                        line)
    if "\x00" in name:
        raise SahlError(f"اسم الملف فيه حرف ممنوع: {name!r}", line)
    # مسار مطلق أو ويندوز أو هروب: مرفوض — الملفات جوه مجلد التطبيق بس
    if os.path.isabs(name) or re.match(r"^[A-Za-z]:", name) \
            or name.startswith("\\\\"):
        raise SahlError(
            f"مسار مطلق مرفوض «{name}» — ملفات سهل نسبية جوه مجلد "
            "التطبيق الخاص بس (زي «ملاحظات.txt» أو «بيانات/يوم.csv»)",
            line)
    root = files_root()
    full = os.path.realpath(os.path.join(root, name.replace("\\", "/")))
    if full != root and not full.startswith(root + os.sep):
        raise SahlError(
            f"المسار «{name}» بيهرب بره مجلد التطبيق الخاص — مرفوض", line)
    if create_parent:
        os.makedirs(os.path.dirname(full) or root, exist_ok=True)
    return full


def _rel(full):
    return os.path.relpath(full, files_root()).replace(os.sep, "/")


def _write_bytes(name, data, fn_name, line, append=False):
    if len(data) > MAX_FILE_BYTES:
        raise SahlError(
            f"الملف أكبر من الحد {MAX_FILE_BYTES // (1024 * 1024)}MB", line)
    full = _safe_path(name, fn_name, line, create_parent=True)
    if os.path.isdir(full):
        raise SahlError(f"«{name}» مجلد مش ملف", line)
    try:
        with open(full, "ab" if append else "wb") as f:
            f.write(data)
    except OSError as e:
        raise SahlError(f"مش قادر أكتب الملف «{name}»: {e}", line)
    return True


def _read_bytes(name, fn_name, line):
    full = _safe_path(name, fn_name, line)
    if os.path.isdir(full):
        raise SahlError(f"«{name}» مجلد مش ملف — استخدم قائمة_ملفات", line)
    if not os.path.isfile(full):
        raise SahlError(f"الملف «{name}» مش موجود في مجلد التطبيق", line)
    if os.path.getsize(full) > MAX_FILE_BYTES:
        raise SahlError(
            f"الملف «{name}» أكبر من الحد "
            f"{MAX_FILE_BYTES // (1024 * 1024)}MB", line)
    try:
        with open(full, "rb") as f:
            return f.read()
    except OSError as e:
        raise SahlError(f"مش قادر أقرا الملف «{name}»: {e}", line)


def _write_file(a, line):
    _need(a, 2, 2, "اكتب_ملف", line)
    return _write_bytes(_text(a, 0, "اكتب_ملف", line),
                        to_text(a[1]).encode("utf-8"), "اكتب_ملف", line)


def _append_file(a, line):
    _need(a, 2, 2, "ضيف_لملف", line)
    return _write_bytes(_text(a, 0, "ضيف_لملف", line),
                        to_text(a[1]).encode("utf-8"), "ضيف_لملف", line,
                        append=True)


def _read_file(a, line):
    _need(a, 1, 2, "اقرا_ملف", line)
    name = _text(a, 0, "اقرا_ملف", line)
    full = _safe_path(name, "اقرا_ملف", line)
    if not os.path.isfile(full):
        if len(a) > 1:
            return a[1]
        raise SahlError(f"الملف «{name}» مش موجود في مجلد التطبيق", line)
    raw = _read_bytes(name, "اقرا_ملف", line)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise SahlError(f"الملف «{name}» مش نص UTF-8 — استخدم "
                        "اقرا_ملف_ثنائي للملفات الثنائية", line)


def _read_file_b64(a, line):
    _need(a, 1, 1, "اقرا_ملف_ثنائي", line)
    return base64.b64encode(
        _read_bytes(_text(a, 0, "اقرا_ملف_ثنائي", line),
                    "اقرا_ملف_ثنائي", line)).decode("ascii")


def _write_file_b64(a, line):
    _need(a, 2, 2, "اكتب_ملف_ثنائي", line)
    name = _text(a, 0, "اكتب_ملف_ثنائي", line)
    text = _text(a, 1, "اكتب_ملف_ثنائي", line)
    try:
        raw = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        raise SahlError("نص أساس64 (base64) غلط ومش قابل للفك", line)
    return _write_bytes(name, raw, "اكتب_ملف_ثنائي", line)


def _file_exists(a, line):
    _need(a, 1, 1, "هل_ملف_موجود", line)
    return os.path.exists(_safe_path(
        _text(a, 0, "هل_ملف_موجود", line), "هل_ملف_موجود", line))


def _delete_file(a, line):
    _need(a, 1, 1, "امسح_ملف", line)
    name = _text(a, 0, "امسح_ملف", line)
    full = _safe_path(name, "امسح_ملف", line)
    if not os.path.exists(full):
        return False
    try:
        if os.path.isdir(full):
            shutil.rmtree(full)
        else:
            os.remove(full)
    except OSError as e:
        raise SahlError(f"مش قادر أمسح «{name}»: {e}", line)
    return True


def _list_files(a, line):
    _need(a, 0, 1, "قائمة_ملفات", line)
    name = _text(a, 0, "قائمة_ملفات", line) if a else "."
    full = _safe_path(name, "قائمة_ملفات", line)
    if not os.path.isdir(full):
        if not os.path.exists(full):
            return []
        raise SahlError(f"«{name}» ملف مش مجلد", line)
    return sorted(os.listdir(full))


def _file_info(a, line):
    _need(a, 1, 1, "بيانات_ملف", line)
    name = _text(a, 0, "بيانات_ملف", line)
    full = _safe_path(name, "بيانات_ملف", line)
    if not os.path.exists(full):
        raise SahlError(f"الملف «{name}» مش موجود في مجلد التطبيق", line)
    st = os.stat(full)
    is_dir = os.path.isdir(full)
    return {"الاسم": os.path.basename(full), "المسار": _rel(full),
            "الحجم": 0 if is_dir else st.st_size, "مجلد": is_dir,
            "اخر_تعديل": int(st.st_mtime),
            "name": os.path.basename(full), "path": _rel(full),
            "size": 0 if is_dir else st.st_size, "is_dir": is_dir,
            "modified": int(st.st_mtime)}


def _make_dir(a, line):
    _need(a, 1, 1, "انشئ_مجلد", line)
    name = _text(a, 0, "انشئ_مجلد", line)
    full = _safe_path(name, "انشئ_مجلد", line)
    if os.path.isfile(full):
        raise SahlError(f"«{name}» ملف موجود أصلاً، مش مجلد", line)
    os.makedirs(full, exist_ok=True)
    return True


def _copy_file(a, line, move=False):
    name = "انقل_ملف" if move else "انسخ_ملف"
    _need(a, 2, 2, name, line)
    src = _text(a, 0, name, line)
    dst = _text(a, 1, name, line)
    raw = _read_bytes(src, name, line)
    _write_bytes(dst, raw, name, line)
    if move:
        os.remove(_safe_path(src, name, line))
    return True


def _files_dir(a, line):
    _need(a, 0, 0, "مجلد_الملفات", line)
    os.makedirs(files_root(), exist_ok=True)
    return files_root()


# ================= CSV / XML / ZIP =================

def _csv_sep(a, i, name, line):
    if len(a) <= i or a[i] is None:
        return ","
    sep = _text(a, i, name, line)
    if len(sep) != 1:
        raise SahlError(f"فاصل CSV لازم يكون حرف واحد، جاله «{sep}»", line)
    return sep


def _parse_csv(a, line):
    """حلل_csv(نص، فاصل؟): أول سطر عناوين، وكل سطر بعده قاموس.
    القيم نصوص زي ما هي (حوّل برقم() لو محتاج أرقام)."""
    _need(a, 1, 2, "حلل_csv", line)
    text = _text(a, 0, "حلل_csv", line)
    sep = _csv_sep(a, 1, "حلل_csv", line)
    try:
        rows = [r for r in _csv.reader(io.StringIO(text), delimiter=sep)
                if r]
    except _csv.Error as e:
        raise SahlError(f"نص CSV غلط: {e}", line)
    if not rows:
        return []
    header = rows[0]
    if len(set(header)) != len(header):
        raise SahlError(f"عناوين CSV مكررة: {header}", line)
    out = []
    for idx, row in enumerate(rows[1:], start=2):
        if len(row) != len(header):
            raise SahlError(
                f"سطر CSV رقم {idx} فيه {len(row)} قيمة والعناوين "
                f"{len(header)}", line)
        out.append(dict(zip(header, row)))
    return out


def _to_csv(a, line):
    """الى_csv(صفوف، فاصل؟): صفوف قواميس (العناوين من أول قاموس)
    أو قوائم (أول قائمة عناوين لو عايز)."""
    _need(a, 1, 2, "الى_csv", line)
    rows = a[0]
    if not isinstance(rows, list):
        raise SahlError("الدالة «الى_csv» مستنية قائمة صفوف "
                        "(قواميس أو قوائم)", line)
    sep = _csv_sep(a, 1, "الى_csv", line)
    buf = io.StringIO()
    writer = _csv.writer(buf, delimiter=sep, lineterminator="\n")
    if rows and all(isinstance(r, dict) for r in rows):
        header = list(rows[0].keys())
        writer.writerow([to_text(h) for h in header])
        for r in rows:
            writer.writerow([to_text(r.get(h, "")) for h in header])
    elif all(isinstance(r, list) for r in rows):
        width = len(rows[0]) if rows else 0
        for idx, r in enumerate(rows):
            if len(r) != width:
                raise SahlError(
                    f"صف CSV رقم {idx + 1} طوله {len(r)} والمتوقع {width}",
                    line)
            writer.writerow([to_text(v) for v in r])
    elif not rows:
        return ""
    else:
        raise SahlError("صفوف CSV لازم تكون كلها قواميس أو كلها قوائم",
                        line)
    return buf.getvalue()


def _xml_node(elem, depth, line):
    if depth > 100:
        raise SahlError("XML متداخل بعمق أكتر من 100 مستوى", line)
    children = [_xml_node(c, depth + 1, line) for c in list(elem)]
    text = (elem.text or "").strip()
    return {"الوسم": elem.tag, "النص": text,
            "الخصائص": dict(elem.attrib), "الابناء": children,
            "tag": elem.tag, "text": text,
            "attrs": dict(elem.attrib), "children": children}


def _parse_xml(a, line):
    _need(a, 1, 1, "حلل_xml", line)
    text = _text(a, 0, "حلل_xml", line)
    if len(text.encode("utf-8")) > MAX_XML_BYTES:
        raise SahlError("نص XML أكبر من الحد 5MB", line)
    if re.search(r"<!DOCTYPE|<!ENTITY", text, re.IGNORECASE):
        raise SahlError("XML فيه DOCTYPE/ENTITY — مرفوض للأمان "
                        "(هجمات XXE وتوسيع الكيانات)", line)
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise SahlError(f"نص XML غلط: {e}", line)
    return _xml_node(root, 0, line)


def _xml_from_node(node, line, depth=0):
    if depth > 100:
        raise SahlError("قاموس XML متداخل بعمق أكتر من 100 مستوى", line)
    if not isinstance(node, dict):
        raise SahlError("الى_xml مستنية قاموس من حلل_xml أو "
                        "{وسم: قيمة}", line)
    tag = node.get("الوسم", node.get("tag"))
    if tag is None:
        # قاموس بسيط {جذر: {...}} — مفتاح واحد بس
        keys = [k for k in node if isinstance(k, str)]
        if len(keys) != 1:
            raise SahlError("الى_xml: القاموس البسيط لازم يكون فيه "
                            "مفتاح جذر واحد بس", line)
        tag = keys[0]
        value = node[tag]
        if isinstance(value, dict) and ("الوسم" in value or "tag" in value):
            return _xml_from_node(value, line, depth)
        node = {"الوسم": tag,
                "النص": "" if isinstance(value, (dict, list))
                else to_text(value),
                "الخصائص": {},
                "الابناء": _xml_children_of(value, line, depth)}
        tag = node["الوسم"]
    if not isinstance(tag, str) or not re.match(
            r"^[A-Za-z_؀-ۿ][\w.\-؀-ۿ]*$", tag):
        raise SahlError(f"اسم وسم XML غلط: «{tag}»", line)
    attrs = node.get("الخصائص", node.get("attrs", {})) or {}
    if not isinstance(attrs, dict):
        raise SahlError("خصائص XML لازم تكون قاموس", line)
    from xml.sax.saxutils import escape as _xml_escape
    from xml.sax.saxutils import quoteattr as _xml_quote
    # أسماء الخصائص بتتحقق زي الوسم (موجة D): قبل كده مفتاح
    # فيه مسافة/علامة تنصيص كان بيحقن خصائص/وسوم في الناتج
    for k in attrs:
        if not isinstance(k, str) or not re.match(
                r"^[A-Za-z_؀-ۿ][\w.\-؀-ۿ]*(:[\w.\-؀-ۿ]+)?$", k):
            raise SahlError(f"اسم خاصية XML غلط: «{k}»", line)
    attr_text = "".join(
        f" {k}={_xml_quote(to_text(v))}" for k, v in attrs.items())
    children = node.get("الابناء", node.get("children", [])) or []
    if not isinstance(children, list):
        raise SahlError("أبناء XML لازم يكونوا قائمة", line)
    text = node.get("النص", node.get("text", "")) or ""
    inner = _xml_escape(to_text(text)) + "".join(
        _xml_from_node(c, line, depth + 1) for c in children)
    if not inner:
        return f"<{tag}{attr_text}/>"
    return f"<{tag}{attr_text}>{inner}</{tag}>"


def _xml_children_of(value, line, depth):
    if isinstance(value, dict):
        return [{"الوسم": k,
                 "النص": "" if isinstance(v, (dict, list)) else to_text(v),
                 "الخصائص": {},
                 "الابناء": _xml_children_of(v, line, depth + 1)}
                for k, v in value.items()]
    if isinstance(value, list):
        return [{"الوسم": "عنصر",
                 "النص": "" if isinstance(v, (dict, list)) else to_text(v),
                 "الخصائص": {},
                 "الابناء": _xml_children_of(v, line, depth + 1)}
                for v in value]
    return []


def _to_xml(a, line):
    _need(a, 1, 1, "الى_xml", line)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + \
        _xml_from_node(a[0], line)


def _zip_files(a, line):
    _need(a, 2, 2, "اضغط_ملفات", line)
    zip_name = _text(a, 0, "اضغط_ملفات", line)
    names = a[1]
    if not isinstance(names, list) or not names:
        raise SahlError("الدالة «اضغط_ملفات» مستنية قائمة أسماء ملفات "
                        "مش فاضية", line)
    full = _safe_path(zip_name, "اضغط_ملفات", line, create_parent=True)
    total = 0
    try:
        with zipfile.ZipFile(full, "w", zipfile.ZIP_DEFLATED) as z:
            for name in names:
                if not isinstance(name, str):
                    raise SahlError("أسماء الملفات المضغوطة لازم تكون نصوص",
                                    line)
                raw = _read_bytes(name, "اضغط_ملفات", line)
                total += len(raw)
                if total > MAX_ZIP_TOTAL:
                    raise SahlError("حجم الملفات المضغوطة أكبر من الحد "
                                    "50MB", line)
                z.writestr(name.replace("\\", "/"), raw)
    except SahlError:
        if os.path.exists(full):
            os.remove(full)
        raise
    except OSError as e:
        raise SahlError(f"مش قادر أنشئ المضغوط «{zip_name}»: {e}", line)
    return os.path.getsize(full)


def _open_zip(name, fn_name, line):
    full = _safe_path(name, fn_name, line)
    if not os.path.isfile(full):
        raise SahlError(f"الملف المضغوط «{name}» مش موجود", line)
    try:
        return zipfile.ZipFile(full)
    except zipfile.BadZipFile:
        raise SahlError(f"«{name}» مش ملف ZIP سليم", line)


def _zip_list(a, line):
    _need(a, 1, 1, "قائمة_مضغوط", line)
    with _open_zip(_text(a, 0, "قائمة_مضغوط", line),
                   "قائمة_مضغوط", line) as z:
        return [i.filename for i in z.infolist() if not i.is_dir()]


def _zip_read(a, line):
    _need(a, 2, 2, "اقرا_من_مضغوط", line)
    zip_name = _text(a, 0, "اقرا_من_مضغوط", line)
    entry = _text(a, 1, "اقرا_من_مضغوط", line)
    with _open_zip(zip_name, "اقرا_من_مضغوط", line) as z:
        try:
            info = z.getinfo(entry)
        except KeyError:
            raise SahlError(f"مفيش «{entry}» جوه المضغوط «{zip_name}»",
                            line)
        if info.file_size > MAX_FILE_BYTES:
            raise SahlError(f"«{entry}» أكبر من الحد 20MB", line)
        raw = z.read(entry)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return base64.b64encode(raw).decode("ascii")


def _unzip_files(a, line):
    _need(a, 1, 2, "فك_ضغط", line)
    zip_name = _text(a, 0, "فك_ضغط", line)
    dest = _text(a, 1, "فك_ضغط", line) if len(a) > 1 else "."
    _safe_path(dest, "فك_ضغط", line)
    written = []
    total = 0
    with _open_zip(zip_name, "فك_ضغط", line) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            total += info.file_size
            if total > MAX_ZIP_TOTAL:
                raise SahlError("حجم فك الضغط أكبر من الحد 50MB", line)
            if info.filename.startswith(("/", "\\")) or ".." in \
                    info.filename.replace("\\", "/").split("/"):
                raise SahlError(
                    f"مدخل مضغوط بيهرب بره مجلد الفك «{info.filename}» "
                    "— مرفوض (zip-slip)", line)
            target = os.path.join(dest, info.filename) \
                if dest != "." else info.filename
            # _safe_path بيرفض الهروب (zip-slip) والمسارات المطلقة
            _safe_path(target, "فك_ضغط", line)
            _write_bytes(target, z.read(info.filename), "فك_ضغط", line)
            written.append(target.replace("\\", "/"))
    return written


def _chart_data(a, line):
    """بيانات_رسم(قيم، تسميات؟): صفوف {تسمية، قيمة، نسبة} للرسم
    البياني — بيتحقق من الأرقام والتسميات قبل الرسم."""
    _need(a, 1, 2, "بيانات_رسم", line)
    values = a[0]
    if not isinstance(values, list) or not values:
        raise SahlError("بيانات_رسم مستنية قائمة قيم مش فاضية", line)
    labels = a[1] if len(a) > 1 else None
    if labels is not None:
        if not isinstance(labels, list) or len(labels) != len(values):
            raise SahlError(
                f"تسميات الرسم لازم تكون قائمة بنفس عدد القيم "
                f"({len(values)})", line)
    nums = []
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise SahlError("قيم الرسم البياني لازم تكون أرقام", line)
        nums.append(v)
    total = sum(nums)
    out = []
    for i, v in enumerate(nums):
        label = to_text(labels[i]) if labels else str(i + 1)
        pct = round(v / total * 100, 1) if total else 0
        out.append({"تسمية": label, "قيمة": v, "نسبة": pct,
                    "label": label, "value": v, "percent": pct})
    return out


# ================= صور =================

def _check_image_size(w, h, name, line):
    if not (1 <= w <= MAX_IMAGE_DIM and 1 <= h <= MAX_IMAGE_DIM):
        raise SahlError(
            f"أبعاد الصورة لازم تكون من 1 لـ {MAX_IMAGE_DIM}، جالها "
            f"{w}x{h}", line)
    if w * h > MAX_IMAGE_PIXELS:
        raise SahlError("الصورة أكبر من حد 40 مليون بكسل", line)


def _image_format_of(name):
    ext = os.path.splitext(name.lower())[1].lstrip(".")
    return {"jpg": "jpeg", "jpeg": "jpeg", "png": "png",
            "bmp": "bmp", "webp": "webp", "gif": "gif"}.get(ext, ext)


# ---- محرك PNG/BMP مدمج (من غير Pillow) ----
def _png_decode(raw, line):
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise SahlError("الملف مش صورة PNG سليمة", line)
    pos, idat, plte, trns = 8, b"", None, None
    width = height = bit_depth = color_type = interlace = None
    while pos + 8 <= len(raw):
        length = struct.unpack(">I", raw[pos:pos + 4])[0]
        ctype = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _c, _f, interlace = \
                struct.unpack(">IIBBBBB", data[:13])
        elif ctype == b"PLTE":
            plte = data
        elif ctype == b"tRNS":
            trns = data
        elif ctype == b"IDAT":
            idat += data
        elif ctype == b"IEND":
            break
    if width is None:
        raise SahlError("صورة PNG ناقصة الترويسة", line)
    if interlace:
        raise SahlError("صورة PNG متداخلة (interlaced) محتاجة Pillow في "
                        "المفسر — في APK بتشتغل عادي", line)
    if bit_depth not in (8, 16):
        raise SahlError(f"عمق بت PNG {bit_depth} مش مدعوم في المفسر من "
                        "غير Pillow", line)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        raise SahlError(f"نوع لون PNG {color_type} مش مدعوم", line)
    _check_image_size(width, height, "معلومات_صورة", line)
    try:
        scan = zlib.decompress(idat)
    except zlib.error:
        raise SahlError("بيانات PNG تالفة", line)
    step = channels * (bit_depth // 8)
    stride = width * step
    pixels = bytearray(width * height * 4)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        if p + 1 + stride > len(scan):
            raise SahlError("بيانات PNG ناقصة", line)
        ftype = scan[p]
        row = bytearray(scan[p + 1:p + 1 + stride])
        p += 1 + stride
        for i in range(stride):
            left = row[i - step] if i >= step else 0
            up = prev[i]
            up_left = prev[i - step] if i >= step else 0
            if ftype == 1:
                row[i] = (row[i] + left) & 0xFF
            elif ftype == 2:
                row[i] = (row[i] + up) & 0xFF
            elif ftype == 3:
                row[i] = (row[i] + (left + up) // 2) & 0xFF
            elif ftype == 4:
                pa = abs(up - up_left)
                pb = abs(left - up_left)
                pc = abs(left + up - 2 * up_left)
                pred = left if (pa <= pb and pa <= pc) else \
                    (up if pb <= pc else up_left)
                row[i] = (row[i] + pred) & 0xFF
            elif ftype != 0:
                raise SahlError("مرشح PNG مش معروف", line)
        prev = row
        for x in range(width):
            src = x * step
            vals = [row[src + c * (bit_depth // 8)] for c in range(channels)]
            dst = (y * width + x) * 4
            if color_type == 0:
                r = g = b = vals[0]
                alpha = 255
            elif color_type == 2:
                r, g, b = vals
                alpha = 255
            elif color_type == 3:
                idx = vals[0] * 3
                if plte is None or idx + 2 >= len(plte):
                    raise SahlError("لوحة ألوان PNG ناقصة", line)
                r, g, b = plte[idx], plte[idx + 1], plte[idx + 2]
                alpha = trns[vals[0]] if trns and vals[0] < len(trns) else 255
            elif color_type == 4:
                r = g = b = vals[0]
                alpha = vals[1]
            else:
                r, g, b, alpha = vals
            pixels[dst:dst + 4] = bytes((r, g, b, alpha))
    return width, height, pixels


def _png_encode(width, height, pixels):
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(ctype, data):
        return struct.pack(">I", len(data)) + ctype + data + \
            struct.pack(">I", binascii.crc32(ctype + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height,
                                         8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def _bmp_decode(raw, line):
    if raw[:2] != b"BM" or len(raw) < 54:
        raise SahlError("الملف مش صورة BMP سليمة", line)
    offset = struct.unpack("<I", raw[10:14])[0]
    width = struct.unpack("<i", raw[18:22])[0]
    height_raw = struct.unpack("<i", raw[22:26])[0]
    bpp = struct.unpack("<H", raw[28:30])[0]
    compression = struct.unpack("<I", raw[30:34])[0]
    if bpp not in (24, 32) or compression != 0:
        raise SahlError("BMP مدعوم 24/32 بت من غير ضغط بس في المفسر "
                        "من غير Pillow", line)
    height = abs(height_raw)
    _check_image_size(width, height, "معلومات_صورة", line)
    bytes_pp = bpp // 8
    row_size = ((width * bytes_pp + 3) // 4) * 4
    pixels = bytearray(width * height * 4)
    for y in range(height):
        src_y = y if height_raw < 0 else height - 1 - y
        base = offset + src_y * row_size
        for x in range(width):
            s = base + x * bytes_pp
            if s + bytes_pp > len(raw):
                raise SahlError("بيانات BMP ناقصة", line)
            b, g, r = raw[s], raw[s + 1], raw[s + 2]
            alpha = raw[s + 3] if bytes_pp == 4 else 255
            dst = (y * width + x) * 4
            pixels[dst:dst + 4] = bytes((r, g, b, alpha))
    return width, height, pixels


def _bmp_encode(width, height, pixels):
    row_size = ((width * 3 + 3) // 4) * 4
    data_size = row_size * height
    out = bytearray()
    out += b"BM" + struct.pack("<IHHI", 54 + data_size, 0, 0, 54)
    out += struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0,
                       data_size, 2835, 2835, 0, 0)
    pad = b"\x00" * (row_size - width * 3)
    for y in range(height - 1, -1, -1):
        for x in range(width):
            s = (y * width + x) * 4
            out += bytes((pixels[s + 2], pixels[s + 1], pixels[s]))
        out += pad
    return bytes(out)


def _load_pixels(name, fn_name, line):
    """(عرض، طول، RGBA bytearray، صيغة) — Pillow لو موجودة."""
    raw = _read_bytes(name, fn_name, line)
    try:
        from PIL import Image
    except ImportError:
        fmt = _image_format_of(name)
        if fmt == "png":
            w, h, px = _png_decode(raw, line)
            return w, h, px, "png"
        if fmt == "bmp":
            w, h, px = _bmp_decode(raw, line)
            return w, h, px, "bmp"
        raise SahlError(
            f"صيغة الصورة «{fmt}» محتاجة Pillow في المفسر — PNG/BMP "
            "بيشتغلوا من غيرها، وفي APK كل الصيغ بـ Bitmap", line)
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception:
        raise SahlError(f"«{name}» مش صورة سليمة أو صيغتها مش مدعومة",
                        line)
    _check_image_size(img.width, img.height, fn_name, line)
    rgba = img.convert("RGBA")
    return img.width, img.height, bytearray(rgba.tobytes()), \
        (img.format or _image_format_of(name)).lower()


def _save_pixels(name, width, height, pixels, fn_name, line):
    _check_image_size(width, height, fn_name, line)
    fmt = _image_format_of(name)
    try:
        from PIL import Image
    except ImportError:
        if fmt == "png":
            return _write_bytes(name, _png_encode(width, height, pixels),
                                fn_name, line)
        if fmt == "bmp":
            return _write_bytes(name, _bmp_encode(width, height, pixels),
                                fn_name, line)
        raise SahlError(
            f"حفظ «{fmt}» محتاج Pillow في المفسر — احفظ PNG/BMP، "
            "وفي APK JPEG/WebP بـ Bitmap", line)
    img = Image.frombytes("RGBA", (width, height), bytes(pixels))
    buf = io.BytesIO()
    try:
        if fmt in ("jpeg", "bmp"):
            img.convert("RGB").save(buf, format=fmt.upper())
        elif fmt in ("png", "webp", "gif"):
            img.save(buf, format=fmt.upper())
        else:
            raise SahlError(f"صيغة حفظ صورة مش مدعومة «{fmt}» — "
                            "png/jpg/webp/bmp", line)
    except SahlError:
        raise
    except Exception as e:
        raise SahlError(f"مش قادر أحفظ الصورة «{name}»: {e}", line)
    return _write_bytes(name, buf.getvalue(), fn_name, line)


def _resize_pixels(w, h, px, new_w, new_h):
    out = bytearray(new_w * new_h * 4)
    for y in range(new_h):
        src_y = (y + 0.5) * h / new_h - 0.5
        y0 = max(0, int(src_y // 1))
        y1 = min(h - 1, y0 + 1)
        fy = min(1.0, max(0.0, src_y - y0))
        for x in range(new_w):
            src_x = (x + 0.5) * w / new_w - 0.5
            x0 = max(0, int(src_x // 1))
            x1 = min(w - 1, x0 + 1)
            fx = min(1.0, max(0.0, src_x - x0))
            dst = (y * new_w + x) * 4
            for c in range(4):
                top = px[(y0 * w + x0) * 4 + c] * (1 - fx) + \
                    px[(y0 * w + x1) * 4 + c] * fx
                bottom = px[(y1 * w + x0) * 4 + c] * (1 - fx) + \
                    px[(y1 * w + x1) * 4 + c] * fx
                out[dst + c] = round(top * (1 - fy) + bottom * fy)
    return out


def _image_info(a, line):
    _need(a, 1, 1, "معلومات_صورة", line)
    name = _text(a, 0, "معلومات_صورة", line)
    w, h, _px, fmt = _load_pixels(name, "معلومات_صورة", line)
    size = os.path.getsize(_safe_path(name, "معلومات_صورة", line))
    return {"عرض": w, "طول": h, "صيغة": fmt, "الحجم": size,
            "width": w, "height": h, "format": fmt, "size": size}


def _resize_image(a, line):
    _need(a, 4, 4, "غير_حجم_صورة", line)
    src = _text(a, 0, "غير_حجم_صورة", line)
    dst = _text(a, 1, "غير_حجم_صورة", line)
    new_w = _int(a, 2, "غير_حجم_صورة", line)
    new_h = _int(a, 3, "غير_حجم_صورة", line)
    _check_image_size(new_w, new_h, "غير_حجم_صورة", line)
    w, h, px, _fmt = _load_pixels(src, "غير_حجم_صورة", line)
    _save_pixels(dst, new_w, new_h,
                 _resize_pixels(w, h, px, new_w, new_h),
                 "غير_حجم_صورة", line)
    return {"عرض": new_w, "طول": new_h, "width": new_w, "height": new_h}


def _thumbnail_image(a, line):
    _need(a, 3, 3, "صورة_مصغرة", line)
    src = _text(a, 0, "صورة_مصغرة", line)
    dst = _text(a, 1, "صورة_مصغرة", line)
    max_dim = _int(a, 2, "صورة_مصغرة", line)
    if max_dim < 1:
        raise SahlError("أقصى بعد للمصغرة لازم يكون موجب", line)
    w, h, px, _fmt = _load_pixels(src, "صورة_مصغرة", line)
    scale = min(1.0, max_dim / max(w, h))
    new_w = max(1, round(w * scale))
    new_h = max(1, round(h * scale))
    _save_pixels(dst, new_w, new_h,
                 _resize_pixels(w, h, px, new_w, new_h),
                 "صورة_مصغرة", line)
    return {"عرض": new_w, "طول": new_h, "width": new_w, "height": new_h}


def _crop_image(a, line):
    _need(a, 6, 6, "قص_صورة", line)
    src = _text(a, 0, "قص_صورة", line)
    dst = _text(a, 1, "قص_صورة", line)
    x = _int(a, 2, "قص_صورة", line)
    y = _int(a, 3, "قص_صورة", line)
    cw = _int(a, 4, "قص_صورة", line)
    ch = _int(a, 5, "قص_صورة", line)
    w, h, px, _fmt = _load_pixels(src, "قص_صورة", line)
    if x < 0 or y < 0 or cw < 1 or ch < 1 or x + cw > w or y + ch > h:
        raise SahlError(
            f"مستطيل القص ({x},{y},{cw}x{ch}) بره الصورة {w}x{h}", line)
    out = bytearray(cw * ch * 4)
    for row in range(ch):
        s = ((y + row) * w + x) * 4
        out[row * cw * 4:(row + 1) * cw * 4] = px[s:s + cw * 4]
    _save_pixels(dst, cw, ch, out, "قص_صورة", line)
    return {"عرض": cw, "طول": ch, "width": cw, "height": ch}


def _rotate_image(a, line):
    _need(a, 3, 3, "دور_صورة", line)
    src = _text(a, 0, "دور_صورة", line)
    dst = _text(a, 1, "دور_صورة", line)
    degrees = _int(a, 2, "دور_صورة", line) % 360
    if degrees % 90 != 0:
        raise SahlError("تدوير الصورة بمضاعفات 90 درجة بس (90/180/270)",
                        line)
    w, h, px, _fmt = _load_pixels(src, "دور_صورة", line)
    if degrees == 0:
        out_w, out_h, out = w, h, px
    elif degrees == 180:
        out_w, out_h = w, h
        out = bytearray(len(px))
        for i in range(w * h):
            out[i * 4:i * 4 + 4] = px[(w * h - 1 - i) * 4:
                                       (w * h - i) * 4]
    else:
        out_w, out_h = h, w
        out = bytearray(len(px))
        for y in range(h):
            for x in range(w):
                if degrees == 90:      # مع عقارب الساعة
                    dx, dy = h - 1 - y, x
                else:                  # 270
                    dx, dy = y, w - 1 - x
                s = (y * w + x) * 4
                d = (dy * out_w + dx) * 4
                out[d:d + 4] = px[s:s + 4]
    _save_pixels(dst, out_w, out_h, out, "دور_صورة", line)
    return {"عرض": out_w, "طول": out_h, "width": out_w, "height": out_h}


# ================= PDF بسيط =================

def _pdf_lines_arg(a, i, name, line):
    value = a[i]
    if isinstance(value, str):
        lines = value.split("\n")
    elif isinstance(value, list):
        lines = [to_text(v) for v in value]
    else:
        raise SahlError(f"الدالة «{name}» مستنية نص أو قائمة سطور "
                        "في القيمة رقم 3", line)
    if len(lines) > 10000:
        raise SahlError("سطور PDF أكتر من الحد 10000 سطر", line)
    return lines


def _build_pdf(pages):
    """pages: قائمة (محتوى stream، موارد إضافية dict اسم->كائن bytes).
    بيرجع bytes PDF 1.4 سليم بجدول xref محسوب."""
    objects = []

    def add(body):
        objects.append(body if isinstance(body, bytes)
                       else body.encode("utf-8"))
        return len(objects)

    font_id = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                  "/Encoding /WinAnsiEncoding >>")
    page_ids = []
    content_ids = []
    extra_ids = []
    for content, extras in pages:
        ids = {}
        for key, body in extras.items():
            ids[key] = add(body)
        extra_ids.append(ids)
        content_ids.append(add(
            b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n"
            + content + b"\nendstream"))
    pages_id_placeholder = len(objects) + len(pages) + 1
    for i in range(len(pages)):
        resources = f"<< /Font << /F1 {font_id} 0 R >>"
        if extra_ids[i]:
            xobjects = " ".join(f"/{k} {v} 0 R"
                                for k, v in extra_ids[i].items())
            resources += f" /XObject << {xobjects} >>"
        resources += " >>"
        page_ids.append(add(
            f"<< /Type /Page /Parent {pages_id_placeholder} 0 R "
            f"/MediaBox [0 0 595 842] /Resources {resources} "
            f"/Contents {content_ids[i]} 0 R >>"))
    pages_id = add("<< /Type /Pages /Kids ["
                   + " ".join(f"{i} 0 R" for i in page_ids)
                   + f"] /Count {len(page_ids)} >>")
    assert pages_id == pages_id_placeholder
    catalog_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} "
            f"0 R >>\nstartxref\n{xref}\n%%EOF\n").encode()
    return bytes(out)


def _pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(") \
        .replace(")", "\\)")


def _pdf_text_pages(title, lines, line):
    all_text = title + "\n" + "\n".join(lines)
    try:
        all_text.encode("cp1252")
    except UnicodeEncodeError:
        raise SahlError(
            "PDF في المفسر من غير Pillow وخط عربي بيدعم لاتيني بس — "
            "ثبت Pillow أو شغل في APK (PdfDocument بيرسم العربي)", line)
    wrapped = []
    for raw in lines:
        text = raw
        while len(text) > 95:
            cut = text.rfind(" ", 0, 95)
            if cut <= 0:
                cut = 95
            wrapped.append(text[:cut])
            text = text[cut:].lstrip()
        wrapped.append(text)
    per_page = 42
    chunks = [wrapped[i:i + per_page]
              for i in range(0, max(1, len(wrapped)), per_page)] or [[]]
    pages = []
    for page_no, chunk in enumerate(chunks):
        ops = ["BT /F1 20 Tf 48 790 Td "
               f"({_pdf_escape(title if page_no == 0 else '')}) Tj ET"]
        y = 752
        for text in chunk:
            ops.append(f"BT /F1 12 Tf 48 {y} Td "
                       f"({_pdf_escape(text)}) Tj ET")
            y -= 17
        pages.append(("\n".join(ops).encode("cp1252"), {}))
    return _build_pdf(pages)


def _find_arabic_font():
    candidates = [os.environ.get("SAHL_PDF_FONT", ""),
                  os.path.join(os.path.dirname(__file__), "..", "examples",
                               "ai-chat", "assets", "fonts", "plex.ttf"),
                  "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for path in candidates:
        if path and os.path.isfile(path):
            return os.path.abspath(path)
    return None


def _pdf_image_pages(title, lines):
    """صفحات مرسومة بصور JPEG (عربي متشكل بـ raqm لو متاح)."""
    from PIL import Image, ImageDraw, ImageFont
    font_path = _find_arabic_font()
    if not font_path:
        return None
    page_w, page_h, margin = 1240, 1754, 100
    title_font = ImageFont.truetype(font_path, 52)
    body_font = ImageFont.truetype(font_path, 34)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    def wrap(text, font):
        if not text:
            return [""]
        words, out, current = text.split(" "), [], ""
        for word in words:
            trial = f"{current} {word}".strip()
            if probe.textlength(trial, font=font) <= page_w - 2 * margin \
                    or not current:
                current = trial
            else:
                out.append(current)
                current = word
        if current:
            out.append(current)
        return out

    def is_arabic(text):
        return any("؀" <= c <= "ۿ" for c in text)

    def draw_line(draw, y, text, font, fill=(27, 27, 25)):
        if is_arabic(text):
            draw.text((page_w - margin, y), text, font=font, fill=fill,
                      anchor="ra")
        else:
            draw.text((margin, y), text, font=font, fill=fill, anchor="la")

    wrapped = []
    for raw in lines:
        wrapped.extend(wrap(raw, body_font))
    per_page = 30
    chunks = [wrapped[i:i + per_page]
              for i in range(0, max(1, len(wrapped)), per_page)] or [[]]
    pages = []
    for page_no, chunk in enumerate(chunks):
        img = Image.new("RGB", (page_w, page_h), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        y = margin
        if page_no == 0 and title:
            for part in wrap(title, title_font):
                draw_line(draw, y, part, title_font, fill=(37, 107, 87))
                y += 72
            y += 24
        for text in chunk:
            draw_line(draw, y, text, body_font)
            y += 52
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=88)
        jpeg = buf.getvalue()
        image_obj = (f"<< /Type /XObject /Subtype /Image /Width {page_w} "
                     f"/Height {page_h} /ColorSpace /DeviceRGB "
                     f"/BitsPerComponent 8 /Filter /DCTDecode "
                     f"/Length {len(jpeg)} >>\nstream\n").encode() \
            + jpeg + b"\nendstream"
        content = b"q 595 0 0 842 0 0 cm /Im1 Do Q"
        pages.append((content, {"Im1": image_obj}))
    return _build_pdf(pages)


def _create_pdf(a, line):
    _need(a, 3, 3, "انشئ_pdf", line)
    name = _text(a, 0, "انشئ_pdf", line)
    if not name.lower().endswith(".pdf"):
        raise SahlError(f"اسم ملف PDF لازم ينتهي بـ .pdf، جاله «{name}»",
                        line)
    title = _text(a, 1, "انشئ_pdf", line)
    lines = _pdf_lines_arg(a, 2, "انشئ_pdf", line)
    data = None
    try:
        data = _pdf_image_pages(title, lines)
    except ImportError:
        data = None
    if data is None:
        data = _pdf_text_pages(title, lines, line)
    _write_bytes(name, data, "انشئ_pdf", line)
    return len(data)


# ================= حقن تبعيات + مخزن حالة =================

def _make_di(call_value):
    registry = {}   # name -> {factory, singleton, instance, ready}
    resolving = []

    def register(a, line):
        _need(a, 2, 3, "سجل_خدمة", line)
        name = _text(a, 0, "سجل_خدمة", line).strip()
        if not name:
            raise SahlError("اسم الخدمة ماينفعش يكون فاضي", line)
        singleton = True
        if len(a) > 2:
            opts = a[2]
            if isinstance(opts, bool):
                singleton = opts
            elif isinstance(opts, dict):
                singleton = bool(opts.get("مفرد",
                                          opts.get("singleton", True)))
            else:
                raise SahlError("خيارات سجل_خدمة: منطقي (مفرد؟) أو قاموس "
                                "{\"مفرد\": صح}", line)
        registry[name] = {"factory": a[1], "singleton": singleton,
                          "instance": None, "ready": False}
        return True

    def get(a, line):
        _need(a, 1, 1, "احصل_خدمة", line)
        name = _text(a, 0, "احصل_خدمة", line)
        entry = registry.get(name)
        if entry is None:
            known = "، ".join(sorted(registry)) or "مفيش خدمات مسجلة"
            raise SahlError(f"خدمة «{name}» مش مسجلة — المسجل: {known}",
                            line)
        if entry["singleton"] and entry["ready"]:
            return entry["instance"]
        factory = entry["factory"]
        if _is_callable(factory):
            if name in resolving:
                chain = " ← ".join(resolving + [name])
                raise SahlError(f"اعتماد دائري بين الخدمات: {chain}", line)
            if call_value is None:
                raise SahlError("مصنع الخدمة محتاج مفسر شغال لتنفيذه", line)
            resolving.append(name)
            try:
                instance = call_value(factory, [], line)
            finally:
                resolving.pop()
        else:
            instance = factory
        if entry["singleton"]:
            entry["instance"] = instance
            entry["ready"] = True
        return instance

    def has(a, line):
        _need(a, 1, 1, "هل_خدمة", line)
        return _text(a, 0, "هل_خدمة", line) in registry

    def remove(a, line):
        _need(a, 1, 1, "امسح_خدمة", line)
        return registry.pop(_text(a, 0, "امسح_خدمة", line), None) is not None

    def clear(a, line):
        _need(a, 0, 0, "امسح_الخدمات", line)
        registry.clear()
        return True

    def listing(a, line):
        _need(a, 0, 0, "خدمات_مسجلة", line)
        return sorted(registry)

    return {
        **_both(register, "سجل_خدمة", "register_service"),
        **_both(get, "احصل_خدمة", "get_service"),
        **_both(has, "هل_خدمة", "has_service"),
        **_both(remove, "امسح_خدمة", "remove_service"),
        **_both(clear, "امسح_الخدمات", "clear_services"),
        **_both(listing, "خدمات_مسجلة", "list_services"),
    }


def _make_store(call_value):
    def as_store(value, name, line):
        if isinstance(value, dict) and value.get("__store"):
            return value
        raise SahlError(f"الدالة «{name}» محتاجة مخزن من انشئ_مخزن(...)",
                        line)

    def notify(store, key, value, line):
        state = dict(store["__data"])
        for fn in list(store["__listeners"].values()):
            if call_value is None:
                raise SahlError("مشترك المخزن محتاج مفسر شغال لتنفيذه",
                                line)
            call_value(fn, [key, value, state], line)

    def create(a, line):
        _need(a, 0, 1, "انشئ_مخزن", line)
        initial = a[0] if a else {}
        if initial is None:
            initial = {}
        if not isinstance(initial, dict):
            raise SahlError("انشئ_مخزن مستنية قاموس حالة ابتدائية", line)
        return {"__store": True, "__data": dict(initial),
                "__initial": dict(initial), "__listeners": {},
                "__next": 1}

    def get(a, line):
        _need(a, 2, 3, "قيمة_مخزن", line)
        store = as_store(a[0], "قيمة_مخزن", line)
        key = _text(a, 1, "قيمة_مخزن", line)
        return store["__data"].get(key, a[2] if len(a) > 2 else None)

    def set_value(a, line):
        _need(a, 3, 3, "عين_مخزن", line)
        store = as_store(a[0], "عين_مخزن", line)
        key = _text(a, 1, "عين_مخزن", line)
        old = store["__data"].get(key)
        if key in store["__data"] and _sahl_equal(old, a[2]):
            return a[2]
        store["__data"][key] = a[2]
        notify(store, key, a[2], line)
        return a[2]

    def update(a, line):
        _need(a, 2, 2, "حدث_مخزن", line)
        store = as_store(a[0], "حدث_مخزن", line)
        if not isinstance(a[1], dict):
            raise SahlError("حدث_مخزن مستنية قاموس تحديثات", line)
        for key, value in a[1].items():
            set_value([store, to_text(key), value], line)
        return dict(store["__data"])

    def subscribe(a, line):
        _need(a, 2, 2, "اشترك_مخزن", line)
        store = as_store(a[0], "اشترك_مخزن", line)
        if not _is_callable(a[1]):
            raise SahlError("اشترك_مخزن محتاجة دالة: اشترك_مخزن(مخزن، "
                            "دالة(مفتاح، قيمة، لقطة) { ... })", line)
        sub_id = store["__next"]
        store["__next"] += 1
        store["__listeners"][sub_id] = a[1]
        return sub_id

    def unsubscribe(a, line):
        _need(a, 2, 2, "الغ_اشتراك_مخزن", line)
        store = as_store(a[0], "الغ_اشتراك_مخزن", line)
        return store["__listeners"].pop(a[1], None) is not None

    def state(a, line):
        _need(a, 1, 1, "حالة_مخزن", line)
        return dict(as_store(a[0], "حالة_مخزن", line)["__data"])

    def reset(a, line):
        _need(a, 1, 1, "صفر_مخزن", line)
        store = as_store(a[0], "صفر_مخزن", line)
        store["__data"] = dict(store["__initial"])
        notify(store, "*", dict(store["__data"]), line)
        return dict(store["__data"])

    return {
        **_both(create, "انشئ_مخزن", "create_store"),
        **_both(get, "قيمة_مخزن", "store_get"),
        **_both(set_value, "عين_مخزن", "store_set"),
        **_both(update, "حدث_مخزن", "store_update"),
        **_both(subscribe, "اشترك_مخزن", "store_subscribe"),
        **_both(unsubscribe, "الغ_اشتراك_مخزن", "store_unsubscribe"),
        **_both(state, "حالة_مخزن", "store_state"),
        **_both(reset, "صفر_مخزن", "store_reset"),
    }


# ================= التجميع =================

WAVE7_MODULES = ("ملفات", "بيانات", "صور", "مستندات", "حقن", "مخزن")
WAVE7_ALIASES = {"files": "ملفات", "file": "ملفات",
                 "data": "بيانات", "csv": "بيانات", "xml": "بيانات",
                 "zip": "بيانات", "images": "صور", "image": "صور",
                 "pdf": "مستندات", "docs": "مستندات",
                 "documents": "مستندات", "di": "حقن",
                 "dependency": "حقن", "state": "مخزن", "store": "مخزن"}

WAVE7_MODULE_DOCS = {
    "ملفات": "ملفات خاصة بالتطبيق: اكتب_ملف، اقرا_ملف، قائمة_ملفات… "
             "(نسبية جوه مجلد التطبيق بس)",
    "بيانات": "CSV/XML/ZIP: حلل_csv، الى_csv، حلل_xml، الى_xml، "
              "اضغط_ملفات، فك_ضغط، بيانات_رسم",
    "صور": "معالجة صور: معلومات_صورة، غير_حجم_صورة، قص_صورة، "
           "صورة_مصغرة، دور_صورة (Bitmap في APK)",
    "مستندات": "PDF بسيط: انشئ_pdf(اسم، عنوان، سطور)",
    "حقن": "حقن تبعيات: سجل_خدمة، احصل_خدمة (مفرد افتراضياً، "
           "كشف اعتماد دائري)",
    "مخزن": "مخزن حالة: انشئ_مخزن، قيمة_مخزن، عين_مخزن، اشترك_مخزن",
}

WAVE7_FUNCTION_DOCS = {
    "اسم_الشهر": "اسم_الشهر(1..12) — اسم الشهر بالعربي",
    "يوم_الاسبوع_عربي": "يوم_الاسبوع_عربي(طابع?) — اسم اليوم بالعربي",
    "تاريخ_عربي": "تاريخ_عربي(طابع?) — «الأربعاء 23 ديسمبر 2026»",
    "وقت_عربي": "وقت_عربي(طابع?) — «03:04 مساءً»",
    "تقويم_شهر": "تقويم_شهر(سنة، شهر) — أسابيع الشهر (الاثنين أولاً، 0 فاضي)",
    "ايام_في_الشهر": "ايام_في_الشهر(سنة، شهر) — عدد أيام الشهر",
    "هل_سنة_كبيسة": "هل_سنة_كبيسة(سنة) — صح لو 29 فبراير موجود",
    "اضف_شهور": "اضف_شهور(طابع، عدد) — إضافة شهور تقويمية (تثبيت آخر الشهر)",
    "اضف_سنين": "اضف_سنين(طابع، عدد) — إضافة سنين تقويمية",
    "بداية_اليوم": "بداية_اليوم(طابع?) — طابع منتصف الليل",
    "فرق_ايام_بين": "فرق_ايام_بين(طابع1، طابع2) — فرق أيام تقويمية",
    "حساب_العمر": "حساب_العمر(طابع_ميلاد، طابع?) — قاموس سنين/شهور/ايام",
    "تنسيق_مدة": "تنسيق_مدة(ثواني) — «01:02:05»",
    "مدة_عربية": "مدة_عربية(ثواني) — «ساعة ودقيقتين»",
    "اكتب_ملف": "اكتب_ملف(اسم، نص) — كتابة في مجلد التطبيق الخاص",
    "write_file": "write_file(name, text) — app-private file write",
    "اقرا_ملف": "اقرا_ملف(اسم، افتراضي?) — قراءة نص من مجلد التطبيق",
    "read_file": "read_file(name, default?) — app-private file read",
    "ضيف_لملف": "ضيف_لملف(اسم، نص) — إضافة لآخر الملف",
    "هل_ملف_موجود": "هل_ملف_موجود(اسم) — صح لو موجود في مجلد التطبيق",
    "امسح_ملف": "امسح_ملف(اسم) — مسح ملف/مجلد، غلط لو مش موجود",
    "قائمة_ملفات": "قائمة_ملفات(مجلد?) — أسماء مرتبة في مجلد التطبيق",
    "بيانات_ملف": "بيانات_ملف(اسم) — قاموس اسم/مسار/حجم/مجلد/اخر_تعديل",
    "انشئ_مجلد": "انشئ_مجلد(اسم) — إنشاء مجلد في مجلد التطبيق",
    "انسخ_ملف": "انسخ_ملف(من، الى) — نسخ جوه مجلد التطبيق",
    "انقل_ملف": "انقل_ملف(من، الى) — نقل جوه مجلد التطبيق",
    "اقرا_ملف_ثنائي": "اقرا_ملف_ثنائي(اسم) — المحتوى كنص base64",
    "اكتب_ملف_ثنائي": "اكتب_ملف_ثنائي(اسم، base64) — كتابة ثنائية",
    "مجلد_الملفات": "مجلد_الملفات() — مسار مجلد التطبيق الخاص",
    "حلل_csv": "حلل_csv(نص، فاصل?) — قائمة قواميس من أول سطر عناوين",
    "parse_csv": "parse_csv(text, sep?) — list of dicts, header row first",
    "الى_csv": "الى_csv(صفوف، فاصل?) — نص CSV من قواميس/قوائم",
    "to_csv": "to_csv(rows, sep?) — CSV text from dicts/lists",
    "حلل_xml": "حلل_xml(نص) — قاموس وسم/نص/خصائص/ابناء (DOCTYPE مرفوض)",
    "parse_xml": "parse_xml(text) — tag/text/attrs/children dict",
    "الى_xml": "الى_xml(قاموس) — نص XML من قاموس حلل_xml أو {جذر: قيمة}",
    "اضغط_ملفات": "اضغط_ملفات(اسم.zip، [ملفات]) — حجم المضغوط بالبايت",
    "zip_files": "zip_files(name.zip, [files]) — zip size in bytes",
    "فك_ضغط": "فك_ضغط(اسم.zip، مجلد?) — قائمة الملفات المستخرجة",
    "قائمة_مضغوط": "قائمة_مضغوط(اسم.zip) — أسماء الملفات جوه المضغوط",
    "اقرا_من_مضغوط": "اقرا_من_مضغوط(اسم.zip، ملف) — نص (أو base64 لو ثنائي)",
    "بيانات_رسم": "بيانات_رسم(قيم، تسميات?) — صفوف تسمية/قيمة/نسبة",
    "معلومات_صورة": "معلومات_صورة(اسم) — قاموس عرض/طول/صيغة/حجم",
    "غير_حجم_صورة": "غير_حجم_صورة(من، الى، عرض، طول) — تغيير حجم (Bitmap)",
    "resize_image": "resize_image(src, dst, w, h) — resize via Bitmap",
    "قص_صورة": "قص_صورة(من، الى، س، ص، عرض، طول) — قص مستطيل",
    "crop_image": "crop_image(src, dst, x, y, w, h) — crop rectangle",
    "صورة_مصغرة": "صورة_مصغرة(من، الى، أقصى_بعد) — تصغير بنفس النسبة",
    "دور_صورة": "دور_صورة(من، الى، درجات) — تدوير بمضاعفات 90",
    "انشئ_pdf": "انشئ_pdf(اسم.pdf، عنوان، سطور) — حجم الملف بالبايت",
    "create_pdf": "create_pdf(name.pdf, title, lines) — PDF size in bytes",
    "سجل_خدمة": "سجل_خدمة(اسم، مصنع/قيمة، مفرد?) — تسجيل خدمة DI",
    "register_service": "register_service(name, factory/value, singleton?)",
    "احصل_خدمة": "احصل_خدمة(اسم) — الخدمة (المصنع بيتنفذ مرة للمفرد)",
    "get_service": "get_service(name) — resolve a DI service",
    "هل_خدمة": "هل_خدمة(اسم) — صح لو الخدمة مسجلة",
    "امسح_خدمة": "امسح_خدمة(اسم) — إلغاء تسجيل خدمة",
    "امسح_الخدمات": "امسح_الخدمات() — مسح كل الخدمات",
    "خدمات_مسجلة": "خدمات_مسجلة() — أسماء الخدمات مرتبة",
    "انشئ_مخزن": "انشئ_مخزن(حالة_ابتدائية?) — مخزن حالة باشتراكات",
    "create_store": "create_store(initial?) — state store with subscribers",
    "قيمة_مخزن": "قيمة_مخزن(مخزن، مفتاح، افتراضي?) — قيمة من المخزن",
    "عين_مخزن": "عين_مخزن(مخزن، مفتاح، قيمة) — تعيين + إشعار المشتركين",
    "حدث_مخزن": "حدث_مخزن(مخزن، قاموس) — تحديث مفاتيح كتير",
    "اشترك_مخزن": "اشترك_مخزن(مخزن، دالة(مفتاح، قيمة، لقطة)) — رقم اشتراك",
    "الغ_اشتراك_مخزن": "الغ_اشتراك_مخزن(مخزن، رقم) — إلغاء اشتراك",
    "حالة_مخزن": "حالة_مخزن(مخزن) — نسخة من الحالة الحالية",
    "صفر_مخزن": "صفر_مخزن(مخزن) — رجوع للحالة الابتدائية + إشعار",
}


def make_wave7_modules(call_value=None):
    """{اسم المكتبة: {اسم الدالة: callable}} — «وقت» امتداد تقويم."""
    return {
        "وقت": {
            **_both(_month_name, "اسم_الشهر", "month_name"),
            **_both(_weekday_name, "يوم_الاسبوع_عربي", "weekday_name"),
            **_both(_arabic_date, "تاريخ_عربي", "arabic_date"),
            **_both(_arabic_time, "وقت_عربي", "arabic_time"),
            **_both(_month_calendar, "تقويم_شهر", "month_calendar"),
            **_both(_days_in_month, "ايام_في_الشهر", "days_in_month"),
            **_both(_is_leap, "هل_سنة_كبيسة", "is_leap_year"),
            **_both(lambda a, line: _add_months(a, line, 1, "اضف_شهور"),
                    "اضف_شهور", "add_months"),
            **_both(lambda a, line: _add_months(a, line, 12, "اضف_سنين"),
                    "اضف_سنين", "add_years"),
            **_both(_start_of_day, "بداية_اليوم", "start_of_day"),
            **_both(_days_between, "فرق_ايام_بين", "days_between"),
            **_both(_age_from, "حساب_العمر", "age_from"),
            **_both(_format_duration, "تنسيق_مدة", "format_duration"),
            **_both(_arabic_duration, "مدة_عربية", "arabic_duration"),
        },
        "ملفات": {
            **_both(_write_file, "اكتب_ملف", "write_file"),
            **_both(_read_file, "اقرا_ملف", "read_file"),
            **_both(_append_file, "ضيف_لملف", "append_file"),
            **_both(_file_exists, "هل_ملف_موجود", "file_exists"),
            **_both(_delete_file, "امسح_ملف", "delete_file"),
            **_both(_list_files, "قائمة_ملفات", "list_files"),
            **_both(_file_info, "بيانات_ملف", "file_info"),
            **_both(_make_dir, "انشئ_مجلد", "make_dir"),
            **_both(lambda a, line: _copy_file(a, line),
                    "انسخ_ملف", "copy_file"),
            **_both(lambda a, line: _copy_file(a, line, move=True),
                    "انقل_ملف", "move_file"),
            **_both(_read_file_b64, "اقرا_ملف_ثنائي", "read_file_base64"),
            **_both(_write_file_b64, "اكتب_ملف_ثنائي", "write_file_base64"),
            **_both(_files_dir, "مجلد_الملفات", "files_dir"),
        },
        "بيانات": {
            **_both(_parse_csv, "حلل_csv", "parse_csv"),
            **_both(_to_csv, "الى_csv", "to_csv"),
            **_both(_parse_xml, "حلل_xml", "parse_xml"),
            **_both(_to_xml, "الى_xml", "to_xml"),
            **_both(_zip_files, "اضغط_ملفات", "zip_files"),
            **_both(_unzip_files, "فك_ضغط", "unzip_files"),
            **_both(_zip_list, "قائمة_مضغوط", "zip_list"),
            **_both(_zip_read, "اقرا_من_مضغوط", "zip_read"),
            **_both(_chart_data, "بيانات_رسم", "chart_data"),
        },
        "صور": {
            **_both(_image_info, "معلومات_صورة", "image_info"),
            **_both(_resize_image, "غير_حجم_صورة", "resize_image"),
            **_both(_crop_image, "قص_صورة", "crop_image"),
            **_both(_thumbnail_image, "صورة_مصغرة", "thumbnail_image"),
            **_both(_rotate_image, "دور_صورة", "rotate_image"),
        },
        "مستندات": {
            **_both(_create_pdf, "انشئ_pdf", "create_pdf"),
        },
        "حقن": _make_di(call_value),
        "مخزن": _make_store(call_value),
    }
