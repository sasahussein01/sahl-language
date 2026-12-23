"""موجة 1.1 — أندرويد متقدم (wave11): VPN حقيقي المكونات، عمل محفوظ
بعد موت العملية، فوترة Play بهوكات/كتالوج/حالة شراء، ونداء ثنائي
مكتوب النوع فوق HTTP بترميز protobuf-lite.

حدود صادقة من الأول (التفاصيل في docs/wave11-android.md):

- **VPN**: مكون ``VpnService`` حقيقي (prepare بموافقة النظام، خدمة
  في المانيفست، واجهة TUN، بدء/إيقاف/حالة). مفيش خادم VPN ولا نفق
  لإنترنت: الوضع الافتراضي «حلقة محلية» (local loopback sinkhole) —
  مسار واحد لعنوان وهمي داخل النفق، الحزم بتتعد وتتسقط. توجيه كل
  الحركة (0.0.0.0/0) من غير خادم بيحجب الإنترنت، فمرفوض إلا
  بإقرار صريح ``سماح_حجب_كامل``. بناء نفق حقيقي (WireGuard/OpenVPN)
  محتاج خادم وبروتوكول تشفير بره نطاق الموجة دي.
- **عمل محفوظ**: طابور إجراءات معلنة (إشعار/طلب ويب/حفظ/نداء ثنائي)
  محفوظ على القرص وبيتنفذ بـJobScheduler المثبت بعد موت العملية
  وإعادة التشغيل، على قد ما أندرويد يسمح (قيود البطارية/الاستعداد
  ممكن تأخره). كود سهل نفسه (دوال رد) مش بيشتغل بعد موت العملية —
  الإجراءات بيانات معلنة بس، لأن الدوال مش قابلة للتسلسل.
- **فوترة Play**: كتالوج منتجات وحالة شراء وآلة حالات حقيقية، وجسر
  انعكاسي لمكتبة Play Billing لو اتضافت كتبعية Maven. الشراء
  الحقيقي محتاج Play Console ومنتجات معرفة وتطبيق موقع منشور
  (ولو على مسار اختبار) — من غيرهم النداء بيرجع حالة صريحة،
  ومفيش نجاح شراء متفبرك أبداً.
- **نداء ثنائي (SBRPC)**: ده **مش gRPC** — مفيش HTTP/2 ولا
  .proto ولا توليد stubs. هو RPC مكتوب النوع فوق HTTP/1.1 بجسم
  ثنائي بترميز protobuf-lite (نفس صيغة الأسلاك بتاعة Protocol
  Buffers: varint/zigzag/fixed/length-delimited، متوافق سلكياً مع
  رسائل protobuf بسيطة) ومخطط معلن في كود سهل نفسه.
"""
import base64
import binascii
import hashlib
import ipaddress
import json
import os
import re
import struct
import threading
import time
import urllib.error
import urllib.request
from xml.sax.saxutils import escape as _xml_escape

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

# =====================================================================
# ترميز protobuf-lite (صيغة أسلاك Protocol Buffers، من غير .proto)
# =====================================================================
# المخطط قاموس: {"الاسم": [1, "نص"], "العمر": [2, "متعرج"],
#                "وسوم": [3, "نص", "مكرر"]}
# الأنواع: عدد/varint (uint64)، رقم_صحيح/int64، متعرج/sint64 (zigzag)،
# منطقي/bool، نص/string، بايتات/bytes (base64 في سهل)، عشري32/float،
# عشري64/double، ثابت32/fixed32، ثابت64/fixed64. المكرر الرقمي
# بيترمز packed زي proto3، والفك بيقبل packed وغير packed.

_TYPE_ALIASES = {
    "عدد": "varint", "varint": "varint", "uint32": "varint",
    "uint64": "varint",
    "رقم_صحيح": "int64", "int32": "int64", "int64": "int64",
    "متعرج": "sint64", "sint32": "sint64", "sint64": "sint64",
    "zigzag": "sint64",
    "منطقي": "bool", "bool": "bool",
    "نص": "string", "string": "string",
    "بايتات": "bytes", "bytes": "bytes",
    "عشري32": "float", "float": "float",
    "عشري64": "double", "double": "double",
    "ثابت32": "fixed32", "fixed32": "fixed32",
    "ثابت64": "fixed64", "fixed64": "fixed64",
}
_WIRE_TYPE = {"varint": 0, "int64": 0, "sint64": 0, "bool": 0,
              "fixed64": 1, "double": 1,
              "string": 2, "bytes": 2,
              "fixed32": 5, "float": 5}
_PACKABLE = {"varint", "int64", "sint64", "bool", "float", "double",
             "fixed32", "fixed64"}
_DEFAULTS = {"varint": 0, "int64": 0, "sint64": 0, "bool": False,
             "string": "", "bytes": "", "float": 0, "double": 0,
             "fixed32": 0, "fixed64": 0}
_MAX_FIELD_NO = 536870911  # 2^29 - 1 (حد protobuf)
_MAX_MESSAGE_BYTES = 4 * 1024 * 1024


def normalize_schema(schema, line=None):
    """مخطط سهل -> [(name, field_no, type, repeated)] مرتب برقم الحقل."""
    if not isinstance(schema, dict) or not schema:
        raise SahlError(
            "مخطط الرسالة الثنائية لازم قاموس مش فاضي: "
            "{\"الاسم\": [1, \"نص\"], \"العمر\": [2, \"متعرج\"]}", line)
    fields, seen_no = [], {}
    for name, spec in schema.items():
        if not isinstance(spec, (list, tuple)) or not 2 <= len(spec) <= 3:
            raise SahlError(
                f"حقل «{name}» في المخطط لازم [رقم_حقل، نوع] أو "
                "[رقم_حقل، نوع، \"مكرر\"]", line)
        number, raw_type = spec[0], str(spec[1])
        repeated = len(spec) > 2 and str(spec[2]) in (
            "مكرر", "repeated", "قائمة", "list")
        if len(spec) > 2 and not repeated:
            raise SahlError(
                f"حقل «{name}»: العنصر التالت يا \"مكرر\" يا مفيش، "
                f"جاله {spec[2]!r}", line)
        if raw_type.endswith("[]"):
            repeated, raw_type = True, raw_type[:-2]
        if isinstance(number, bool) or not isinstance(number, (int, float)) \
                or int(number) != number:
            raise SahlError(
                f"حقل «{name}»: رقم الحقل لازم رقم صحيح، جاله {number!r}",
                line)
        number = int(number)
        if not 1 <= number <= _MAX_FIELD_NO:
            raise SahlError(
                f"حقل «{name}»: رقم الحقل من 1 لـ {_MAX_FIELD_NO}، "
                f"جاله {number}", line)
        if 19000 <= number <= 19999:
            raise SahlError(
                f"حقل «{name}»: أرقام 19000..19999 محجوزة في protobuf "
                "نفسه وممنوعة", line)
        if number in seen_no:
            raise SahlError(
                f"رقم الحقل {number} مستخدم مرتين: «{seen_no[number]}» "
                f"و«{name}»", line)
        seen_no[number] = name
        ftype = _TYPE_ALIASES.get(raw_type)
        if ftype is None:
            raise SahlError(
                f"حقل «{name}»: نوع مش معروف «{raw_type}» — المتاح: "
                "عدد، رقم_صحيح، متعرج، منطقي، نص، بايتات، عشري32، "
                "عشري64، ثابت32، ثابت64", line)
        fields.append((str(name), number, ftype, repeated))
    return sorted(fields, key=lambda f: f[1])


def encode_varint(value):
    value &= (1 << 64) - 1
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _decode_varint(data, pos, line=None):
    result, shift = 0, 0
    while True:
        if pos >= len(data):
            raise SahlError("رسالة ثنائية مقطوعة: varint مش كامل", line)
        byte = data[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result & ((1 << 64) - 1), pos
        shift += 7
        if shift >= 70:
            raise SahlError("رسالة ثنائية فاسدة: varint أطول من 64 بت",
                            line)


def _zigzag_encode(value):
    return (value << 1) ^ (value >> 63)


def _zigzag_decode(value):
    return (value >> 1) ^ -(value & 1)


def _to_signed64(value):
    return value - (1 << 64) if value >= (1 << 63) else value


def _check_int(name, value, line):
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or (isinstance(value, float) and not value.is_integer()):
        raise SahlError(
            f"حقل «{name}» مستني رقم صحيح، جاله {value!r}", line)
    return int(value)


def _encode_scalar(name, ftype, value, line):
    """قيمة واحدة -> بايتات الحمولة (من غير وسم الحقل)."""
    if ftype in ("varint", "int64"):
        v = _check_int(name, value, line)
        if ftype == "varint" and not 0 <= v < (1 << 64):
            raise SahlError(
                f"حقل «{name}» (عدد) من 0 لـ 2^64-1، جاله {v}", line)
        if ftype == "int64" and not -(1 << 63) <= v < (1 << 63):
            raise SahlError(
                f"حقل «{name}» (رقم_صحيح) بره مدى 64 بت: {v}", line)
        return encode_varint(v)
    if ftype == "sint64":
        v = _check_int(name, value, line)
        if not -(1 << 63) <= v < (1 << 63):
            raise SahlError(
                f"حقل «{name}» (متعرج) بره مدى 64 بت: {v}", line)
        return encode_varint(_zigzag_encode(v))
    if ftype == "bool":
        return encode_varint(1 if value else 0)
    if ftype == "string":
        return str(value).encode("utf-8")
    if ftype == "bytes":
        if isinstance(value, (bytes, bytearray)):
            return bytes(value)
        try:
            return base64.b64decode(str(value), validate=True)
        except (binascii.Error, ValueError):
            raise SahlError(
                f"حقل «{name}» (بايتات) لازم نص base64 سليم", line)
    if ftype == "float":
        return struct.pack("<f", float(value))
    if ftype == "double":
        return struct.pack("<d", float(value))
    if ftype == "fixed32":
        v = _check_int(name, value, line)
        if not 0 <= v < (1 << 32):
            raise SahlError(f"حقل «{name}» (ثابت32) بره مداه: {v}", line)
        return struct.pack("<I", v)
    if ftype == "fixed64":
        v = _check_int(name, value, line)
        if not 0 <= v < (1 << 64):
            raise SahlError(f"حقل «{name}» (ثابت64) بره مداه: {v}", line)
        return struct.pack("<Q", v)
    raise AssertionError(ftype)


def _is_default(ftype, value):
    if value is None:
        return True
    if ftype == "bool":
        return not value
    if ftype in ("string", "bytes"):
        return value == "" or value == b""
    return value == 0


def proto_encode(schema, values, line=None):
    """قاموس قيم + مخطط -> بايتات protobuf-lite (قيم افتراضية بتتحذف
    زي proto3). مفاتيح مش في المخطط خطأ صريح مش تجاهل صامت."""
    fields = normalize_schema(schema, line)
    if not isinstance(values, dict):
        raise SahlError("ترميز رسالة ثنائية مستني قاموس قيم", line)
    known = {name for name, _n, _t, _r in fields}
    extra = [k for k in values if str(k) not in known]
    if extra:
        raise SahlError(
            f"قيم مش في مخطط الرسالة: {extra} — المخطط فيه "
            f"{sorted(known)}", line)
    out = bytearray()
    for name, number, ftype, repeated in fields:
        if name not in values or values[name] is None:
            continue
        value = values[name]
        if repeated:
            if not isinstance(value, list):
                raise SahlError(
                    f"حقل «{name}» مكرر فمستني قائمة، جاله "
                    f"{type(value).__name__}", line)
            if not value:
                continue
            if ftype in _PACKABLE:
                payload = b"".join(
                    _encode_scalar(name, ftype, item, line)
                    for item in value)
                out += encode_varint((number << 3) | 2)
                out += encode_varint(len(payload)) + payload
            else:
                for item in value:
                    payload = _encode_scalar(name, ftype, item, line)
                    out += encode_varint((number << 3) | 2)
                    out += encode_varint(len(payload)) + payload
            continue
        if _is_default(ftype, value):
            continue
        payload = _encode_scalar(name, ftype, value, line)
        wire = _WIRE_TYPE[ftype]
        out += encode_varint((number << 3) | wire)
        if wire == 2:
            out += encode_varint(len(payload))
        out += payload
    if len(out) > _MAX_MESSAGE_BYTES:
        raise SahlError(
            f"الرسالة الثنائية أكبر من {_MAX_MESSAGE_BYTES} بايت", line)
    return bytes(out)


def _decode_scalar(ftype, data, pos, wire, line):
    """يفك قيمة واحدة من pos؛ يرجع (قيمة، pos جديد)."""
    if wire == 0:
        raw, pos = _decode_varint(data, pos, line)
        if ftype == "varint":
            return raw, pos
        if ftype == "int64":
            return _to_signed64(raw), pos
        if ftype == "sint64":
            return _zigzag_decode(raw), pos
        if ftype == "bool":
            return raw != 0, pos
    elif wire == 1 and pos + 8 <= len(data):
        chunk = data[pos:pos + 8]
        if ftype == "double":
            return struct.unpack("<d", chunk)[0], pos + 8
        if ftype == "fixed64":
            return struct.unpack("<Q", chunk)[0], pos + 8
    elif wire == 5 and pos + 4 <= len(data):
        chunk = data[pos:pos + 4]
        if ftype == "float":
            return struct.unpack("<f", chunk)[0], pos + 4
        if ftype == "fixed32":
            return struct.unpack("<I", chunk)[0], pos + 4
    raise SahlError(
        f"رسالة ثنائية مقطوعة أو نوع سلك غلط ({wire}) لحقل {ftype}", line)


def _skip_field(data, pos, wire, line):
    if wire == 0:
        _v, pos = _decode_varint(data, pos, line)
        return pos
    if wire == 1:
        if pos + 8 > len(data):
            raise SahlError("رسالة ثنائية مقطوعة (64 بت)", line)
        return pos + 8
    if wire == 5:
        if pos + 4 > len(data):
            raise SahlError("رسالة ثنائية مقطوعة (32 بت)", line)
        return pos + 4
    if wire == 2:
        length, pos = _decode_varint(data, pos, line)
        if pos + length > len(data):
            raise SahlError("رسالة ثنائية مقطوعة (طول معلن أكبر من "
                            "البيانات)", line)
        return pos + length
    raise SahlError(
        f"نوع سلك مش مدعوم في protobuf-lite: {wire} "
        "(المجموعات القديمة 3/4 مش مدعومة)", line)


def proto_decode(schema, data, line=None):
    """بايتات + مخطط -> قاموس كامل (الافتراضيات مملية). حقول مجهولة
    بتتجمع في «_مجهول» بدل ما تضيع بصمت."""
    fields = normalize_schema(schema, line)
    if isinstance(data, str):
        try:
            data = base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError):
            raise SahlError("فك رسالة ثنائية: النص لازم base64 سليم", line)
    if not isinstance(data, (bytes, bytearray)):
        raise SahlError("فك رسالة ثنائية مستني بايتات أو نص base64", line)
    data = bytes(data)
    if len(data) > _MAX_MESSAGE_BYTES:
        raise SahlError(
            f"الرسالة الثنائية أكبر من {_MAX_MESSAGE_BYTES} بايت", line)
    by_number = {number: (name, ftype, repeated)
                 for name, number, ftype, repeated in fields}
    result = {}
    for name, _n, ftype, repeated in fields:
        result[name] = [] if repeated else _DEFAULTS[ftype]
    unknown = []
    pos = 0
    while pos < len(data):
        tag, pos = _decode_varint(data, pos, line)
        number, wire = tag >> 3, tag & 7
        if number == 0:
            raise SahlError("رسالة ثنائية فاسدة: رقم حقل صفر", line)
        if number not in by_number:
            start = pos
            pos = _skip_field(data, pos, wire, line)
            unknown.append({
                "حقل": number, "سلك": wire, "field": number, "wire": wire,
                "بيانات": base64.b64encode(data[start:pos]).decode()})
            continue
        name, ftype, repeated = by_number[number]
        expected = _WIRE_TYPE[ftype]
        if repeated and ftype in _PACKABLE and wire == 2:
            length, pos = _decode_varint(data, pos, line)
            end = pos + length
            if end > len(data):
                raise SahlError("رسالة ثنائية مقطوعة (packed)", line)
            while pos < end:
                value, pos = _decode_scalar(ftype, data, pos, expected,
                                            line)
                result[name].append(value)
            if pos != end:
                raise SahlError("رسالة ثنائية فاسدة: packed مش مظبوط",
                                line)
            continue
        if wire != expected:
            raise SahlError(
                f"حقل «{name}» نوع سلكه {wire} والمخطط مستني "
                f"{expected} ({ftype}) — المخطط والمرسل مش متفقين", line)
        if wire == 2:
            length, pos = _decode_varint(data, pos, line)
            if pos + length > len(data):
                raise SahlError(
                    f"حقل «{name}» مقطوع: الطول المعلن أكبر من البيانات",
                    line)
            chunk = data[pos:pos + length]
            pos += length
            if ftype == "string":
                try:
                    value = chunk.decode("utf-8")
                except UnicodeDecodeError:
                    raise SahlError(
                        f"حقل «{name}» نص مش UTF-8 سليم", line)
            else:
                value = base64.b64encode(chunk).decode()
        else:
            value, pos = _decode_scalar(ftype, data, pos, wire, line)
        if repeated:
            result[name].append(value)
        else:
            result[name] = value  # آخر قيمة تكسب، زي protobuf
    if unknown:
        result["_مجهول"] = unknown
        result["_unknown"] = unknown
    return result


def proto_encode_b64(schema, values, line=None):
    return base64.b64encode(proto_encode(schema, values, line)).decode()


# =====================================================================
# نداء ثنائي SBRPC — RPC مكتوب النوع فوق HTTP (مش gRPC)
# =====================================================================
# ظرف الطلب (protobuf-lite): 1 طريقة نص، 2 معرف عدد، 3 حمولة بايتات،
# 4 بيانات وصفية نص مكرر "مفتاح=قيمة". ظرف الرد: 1 حالة عدد
# (0 ناجح)، 2 حمولة بايتات، 3 خطأ نص، 4 معرف عدد.
# نوع المحتوى: application/x-sahl-binary-rpc

RPC_CONTENT_TYPE = "application/x-sahl-binary-rpc"
_REQUEST_SCHEMA = {"طريقة": [1, "نص"], "معرف": [2, "عدد"],
                   "حمولة": [3, "بايتات"],
                   "وصفي": [4, "نص", "مكرر"]}
_RESPONSE_SCHEMA = {"حالة": [1, "عدد"], "حمولة": [2, "بايتات"],
                    "خطأ": [3, "نص"], "معرف": [4, "عدد"]}
_METHOD_RE = re.compile(r"^[^\W\d_][\w]*(/[^\W\d_][\w]*)*$")
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "10.0.2.2"}
_rpc_counter = [0]
_rpc_lock = threading.Lock()


def _next_rpc_id():
    with _rpc_lock:
        _rpc_counter[0] = (_rpc_counter[0] + 1) & 0x7FFFFFFF
        return _rpc_counter[0] or 1


def check_rpc_url(url, line=None):
    """https إجباري، وhttp للحلقة المحلية بس (نفس تحصين سهل)."""
    if not isinstance(url, str) or not url:
        raise SahlError("رابط النداء الثنائي لازم نص", line)
    m = re.match(r"^(https?)://([^/:?#]+)(?::(\d+))?(/[^?#]*)?$", url)
    if not m:
        raise SahlError(
            f"رابط نداء ثنائي مش سليم: {url!r} — مثال "
            "https://api.example.com/rpc", line)
    scheme, host = m.group(1), m.group(2).lower()
    if scheme == "http" and host not in _LOCAL_HOSTS:
        raise SahlError(
            "النداء الثنائي بـhttp المكشوف مرفوض — https، أو http "
            "للحلقة المحلية بس (localhost/127.0.0.1)", line)
    return url


def check_rpc_method(method, line=None):
    if not isinstance(method, str) or not _METHOD_RE.match(method):
        raise SahlError(
            f"اسم طريقة النداء الثنائي لازم زي «حاسبة/اجمع» "
            f"(حروف عربية أو إنجليزية وشرطة مائلة)، جاله "
            f"{method!r}", line)
    return method


def rpc_encode_request(method, payload, metadata=None, request_id=None,
                       line=None):
    check_rpc_method(method, line)
    meta = []
    for key, value in (metadata or {}).items():
        if "=" in str(key) or "\n" in str(key) or "\n" in str(value):
            raise SahlError(
                f"بيانات وصفية للنداء الثنائي فيها حرف ممنوع: {key!r}",
                line)
        meta.append(f"{key}={value}")
    return proto_encode(_REQUEST_SCHEMA, {
        "طريقة": method,
        "معرف": request_id if request_id is not None else _next_rpc_id(),
        "حمولة": base64.b64encode(payload).decode(),
        "وصفي": meta}, line)


def rpc_decode_request(body, line=None):
    env = proto_decode(_REQUEST_SCHEMA, body, line)
    check_rpc_method(env["طريقة"], line)
    metadata = {}
    for item in env["وصفي"]:
        if "=" in item:
            key, value = item.split("=", 1)
            metadata[key] = value
    return {"method": env["طريقة"], "id": env["معرف"],
            "payload": base64.b64decode(env["حمولة"] or ""),
            "metadata": metadata}


def rpc_encode_response(payload=b"", error="", request_id=0, status=None,
                        line=None):
    if status is None:
        status = 1 if error else 0
    return proto_encode(_RESPONSE_SCHEMA, {
        "حالة": status,
        "حمولة": base64.b64encode(payload).decode(),
        "خطأ": error, "معرف": request_id}, line)


def rpc_decode_response(body, line=None):
    env = proto_decode(_RESPONSE_SCHEMA, body, line)
    return {"status": env["حالة"],
            "payload": base64.b64decode(env["حمولة"] or ""),
            "error": env["خطأ"], "id": env["معرف"]}


def handle_binary_rpc(body, handlers, line=None):
    """جانب الخادم (بايثون): handlers قاموس طريقة ->
    (مخطط_طلب، مخطط_رد، دالة(قاموس_طلب، وصفي) -> قاموس_رد).
    يرجع (كود_http، بايتات_الرد). بيستخدم في الاختبارات وأي خادم
    HTTP بسيط — ده مش خادم gRPC."""
    try:
        request = rpc_decode_request(body, line)
    except SahlError as exc:
        return 400, rpc_encode_response(error=str(exc), status=2)
    entry = (handlers or {}).get(request["method"])
    if entry is None:
        return 404, rpc_encode_response(
            error=f"طريقة مش معروفة: {request['method']}",
            request_id=request["id"], status=3)
    req_schema, resp_schema, fn = entry
    try:
        values = proto_decode(req_schema, request["payload"], line)
        result = fn(values, request["metadata"])
        payload = proto_encode(resp_schema, result or {}, line)
    except SahlError as exc:
        return 200, rpc_encode_response(
            error=str(exc), request_id=request["id"], status=1)
    except Exception as exc:  # خطأ المعالج نفسه يرجع حالة مش انهيار
        return 200, rpc_encode_response(
            error=f"{type(exc).__name__}: {exc}",
            request_id=request["id"], status=1)
    return 200, rpc_encode_response(payload=payload,
                                    request_id=request["id"])


def binary_rpc_call(url, method, request_schema, request_values,
                    response_schema, timeout=15, metadata=None,
                    headers=None, line=None):
    """عميل SBRPC: POST ثنائي ورد مكتوب النوع. أخطاء النقل/الخادم
    بترفع SahlError عربي — مفيش نتيجة متفبركة."""
    check_rpc_url(url, line)
    payload = proto_encode(request_schema, request_values or {}, line)
    request_id = _next_rpc_id()
    body = rpc_encode_request(method, payload, metadata, request_id, line)
    http_headers = {"Content-Type": RPC_CONTENT_TYPE,
                    "Accept": RPC_CONTENT_TYPE}
    for key, value in (headers or {}).items():
        http_headers[str(key)] = str(value)
    req = urllib.request.Request(url, data=body, headers=http_headers,
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(_MAX_MESSAGE_BYTES + 1)
            ctype = resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        raw = exc.read(_MAX_MESSAGE_BYTES + 1)
        try:
            decoded = rpc_decode_response(raw, line)
            detail = decoded["error"] or f"HTTP {exc.code}"
        except SahlError:
            detail = f"HTTP {exc.code}"
        raise SahlError(
            f"النداء الثنائي «{method}» فشل من الخادم: {detail}", line)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SahlError(
            f"النداء الثنائي «{method}» ماوصلش للخادم: {exc}", line)
    if len(raw) > _MAX_MESSAGE_BYTES:
        raise SahlError("رد النداء الثنائي أكبر من الحد المسموح", line)
    if ctype and RPC_CONTENT_TYPE not in ctype \
            and "octet-stream" not in ctype:
        raise SahlError(
            f"رد الخادم مش نداء ثنائي (Content-Type: {ctype}) — "
            "الخادم لازم يرد بـ" + RPC_CONTENT_TYPE, line)
    decoded = rpc_decode_response(raw, line)
    if decoded["id"] not in (0, request_id):
        raise SahlError(
            "رد النداء الثنائي معرفه مش مطابق للطلب — رد قديم أو "
            "خادم مش ملتزم بالظرف", line)
    if decoded["status"] != 0:
        raise SahlError(
            f"النداء الثنائي «{method}» رجع خطأ من الخادم: "
            f"{decoded['error'] or decoded['status']}", line)
    return proto_decode(response_schema, decoded["payload"], line)


# =====================================================================
# عمل محفوظ: طابور إجراءات معلنة على القرص (بعد موت العملية)
# =====================================================================
# الإجراءات بيانات بس (مش دوال): اشعار / طلب_ويب / حفظ / نداء_ثنائي.
# على أندرويد نفس الطابور في SharedPreferences وبيتنفذ من JobService
# مثبت (persisted) + مستقبل إقلاع؛ هنا مرجع بايثون بنفس الدلالات
# وبيتختبر بإعادة إنشاء الكائن (= موت عملية محاكى) وملف حقيقي.

WORK_ACTIONS = {
    "اشعار": "notify", "إشعار": "notify", "notify": "notify",
    "طلب_ويب": "http_post", "http_post": "http_post",
    "http": "http_post",
    "حفظ": "save", "save": "save",
    "نداء_ثنائي": "binary_rpc", "binary_rpc": "binary_rpc",
}
_MAX_WORK_PAYLOAD = 64 * 1024
_MAX_WORK_DELAY = 30 * 24 * 3600
_WORK_STATES = ("pending", "running", "done", "dead", "canceled")


def _jsonable(value, line=None, what="بيانات العمل المحفوظ"):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        return [_jsonable(v, line, what) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v, line, what) for k, v in value.items()}
    raise SahlError(
        f"{what} لازم تكون بيانات قابلة للحفظ (نص/رقم/منطقي/قائمة/"
        "قاموس) — الدوال مش بتتحفظ ولا بتشتغل بعد موت العملية", line)


def normalize_work_spec(name, action, payload=None, options=None,
                        line=None):
    """تطبيع + تحقق كامل لعمل محفوظ قبل ما يدخل الطابور."""
    if not isinstance(name, str) or not name.strip() or len(name) > 80:
        raise SahlError(
            "اسم العمل المحفوظ لازم نص مش فاضي لحد 80 حرف", line)
    canonical = WORK_ACTIONS.get(str(action))
    if canonical is None:
        raise SahlError(
            f"فعل عمل محفوظ مش معروف «{action}» — المتاح: اشعار، "
            "طلب_ويب، حفظ، نداء_ثنائي (إجراءات معلنة بس، كود سهل "
            "مش بيشتغل بعد موت العملية)", line)
    payload = _jsonable(payload or {}, line)
    if not isinstance(payload, dict):
        raise SahlError("بيانات العمل المحفوظ لازم قاموس", line)
    options = options or {}
    if not isinstance(options, dict):
        raise SahlError("خيارات العمل المحفوظ لازم قاموس", line)

    def opt(*keys, default=None):
        for key in keys:
            if key in options and options[key] is not None:
                return options[key]
        return default

    delay = opt("تأخير_ثواني", "تأخير", "delay_seconds", "delay",
                default=0)
    if isinstance(delay, bool) or not isinstance(delay, (int, float)) \
            or not 0 <= delay <= _MAX_WORK_DELAY:
        raise SahlError(
            f"تأخير العمل المحفوظ من 0 لـ {_MAX_WORK_DELAY} ثانية "
            f"(30 يوم)، جاله {delay!r}", line)
    attempts = opt("محاولات", "max_attempts", "attempts", default=3)
    if isinstance(attempts, bool) \
            or not isinstance(attempts, (int, float)) \
            or int(attempts) != attempts or not 1 <= attempts <= 10:
        raise SahlError(
            f"محاولات العمل المحفوظ رقم صحيح من 1 لـ 10، جاله "
            f"{attempts!r}", line)
    backoff = opt("انتظار_إعادة", "backoff_seconds", "backoff",
                  default=60)
    if isinstance(backoff, bool) \
            or not isinstance(backoff, (int, float)) \
            or not 1 <= backoff <= 86400:
        raise SahlError(
            f"انتظار إعادة العمل المحفوظ من ثانية ليوم، جاله "
            f"{backoff!r}", line)
    unique = opt("فريد", "unique", default=True)
    # تحقق خاص بكل فعل — بدري، قبل الحفظ، مش وقت التنفيذ بعد أيام
    if canonical == "notify":
        title = payload.get("عنوان", payload.get("title"))
        if not title:
            raise SahlError(
                "عمل محفوظ «اشعار» محتاج {عنوان، نص}", line)
    elif canonical == "http_post":
        url = payload.get("رابط", payload.get("url"))
        check_rpc_url(url, line)  # نفس قاعدة https/حلقة محلية
    elif canonical == "save":
        if not payload.get("مفتاح", payload.get("key")):
            raise SahlError(
                "عمل محفوظ «حفظ» محتاج {مفتاح، قيمة}", line)
    elif canonical == "binary_rpc":
        check_rpc_url(payload.get("رابط", payload.get("url")), line)
        check_rpc_method(payload.get("طريقة", payload.get("method")),
                         line)
        for key in ("مخطط_طلب", "request_schema", "مخطط_رد",
                    "response_schema"):
            if key in payload:
                normalize_schema(payload[key], line)
        if not any(k in payload for k in ("مخطط_طلب", "request_schema")) \
                or not any(k in payload
                           for k in ("مخطط_رد", "response_schema")):
            raise SahlError(
                "عمل محفوظ «نداء_ثنائي» محتاج مخطط_طلب ومخطط_رد "
                "وطلب ورابط وطريقة", line)
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(encoded) > _MAX_WORK_PAYLOAD:
        raise SahlError(
            f"بيانات العمل المحفوظ أكبر من {_MAX_WORK_PAYLOAD} بايت "
            "(حد التخزين والجدولة) — ابعت مرجع مش البيانات كلها", line)
    return {"name": name.strip(), "action": canonical, "payload": payload,
            "delay_seconds": float(delay), "max_attempts": int(attempts),
            "backoff_seconds": float(backoff), "unique": bool(unique)}


class PersistedWorkQueue:
    """طابور على ملف JSON بكتابة ذرية (tmp + fsync + replace).

    إعادة إنشاء الكائن على نفس الملف = عملية جديدة بعد موت القديمة:
    الأعمال المنتظرة بتفضل، والشغالة اللي عدى عليها وقت الإيجار
    (lease) بتتسترد للتنفيذ تاني — على الأقل مرة واحدة (at-least-once)،
    مش مرة واحدة بالضبط، وده حد أي جدولة بعد موت عملية.
    """

    def __init__(self, path, lease_seconds=600):
        self.path = str(path)
        self.lease_seconds = lease_seconds
        self._lock = threading.RLock()
        self.quarantined = None
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)

    # -- تخزين --
    def _load(self):
        if not os.path.exists(self.path):
            return {"version": 1, "jobs": [], "kv": {}}
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict) \
                    or not isinstance(data.get("jobs"), list):
                raise ValueError("شكل الطابور مش سليم")
            data.setdefault("kv", {})
            return data
        except (ValueError, OSError):
            # ملف فاسد مايوقعش التطبيق: يتعزل ويبدأ طابور جديد،
            # والحدث بيتسجل بدل ما يضيع بصمت
            stamp = int(time.time())
            self.quarantined = f"{self.path}.corrupt-{stamp}"
            try:
                os.replace(self.path, self.quarantined)
            except OSError:
                self.quarantined = None
            return {"version": 1, "jobs": [], "kv": {},
                    "quarantined": self.quarantined}

    def _save(self, data):
        # تاريخ منتهي محدود: آخر 50 منجز/ميت/ملغي بس
        finished = [j for j in data["jobs"]
                    if j["state"] in ("done", "dead", "canceled")]
        if len(finished) > 50:
            drop = {id(j) for j in finished[:-50]}
            data["jobs"] = [j for j in data["jobs"] if id(j) not in drop]
        tmp = f"{self.path}.tmp-{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)

    def _mutate(self, fn):
        with self._lock:
            data = self._load()
            result = fn(data)
            self._save(data)
            return result

    # -- واجهة --
    def enqueue(self, name, action, payload=None, options=None,
                now=None, line=None):
        spec = normalize_work_spec(name, action, payload, options, line)
        now = time.time() if now is None else now

        def add(data):
            if spec["unique"]:
                data["jobs"] = [
                    j for j in data["jobs"]
                    if not (j["name"] == spec["name"]
                            and j["state"] in ("pending", "running"))]
            job = dict(spec)
            job.update({
                "id": hashlib.sha256(
                    f"{spec['name']}|{now}|{len(data['jobs'])}"
                    .encode()).hexdigest()[:16],
                "state": "pending", "attempts": 0,
                "created_at": now,
                "run_at": now + spec["delay_seconds"],
                "last_error": "", "result": None})
            data["jobs"].append(job)
            return dict(job)
        return self._mutate(add)

    def list_jobs(self, state=None):
        with self._lock:
            jobs = self._load()["jobs"]
        return [dict(j) for j in jobs
                if state is None or j["state"] == state]

    def get(self, name):
        for job in reversed(self.list_jobs()):
            if job["name"] == name:
                return job
        return None

    def cancel(self, name):
        def do(data):
            hit = False
            for job in data["jobs"]:
                if job["name"] == name and job["state"] == "pending":
                    job["state"] = "canceled"
                    hit = True
            return hit
        return self._mutate(do)

    def due(self, now=None):
        now = time.time() if now is None else now
        return [j for j in self.list_jobs()
                if (j["state"] == "pending" and j["run_at"] <= now)
                or (j["state"] == "running"
                    and j.get("claimed_at", 0) + self.lease_seconds
                    <= now)]

    def next_run_at(self, now=None):
        pending = [j["run_at"] for j in self.list_jobs("pending")]
        return min(pending) if pending else None

    def execute_due(self, handlers=None, now=None):
        """ينفذ المستحق بمعالجات معلنة؛ يرجع قائمة نتائج.

        المعالج الافتراضي: اشعار بيتسجل في النتيجة، حفظ بيكتب في
        kv الطابور، طلب_ويب/نداء_ثنائي شبكة حقيقية. handlers يقدر
        يستبدل أي فعل (للاختبار أو التخصيص) بدالة(job) -> نتيجة.
        """
        now = time.time() if now is None else now
        handlers = handlers or {}
        results = []
        for snapshot in self.due(now):
            job_id = snapshot["id"]

            def claim(data, job_id=job_id):
                for job in data["jobs"]:
                    if job["id"] == job_id and job["state"] in (
                            "pending", "running"):
                        job["state"] = "running"
                        job["claimed_at"] = now
                        return dict(job)
                return None
            job = self._mutate(claim)
            if job is None:
                continue
            try:
                handler = handlers.get(job["action"]) or \
                    self._default_handler
                result = handler(job)
            except Exception as exc:
                def fail(data, job_id=job_id, exc=exc):
                    for item in data["jobs"]:
                        if item["id"] != job_id:
                            continue
                        item["attempts"] += 1
                        item["last_error"] = f"{type(exc).__name__}: {exc}"
                        if item["attempts"] >= item["max_attempts"]:
                            item["state"] = "dead"
                        else:
                            item["state"] = "pending"
                            wait = min(
                                item["backoff_seconds"]
                                * (2 ** (item["attempts"] - 1)),
                                6 * 3600)
                            item["run_at"] = now + wait
                        return dict(item)
                failed = self._mutate(fail)
                results.append({"name": job["name"], "ok": False,
                                "state": failed["state"],
                                "attempts": failed["attempts"],
                                "error": failed["last_error"]})
                continue

            def done(data, job_id=job_id, result=result):
                for item in data["jobs"]:
                    if item["id"] == job_id:
                        item["attempts"] += 1
                        item["state"] = "done"
                        item["finished_at"] = now
                        item["result"] = _jsonable(result)
                        return dict(item)
            finished = self._mutate(done)
            results.append({"name": job["name"], "ok": True,
                            "state": "done",
                            "attempts": finished["attempts"],
                            "result": finished["result"]})
        return results

    def _default_handler(self, job):
        payload = job["payload"]
        if job["action"] == "notify":
            # بايثون/المفسر مفيهوش إشعارات نظام: التسجيل صريح،
            # والإشعار الحقيقي من JobService على أندرويد
            return {"notified": payload.get("عنوان",
                                            payload.get("title", "")),
                    "channel": "recorded-only"}
        if job["action"] == "save":
            key = str(payload.get("مفتاح", payload.get("key")))
            value = payload.get("قيمة", payload.get("value"))

            def put(data):
                data.setdefault("kv", {})[key] = value
                return True
            self._mutate(put)
            return {"saved": key}
        if job["action"] == "http_post":
            url = payload.get("رابط", payload.get("url"))
            body = payload.get("جسم", payload.get("body", {}))
            raw = body.encode("utf-8") if isinstance(body, str) \
                else json.dumps(body, ensure_ascii=False).encode()
            headers = {"Content-Type": payload.get(
                "نوع_محتوى", payload.get("content_type",
                                         "application/json"))}
            for key, value in (payload.get("ترويسات")
                               or payload.get("headers")
                               or {}).items():
                headers[str(key)] = str(value)
            req = urllib.request.Request(url, data=raw, headers=headers,
                                         method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                return {"status": resp.status,
                        "bytes": len(resp.read(65536))}
        if job["action"] == "binary_rpc":
            return binary_rpc_call(
                payload.get("رابط", payload.get("url")),
                payload.get("طريقة", payload.get("method")),
                payload.get("مخطط_طلب", payload.get("request_schema")),
                payload.get("طلب", payload.get("request", {})),
                payload.get("مخطط_رد", payload.get("response_schema")))
        raise SahlError(f"فعل عمل محفوظ مش معروف: {job['action']}")

    def kv(self):
        with self._lock:
            return dict(self._load().get("kv", {}))


def work_job_public(job):
    """شكل العمل زي ما بيرجع لسهل (عربي + إنجليزي)."""
    if job is None:
        return None
    return {"اسم": job["name"], "name": job["name"], "معرف": job["id"],
            "فعل": job["action"], "action": job["action"],
            "حالة": job["state"], "state": job["state"],
            "محاولات": job["attempts"], "attempts": job["attempts"],
            "أقصى_محاولات": job["max_attempts"],
            "يشتغل_في": job["run_at"], "run_at": job["run_at"],
            "آخر_خطأ": job.get("last_error", ""),
            "نتيجة": job.get("result")}


# =====================================================================
# فوترة Play: كتالوج + آلة حالة شراء (الشراء الحقيقي محتاج Play)
# =====================================================================
_PRODUCT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,127}$")
_PRODUCT_TYPES = {"منتج": "inapp", "inapp": "inapp", "in_app": "inapp",
                  "اشتراك": "subs", "subs": "subs",
                  "subscription": "subs"}
# حالات الشراء: pending (دفع مؤجل) / purchased / canceled / consumed /
# refunded. الإقرار (acknowledge) علم منفصل لازم خلال 3 أيام وإلا
# Google بيرجع الفلوس تلقائياً.
_PURCHASE_TRANSITIONS = {
    None: {"pending", "purchased", "canceled"},
    "canceled": {"pending", "purchased"},
    "consumed": {"pending", "purchased"},
    "refunded": {"pending", "purchased"},
    "pending": {"purchased", "canceled"},
    "purchased": {"purchased", "refunded", "consumed", "canceled"},
}


def normalize_billing_catalog(products, line=None):
    """قائمة منتجات سهل -> {id: منتج مطبع}. الأسعار الحقيقية من
    Play Console بس؛ أي سعر مكتوب هنا عرض تجريبي وبيتعلم كده."""
    if isinstance(products, dict):
        products = products.get("منتجات", products.get("products", []))
    if not isinstance(products, list) or not products:
        raise SahlError(
            "كتالوج منتجات المتجر لازم قائمة مش فاضية: "
            "[{\"معرف\": \"pro_monthly\", \"نوع\": \"اشتراك\", "
            "\"عنوان\": \"برو شهري\"}]", line)
    catalog = {}
    for item in products:
        if not isinstance(item, dict):
            raise SahlError("كل منتج في الكتالوج لازم قاموس", line)
        pid = str(item.get("معرف", item.get("id",
                                            item.get("product_id", ""))))
        if not _PRODUCT_ID_RE.match(pid):
            raise SahlError(
                f"معرف منتج Play مش سليم «{pid}» — حروف إنجليزية "
                "صغيرة وأرقام و._- بس، ولازم يطابق معرف Play Console "
                "بالحرف", line)
        if pid in catalog:
            raise SahlError(f"معرف المنتج مكرر في الكتالوج: {pid}", line)
        raw_type = str(item.get("نوع", item.get("type", "منتج")))
        ptype = _PRODUCT_TYPES.get(raw_type)
        if ptype is None:
            raise SahlError(
                f"نوع منتج «{pid}» مش معروف «{raw_type}» — منتج أو "
                "اشتراك", line)
        title = str(item.get("عنوان", item.get("title", ""))).strip()
        if not title:
            raise SahlError(f"منتج «{pid}» محتاج عنوان", line)
        catalog[pid] = {
            "id": pid, "type": ptype, "title": title,
            "description": str(item.get("وصف",
                                        item.get("description", ""))),
            # سعر معلن محلياً للعرض قبل الاتصال بس — مش سعر Play
            "declared_price": str(item.get("سعر",
                                           item.get("price", ""))),
            "price_source": "declared-local-only"}
    return catalog


def apply_purchase_event(record, event, line=None):
    """آلة حالة الشراء: حدث من مكتبة Play (أو اختبار) -> سجل جديد.
    انتقالات غير مشروعة خطأ صريح. record ممكن يكون None."""
    if not isinstance(event, dict):
        raise SahlError("حدث شراء لازم قاموس", line)
    pid = str(event.get("معرف", event.get("product_id",
                                           event.get("id", ""))))
    if not _PRODUCT_ID_RE.match(pid):
        raise SahlError(f"حدث شراء بمعرف منتج مش سليم: {pid!r}", line)
    state = str(event.get("حالة", event.get("state", "")))
    state = {"معلق": "pending", "مشترى": "purchased",
             "ملغي": "canceled", "مستهلك": "consumed",
             "مسترد": "refunded"}.get(state, state)
    current = record.get("state") if record else None
    if state not in _PURCHASE_TRANSITIONS.get(current, set()):
        raise SahlError(
            f"انتقال حالة شراء غير مشروع لمنتج {pid}: "
            f"{current or 'لا شيء'} -> {state or '؟'}", line)
    out = dict(record or {"product_id": pid, "acknowledged": False,
                          "consumed": False, "order_id": "",
                          "purchase_time": 0})
    out["product_id"] = pid
    out["state"] = state
    if "acknowledged" in event or "مقر" in event:
        out["acknowledged"] = bool(event.get("acknowledged",
                                             event.get("مقر")))
    if state == "consumed":
        out["consumed"] = True
        out["acknowledged"] = True  # الاستهلاك بيقر ضمنياً في Play
    if state in ("pending", "purchased") and current in (
            None, "canceled", "consumed", "refunded"):
        out["acknowledged"] = bool(event.get("acknowledged", False))
        out["consumed"] = False
    token = event.get("رمز", event.get("token",
                                       event.get("purchase_token")))
    if token:
        # الرمز الكامل بيتحفظ داخلياً للإقرار/الاستهلاك بس؛ اللي
        # بيرجع لسهل بصمة مختصرة (purchase_status_public)
        out["token"] = str(token)
    if event.get("order_id") or event.get("معرف_طلب"):
        out["order_id"] = str(event.get("order_id",
                                        event.get("معرف_طلب")))
    if event.get("purchase_time") or event.get("وقت"):
        out["purchase_time"] = event.get("purchase_time",
                                         event.get("وقت"))
    out["updated_at"] = event.get("وقت_حدث", time.time())
    return out


def purchase_entitled(record):
    return bool(record) and record.get("state") == "purchased" \
        and not record.get("consumed")


def purchase_status_public(record, catalog_entry=None):
    """حالة شراء آمنة للعرض في سهل (من غير رمز الشراء الكامل)."""
    if record is None:
        state, entitled, ack = "none", False, False
        token_hint = ""
    else:
        state = record.get("state", "none")
        entitled = purchase_entitled(record)
        ack = bool(record.get("acknowledged"))
        token = record.get("token", "")
        token_hint = (hashlib.sha256(token.encode()).hexdigest()[:12]
                      if token else "")
    out = {"حالة": state, "state": state,
           "مستحق": entitled, "entitled": entitled,
           "مقر": ack, "acknowledged": ack,
           "يحتاج_إقرار": bool(entitled and not ack),
           "needs_acknowledge": bool(entitled and not ack),
           "بصمة_رمز": token_hint}
    if catalog_entry:
        out.update({"معرف": catalog_entry["id"],
                    "id": catalog_entry["id"],
                    "نوع": catalog_entry["type"],
                    "عنوان": catalog_entry["title"]})
    return out


class BillingState:
    """كتالوج + سجلات شراء (مرجع بايثون/مفسر؛ على أندرويد نفس
    الحالة في SharedPreferences وبتتحدث من مكتبة Play الحقيقية)."""

    def __init__(self):
        self.catalog = {}
        self.purchases = {}

    def define_catalog(self, products, line=None):
        self.catalog = normalize_billing_catalog(products, line)
        return self.catalog

    def apply_event(self, event, line=None):
        pid = str(event.get("معرف", event.get(
            "product_id", event.get("id", "")))) \
            if isinstance(event, dict) else ""
        if self.catalog and pid not in self.catalog:
            raise SahlError(
                f"حدث شراء لمنتج مش في الكتالوج: {pid} — عرفه الأول "
                "بـ«عرف_منتجات_متجر» وبنفس معرف Play Console", line)
        record = apply_purchase_event(self.purchases.get(pid), event,
                                      line)
        self.purchases[pid] = record
        return record

    def status(self, product_id, line=None):
        if self.catalog and product_id not in self.catalog:
            raise SahlError(
                f"منتج مش في الكتالوج: {product_id}", line)
        return purchase_status_public(
            self.purchases.get(product_id),
            self.catalog.get(product_id))


# =====================================================================
# إعداد VPN (حلقة محلية افتراضياً — مفيش خادم)
# =====================================================================
_PACKAGE_RE = re.compile(r"^[a-zA-Z][\w]*(\.[a-zA-Z][\w]*)+$")
VPN_MODE = "local-loopback-sinkhole"


def normalize_vpn_config(config=None, line=None):
    """إعداد VPN مطبع ومتحقق. الافتراضي: عنوان/مسار حلقة محلية
    وتطبيقك بس — مايكسرش إنترنت الجهاز ومايدعيش نفق."""
    config = config or {}
    if config is True:
        config = {}
    if not isinstance(config, dict):
        raise SahlError("إعداد في_بي_ان لازم قاموس", line)

    def opt(*keys, default=None):
        for key in keys:
            if key in config and config[key] is not None:
                return config[key]
        return default

    session = str(opt("جلسة", "اسم", "session", "name",
                      default="سهل")).strip()
    if not session or len(session) > 64 \
            or any(ord(c) < 32 for c in session):
        raise SahlError("اسم جلسة VPN نص لحد 64 حرف", line)
    mtu = opt("mtu", "وحدة_نقل", default=1500)
    if isinstance(mtu, bool) or not isinstance(mtu, (int, float)) \
            or int(mtu) != mtu or not 576 <= mtu <= 9000:
        raise SahlError(
            f"MTU الـVPN رقم صحيح من 576 لـ 9000، جاله {mtu!r}", line)
    address = str(opt("عنوان", "address", default="10.77.0.2/32"))
    routes = opt("مسارات", "routes", default=["10.77.0.1/32"])
    dns = opt("dns", "خوادم_أسماء", default=[])
    allowed = opt("تطبيقات_مسموحة", "allowed_apps", default=[])
    disallowed = opt("تطبيقات_مستثناة", "disallowed_apps", default=[])
    for label, value in (("مسارات", routes), ("dns", dns),
                         ("تطبيقات_مسموحة", allowed),
                         ("تطبيقات_مستثناة", disallowed)):
        if isinstance(value, str):
            value = [value]
            if label == "مسارات":
                routes = value
            elif label == "dns":
                dns = value
            elif label == "تطبيقات_مسموحة":
                allowed = value
            else:
                disallowed = value
        if not isinstance(value, list):
            raise SahlError(f"إعداد VPN «{label}» لازم قائمة", line)
    try:
        iface = ipaddress.ip_interface(address)
    except ValueError:
        raise SahlError(
            f"عنوان VPN لازم CIDR سليم زي 10.77.0.2/32، جاله "
            f"{address!r}", line)
    parsed_routes, warnings = [], []
    allow_blackhole = bool(opt("سماح_حجب_كامل", "allow_blackhole",
                               default=False))
    for route in routes:
        try:
            network = ipaddress.ip_network(str(route), strict=False)
        except ValueError:
            raise SahlError(
                f"مسار VPN مش CIDR سليم: {route!r}", line)
        if network.prefixlen == 0 and not allow_blackhole:
            raise SahlError(
                "مسار VPN شامل (0.0.0.0/0) من غير خادم نفق بيحجب "
                "إنترنت الجهاز كله — سهل مفيهاش خادم VPN. لو قصدك "
                "حجب كامل فعلاً (جدار ناري محلي) اكتب "
                "{\"سماح_حجب_كامل\": صح} صراحة", line)
        if network.prefixlen < 8 and network.prefixlen != 0:
            warnings.append(
                f"مسار واسع {network}: حركة كتير هتدخل النفق "
                "المحلي وتتسقط")
        parsed_routes.append(str(network))
    if not parsed_routes:
        raise SahlError(
            "VPN محتاج مسار واحد على الأقل (الافتراضي حلقة محلية "
            "10.77.0.1/32)", line)
    parsed_dns = []
    for server in dns:
        try:
            parsed_dns.append(str(ipaddress.ip_address(str(server))))
        except ValueError:
            raise SahlError(
                f"خادم DNS في VPN لازم عنوان IP، جاله {server!r}", line)
    for label, apps in (("مسموحة", allowed), ("مستثناة", disallowed)):
        for app in apps:
            if not _PACKAGE_RE.match(str(app)):
                raise SahlError(
                    f"تطبيق {label} في VPN لازم اسم حزمة سليم، جاله "
                    f"{app!r}", line)
    if allowed and disallowed:
        raise SahlError(
            "VPN: يا تطبيقات مسموحة يا مستثناة — أندرويد نفسه "
            "مايقبلش الاتنين معاً", line)
    return {
        "session": session, "mtu": int(mtu),
        "address": str(iface.ip), "prefix": iface.network.prefixlen,
        "routes": parsed_routes, "dns": parsed_dns,
        "allowed_apps": [str(a) for a in allowed],
        "disallowed_apps": [str(a) for a in disallowed],
        # من غير قائمة: تطبيقك بس (أأمن افتراضي، مايلمسش باقي الجهاز)
        "self_only": not allowed and not disallowed,
        "blocking": bool(opt("حاجب", "blocking", default=False)),
        "allow_blackhole": allow_blackhole,
        "mode": VPN_MODE, "server": None, "warnings": warnings}


def vpn_status_public(state, config=None, packets=0, byte_count=0,
                      error="", prepared=None):
    cfg = config or normalize_vpn_config()
    return {"حالة": state, "state": state,
            "وضع": VPN_MODE, "mode": VPN_MODE,
            "خادم": None, "server": None,
            "نفق_إنترنت": False, "internet_tunnel": False,
            "جلسة": cfg["session"], "session": cfg["session"],
            "مسارات": cfg["routes"], "routes": cfg["routes"],
            "حزم": packets, "packets": packets,
            "بايتات": byte_count, "bytes": byte_count,
            "مجهز": prepared, "prepared": prepared,
            "خطأ": error, "error": error,
            "ملحوظة": "حلقة محلية: الحزم اللي تدخل النفق بتتعد "
                      "وتتسقط — مفيش خادم ولا تغيير لعنوان IP "
                      "الخارجي"}


# =====================================================================
# مسح الكود + مكونات المانيفست المشروطة بالاستخدام
# =====================================================================
# المكونات بتتعلن بس لو مستخدمة فعلاً: إعلان VpnService في كل تطبيق
# عبء سياسة Play وخصوصية من غير داعي.

WAVE11_BUILTINS = {
    # VPN
    "جهز_في_بي_ان": "vpn", "vpn_prepare": "vpn",
    "شغل_في_بي_ان": "vpn", "vpn_start": "vpn",
    "اوقف_في_بي_ان": "vpn", "vpn_stop": "vpn",
    "حالة_في_بي_ان": "vpn", "vpn_status": "vpn",
    "عند_تغير_في_بي_ان": "vpn", "on_vpn_change": "vpn",
    # عمل محفوظ
    "عمل_محفوظ": "work", "persisted_work": "work",
    "enqueue_persisted_work": "work",
    "اعمال_محفوظة": "work", "persisted_work_list": "work",
    "الغ_عمل_محفوظ": "work", "cancel_persisted_work": "work",
    "حالة_عمل_محفوظ": "work", "persisted_work_status": "work",
    "نفذ_اعمال_مستحقة": "work", "run_due_work": "work",
    "عند_انتهاء_عمل_محفوظ": "work", "on_persisted_work_done": "work",
    # فوترة
    "عرف_منتجات_متجر": "billing", "billing_catalog": "billing",
    "define_products": "billing",
    "منتجات_متجر": "billing", "billing_products": "billing",
    "اشتر_منتج": "billing", "billing_purchase": "billing",
    "حالة_شراء": "billing", "billing_purchase_state": "billing",
    "مشترياتي": "billing", "billing_purchases": "billing",
    "اقر_شراء": "billing", "billing_acknowledge": "billing",
    "استهلك_شراء": "billing", "billing_consume": "billing",
    "حالة_فوترة": "billing", "billing_status": "billing",
    # ثنائي
    "رمز_رسالة_ثنائية": "rpc", "proto_encode": "rpc",
    "فك_رسالة_ثنائية": "rpc", "proto_decode": "rpc",
    "نداء_ثنائي": "rpc", "binary_rpc": "rpc",
}

WAVE11_PERMISSIONS = {
    "vpn": ["android.permission.ACCESS_NETWORK_STATE",
            "android.permission.POST_NOTIFICATIONS"],
    "work": ["android.permission.RECEIVE_BOOT_COMPLETED",
             "android.permission.POST_NOTIFICATIONS",
             "android.permission.INTERNET",
             "android.permission.ACCESS_NETWORK_STATE"],
    "billing": ["com.android.vending.BILLING"],
    "rpc": ["android.permission.INTERNET",
            "android.permission.ACCESS_NETWORK_STATE"],
}

# صلاحيات لكل دالة (لدمجها في android_plus.BUILTIN_PERMISSIONS)
WAVE11_BUILTIN_PERMISSIONS = {
    name: WAVE11_PERMISSIONS[group]
    for name, group in WAVE11_BUILTINS.items()}

_VPN_CONFIG_KEYS = ("في_بي_ان", "vpn", "VPN")
_BILLING_CONFIG_KEYS = ("فوترة", "منتجات_متجر", "billing", "products")
_WORK_CONFIG_KEYS = ("عمل_محفوظ", "persisted_work")


def _first_key(raw, keys):
    for key in keys:
        if isinstance(raw, dict) and key in raw:
            return raw[key]
    return None


def scan_wave11(stmts):
    used, groups = set(), set()
    for stmt in walk_stmts(stmts or []):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] == "call" and node[1][0] == "var" \
                        and node[1][1] in WAVE11_BUILTINS:
                    used.add(node[1][1])
                    groups.add(WAVE11_BUILTINS[node[1][1]])
    return {"used": used, "groups": groups}


def collect_wave11(raw_config, stmts):
    """يجمع إعداد sahl.json + مسح الكود: مجموعات مطلوبة وصلاحيات
    ومكونات مانيفست مشروطة. إعداد غلط بيفشل البناء برسالة عربية."""
    raw = raw_config or {}
    scan = scan_wave11(stmts)
    groups = set(scan["groups"])
    vpn_config = None
    raw_vpn = _first_key(raw, _VPN_CONFIG_KEYS)
    if raw_vpn is not None and raw_vpn is not False:
        vpn_config = normalize_vpn_config(raw_vpn)
        groups.add("vpn")
    elif "vpn" in groups:
        vpn_config = normalize_vpn_config()
    catalog = {}
    raw_billing = _first_key(raw, _BILLING_CONFIG_KEYS)
    if raw_billing is not None and raw_billing is not False:
        catalog = normalize_billing_catalog(raw_billing)
        groups.add("billing")
    if _first_key(raw, _WORK_CONFIG_KEYS):
        groups.add("work")
    permissions = []
    for group in sorted(groups):
        for perm in WAVE11_PERMISSIONS[group]:
            if perm not in permissions:
                permissions.append(perm)
    return {"groups": sorted(groups), "used": sorted(scan["used"]),
            "vpn_config": vpn_config, "billing_catalog": catalog,
            "permissions": permissions}


def wave11_components_xml(components):
    """مكونات المانيفست للمجموعات المطلوبة بس (فاضية لو مفيش)."""
    groups = set((components or {}).get("groups") or [])
    out = []
    if "vpn" in groups:
        session = _xml_escape(
            str((components.get("vpn_config") or {}).get(
                "session", "سهل")), {'"': "&quot;"})
        out.append(
            '        <service android:name='
            '"com.sahl.runtime.SahlWave11Android$SahlVpnService"\n'
            f'            android:label="{session}"\n'
            '            android:exported="false"\n'
            '            android:permission='
            '"android.permission.BIND_VPN_SERVICE">\n'
            '            <intent-filter>\n'
            '                <action android:name='
            '"android.net.VpnService" />\n'
            '            </intent-filter>\n'
            '        </service>')
    if "work" in groups:
        out.append(
            '        <service android:name='
            '"com.sahl.runtime.SahlWave11Android$SahlWorkJobService"\n'
            '            android:exported="true"\n'
            '            android:permission='
            '"android.permission.BIND_JOB_SERVICE" />\n'
            '        <receiver android:name='
            '"com.sahl.runtime.SahlWave11Android$BootReceiver"\n'
            '            android:exported="true"\n'
            '            android:enabled="true">\n'
            '            <intent-filter>\n'
            '                <action android:name='
            '"android.intent.action.BOOT_COMPLETED" />\n'
            '                <action android:name='
            '"android.intent.action.MY_PACKAGE_REPLACED" />\n'
            '            </intent-filter>\n'
            '        </receiver>')
    return "\n".join(out)


# =====================================================================
# دوال سهل المدمجة (المفسر) — نفس دلالات APK بحدود صريحة
# =====================================================================

def _is_fn_value(value):
    return type(value).__name__ == "SahlFunction" or (
        isinstance(value, tuple) and bool(value)
        and value[0] == "builtin")


def make_wave11_android_builtins(out=None, queue_path=None):
    """دوال wave11 للمفسر. VPN/الشراء الحقيقي في APK بس وبيتقال
    صراحة؛ الطابور والترميز والنداء الثنائي بيشتغلوا فعلاً هنا."""
    state = {"vpn_config": normalize_vpn_config(),
             "vpn_callback": None, "work_callback": None,
             "billing": BillingState(), "queue": None,
             "queue_path": queue_path
             or os.environ.get("SAHL_WAVE11_QUEUE")}

    def queue(options=None):
        path = None
        if isinstance(options, dict):
            path = options.get("ملف", options.get("file"))
        if path:
            if state["queue"] is None \
                    or state["queue"].path != str(path):
                state["queue"] = PersistedWorkQueue(str(path))
            return state["queue"]
        if state["queue"] is None:
            import tempfile
            path = state["queue_path"] or os.path.join(
                tempfile.gettempdir(), "sahl-wave11-work-queue.json")
            state["queue"] = PersistedWorkQueue(path)
        return state["queue"]

    def arity(args, lo, hi, name, line):
        if not lo <= len(args) <= hi:
            raise SahlError(
                f"الدالة «{name}» بتاخد من {lo} لـ {hi} قيمة، "
                f"جالها {len(args)}", line)

    def call_marker(fn, value, line):
        return ("__sahl_call__", fn, [value], line)

    # ---- VPN (المفسر: حالة صريحة، مفيش TUN هنا) ----
    def vpn_unavailable(args, line, action):
        config = state["vpn_config"]
        fn = None
        for arg in args:
            if isinstance(arg, dict):
                config = normalize_vpn_config(arg, line)
                state["vpn_config"] = config
            elif _is_fn_value(arg):
                fn = arg
        status = vpn_status_public(
            "غير_متاح_في_المفسر", config, prepared=False,
            error="VpnService بيشتغل في الـAPK على أندرويد بس — "
                  "المفسر مفيهوش واجهة TUN ولا موافقة نظام")
        status["action"] = action
        status["available"] = False
        if fn is not None:
            return call_marker(fn, status, line)
        return status

    def b_vpn_prepare(a, line):
        arity(a, 0, 2, "جهز_في_بي_ان", line)
        return vpn_unavailable(a, line, "prepare")

    def b_vpn_start(a, line):
        arity(a, 0, 2, "شغل_في_بي_ان", line)
        return vpn_unavailable(a, line, "start")

    def b_vpn_stop(a, line):
        arity(a, 0, 1, "اوقف_في_بي_ان", line)
        return vpn_unavailable(a, line, "stop")

    def b_vpn_status(a, line):
        arity(a, 0, 0, "حالة_في_بي_ان", line)
        return vpn_unavailable(a, line, "status")

    def b_on_vpn_change(a, line):
        arity(a, 1, 1, "عند_تغير_في_بي_ان", line)
        state["vpn_callback"] = a[0]
        return True

    # ---- عمل محفوظ (حقيقي هنا: ملف على القرص) ----
    def b_work_enqueue(a, line):
        arity(a, 2, 4, "عمل_محفوظ", line)
        payload = a[2] if len(a) > 2 else {}
        options = a[3] if len(a) > 3 else {}
        if isinstance(payload, dict) and isinstance(options, dict) \
                and ("تأخير_ثواني" in payload or "delay" in payload) \
                and not options:
            options, payload = payload, {}
        job = queue(options).enqueue(a[0], a[1], payload, options,
                                     line=line)
        return work_job_public(job)

    def b_work_list(a, line):
        arity(a, 0, 1, "اعمال_محفوظة", line)
        wanted = str(a[0]) if a else None
        wanted = {"منتظر": "pending", "شغال": "running",
                  "ناجح": "done", "فاشل": "dead",
                  "ملغي": "canceled"}.get(wanted, wanted)
        return [work_job_public(j)
                for j in queue().list_jobs(wanted)]

    def b_work_cancel(a, line):
        arity(a, 1, 1, "الغ_عمل_محفوظ", line)
        return queue().cancel(str(a[0]))

    def b_work_status(a, line):
        arity(a, 1, 1, "حالة_عمل_محفوظ", line)
        return work_job_public(queue().get(str(a[0])))

    def b_work_run_due(a, line):
        arity(a, 0, 0, "نفذ_اعمال_مستحقة", line)
        results = queue().execute_due()
        fn = state["work_callback"]
        if fn is not None and results:
            return call_marker(fn, results, line)
        return results

    def b_on_work_done(a, line):
        arity(a, 1, 1, "عند_انتهاء_عمل_محفوظ", line)
        state["work_callback"] = a[0]
        return True

    # ---- فوترة (كتالوج/حالة حقيقية، شراء محتاج Play) ----
    def billing_unavailable(action, product_id=""):
        return {"ناجح": False, "ok": False, "action": action,
                "معرف": product_id, "id": product_id,
                "سبب": "يحتاج_متجر_بلاي", "reason": "needs_play_store",
                "خطأ": "الشراء الحقيقي محتاج مكتبة Play Billing "
                       "مربوطة كتبعية ومنتجات معرفة في Play Console "
                       "وتطبيق موقع منشور (ولو مسار اختبار) — "
                       "المفسر مفيهوش متجر، ومفيش شراء متفبرك",
                "error": "needs Play Billing library, Play Console "
                         "products and a signed published app"}

    def b_billing_catalog(a, line):
        arity(a, 1, 1, "عرف_منتجات_متجر", line)
        catalog = state["billing"].define_catalog(a[0], line)
        return [{"معرف": p["id"], "id": p["id"], "نوع": p["type"],
                 "type": p["type"], "عنوان": p["title"],
                 "سعر_معلن": p["declared_price"],
                 "مصدر_السعر": "محلي_للعرض_بس"}
                for p in catalog.values()]

    def b_billing_products(a, line):
        arity(a, 0, 0, "منتجات_متجر", line)
        return [{"معرف": p["id"], "id": p["id"], "نوع": p["type"],
                 "type": p["type"], "عنوان": p["title"],
                 "سعر_معلن": p["declared_price"],
                 "مصدر_السعر": "محلي_للعرض_بس"}
                for p in state["billing"].catalog.values()]

    def b_billing_purchase(a, line):
        arity(a, 1, 2, "اشتر_منتج", line)
        pid = str(a[0])
        if state["billing"].catalog \
                and pid not in state["billing"].catalog:
            raise SahlError(
                f"منتج مش في الكتالوج: {pid} — عرفه الأول بـ"
                "«عرف_منتجات_متجر» وبنفس معرف Play Console", line)
        result = billing_unavailable("purchase", pid)
        if len(a) > 1 and _is_fn_value(a[1]):
            return call_marker(a[1], result, line)
        return result

    def b_billing_state(a, line):
        arity(a, 1, 1, "حالة_شراء", line)
        return state["billing"].status(str(a[0]), line)

    def b_billing_purchases(a, line):
        arity(a, 0, 0, "مشترياتي", line)
        return [state["billing"].status(pid, line)
                for pid in state["billing"].catalog]

    def b_billing_ack_consume(action):
        def fn(a, line):
            arity(a, 1, 2, action, line)
            result = billing_unavailable(action, str(a[0]))
            if len(a) > 1 and _is_fn_value(a[1]):
                return call_marker(a[1], result, line)
            return result
        return fn

    def b_billing_status(a, line):
        arity(a, 0, 0, "حالة_فوترة", line)
        return {"مكتبة_موجودة": False, "library_present": False,
                "متصل": False, "connected": False,
                "منتجات": len(state["billing"].catalog),
                "products": len(state["billing"].catalog),
                "بيئة": "مفسر", "environment": "interpreter",
                "ملحوظة": "الشراء الحقيقي في APK بمكتبة Play "
                          "Billing ومنتجات Play Console بس"}

    # ---- ثنائي (حقيقي هنا) ----
    def b_proto_encode(a, line):
        arity(a, 2, 2, "رمز_رسالة_ثنائية", line)
        return proto_encode_b64(a[0], a[1], line)

    def b_proto_decode(a, line):
        arity(a, 2, 2, "فك_رسالة_ثنائية", line)
        return proto_decode(a[0], a[1], line)

    def b_binary_rpc(a, line):
        arity(a, 5, 6, "نداء_ثنائي", line)
        options = a[5] if len(a) > 5 and isinstance(a[5], dict) else {}
        return binary_rpc_call(
            a[0], a[1], a[2], a[3], a[4],
            timeout=float(options.get("مهلة", options.get(
                "timeout", 15))),
            metadata=options.get("وصفي", options.get("metadata")),
            headers=options.get("ترويسات", options.get("headers")),
            line=line)

    return {
        "جهز_في_بي_ان": b_vpn_prepare, "vpn_prepare": b_vpn_prepare,
        "شغل_في_بي_ان": b_vpn_start, "vpn_start": b_vpn_start,
        "اوقف_في_بي_ان": b_vpn_stop, "vpn_stop": b_vpn_stop,
        "حالة_في_بي_ان": b_vpn_status, "vpn_status": b_vpn_status,
        "عند_تغير_في_بي_ان": b_on_vpn_change,
        "on_vpn_change": b_on_vpn_change,
        "عمل_محفوظ": b_work_enqueue, "persisted_work": b_work_enqueue,
        "enqueue_persisted_work": b_work_enqueue,
        "اعمال_محفوظة": b_work_list,
        "persisted_work_list": b_work_list,
        "الغ_عمل_محفوظ": b_work_cancel,
        "cancel_persisted_work": b_work_cancel,
        "حالة_عمل_محفوظ": b_work_status,
        "persisted_work_status": b_work_status,
        "نفذ_اعمال_مستحقة": b_work_run_due, "run_due_work": b_work_run_due,
        "عند_انتهاء_عمل_محفوظ": b_on_work_done,
        "on_persisted_work_done": b_on_work_done,
        "عرف_منتجات_متجر": b_billing_catalog,
        "billing_catalog": b_billing_catalog,
        "define_products": b_billing_catalog,
        "منتجات_متجر": b_billing_products,
        "billing_products": b_billing_products,
        "اشتر_منتج": b_billing_purchase,
        "billing_purchase": b_billing_purchase,
        "حالة_شراء": b_billing_state,
        "billing_purchase_state": b_billing_state,
        "مشترياتي": b_billing_purchases,
        "billing_purchases": b_billing_purchases,
        "اقر_شراء": b_billing_ack_consume("acknowledge"),
        "billing_acknowledge": b_billing_ack_consume("acknowledge"),
        "استهلك_شراء": b_billing_ack_consume("consume"),
        "billing_consume": b_billing_ack_consume("consume"),
        "حالة_فوترة": b_billing_status, "billing_status": b_billing_status,
        "رمز_رسالة_ثنائية": b_proto_encode, "proto_encode": b_proto_encode,
        "فك_رسالة_ثنائية": b_proto_decode, "proto_decode": b_proto_decode,
        "نداء_ثنائي": b_binary_rpc, "binary_rpc": b_binary_rpc,
    }


# عدد القيم + دالة Java لكل مدمجة (بيستخدمها مولد الكود)
WAVE11_ANDROID_ARITY = {
    "جهز_في_بي_ان": (0, 2, "SahlWave11Android.vpnPrepare"),
    "vpn_prepare": (0, 2, "SahlWave11Android.vpnPrepare"),
    "شغل_في_بي_ان": (0, 2, "SahlWave11Android.vpnStart"),
    "vpn_start": (0, 2, "SahlWave11Android.vpnStart"),
    "اوقف_في_بي_ان": (0, 1, "SahlWave11Android.vpnStop"),
    "vpn_stop": (0, 1, "SahlWave11Android.vpnStop"),
    "حالة_في_بي_ان": (0, 0, "SahlWave11Android.vpnStatus"),
    "vpn_status": (0, 0, "SahlWave11Android.vpnStatus"),
    "عند_تغير_في_بي_ان": (1, 1, "SahlWave11Android.onVpnChange"),
    "on_vpn_change": (1, 1, "SahlWave11Android.onVpnChange"),
    "عمل_محفوظ": (2, 4, "SahlWave11Android.enqueueWork"),
    "persisted_work": (2, 4, "SahlWave11Android.enqueueWork"),
    "enqueue_persisted_work": (2, 4, "SahlWave11Android.enqueueWork"),
    "اعمال_محفوظة": (0, 1, "SahlWave11Android.listWork"),
    "persisted_work_list": (0, 1, "SahlWave11Android.listWork"),
    "الغ_عمل_محفوظ": (1, 1, "SahlWave11Android.cancelWork"),
    "cancel_persisted_work": (1, 1, "SahlWave11Android.cancelWork"),
    "حالة_عمل_محفوظ": (1, 1, "SahlWave11Android.workStatus"),
    "persisted_work_status": (1, 1, "SahlWave11Android.workStatus"),
    "نفذ_اعمال_مستحقة": (0, 0, "SahlWave11Android.runDueWork"),
    "run_due_work": (0, 0, "SahlWave11Android.runDueWork"),
    "عند_انتهاء_عمل_محفوظ": (1, 1, "SahlWave11Android.onWorkDone"),
    "on_persisted_work_done": (1, 1, "SahlWave11Android.onWorkDone"),
    "عرف_منتجات_متجر": (1, 1, "SahlWave11Android.defineProducts"),
    "billing_catalog": (1, 1, "SahlWave11Android.defineProducts"),
    "define_products": (1, 1, "SahlWave11Android.defineProducts"),
    "منتجات_متجر": (0, 0, "SahlWave11Android.billingProducts"),
    "billing_products": (0, 0, "SahlWave11Android.billingProducts"),
    "اشتر_منتج": (1, 2, "SahlWave11Android.billingPurchase"),
    "billing_purchase": (1, 2, "SahlWave11Android.billingPurchase"),
    "حالة_شراء": (1, 1, "SahlWave11Android.purchaseState"),
    "billing_purchase_state": (1, 1, "SahlWave11Android.purchaseState"),
    "مشترياتي": (0, 0, "SahlWave11Android.billingPurchases"),
    "billing_purchases": (0, 0, "SahlWave11Android.billingPurchases"),
    "اقر_شراء": (1, 2, "SahlWave11Android.billingAcknowledge"),
    "billing_acknowledge": (1, 2, "SahlWave11Android.billingAcknowledge"),
    "استهلك_شراء": (1, 2, "SahlWave11Android.billingConsume"),
    "billing_consume": (1, 2, "SahlWave11Android.billingConsume"),
    "حالة_فوترة": (0, 0, "SahlWave11Android.billingStatus"),
    "billing_status": (0, 0, "SahlWave11Android.billingStatus"),
    "رمز_رسالة_ثنائية": (2, 2, "SahlWave11Android.protoEncode"),
    "proto_encode": (2, 2, "SahlWave11Android.protoEncode"),
    "فك_رسالة_ثنائية": (2, 2, "SahlWave11Android.protoDecode"),
    "proto_decode": (2, 2, "SahlWave11Android.protoDecode"),
    "نداء_ثنائي": (5, 6, "SahlWave11Android.binaryRpc"),
    "binary_rpc": (5, 6, "SahlWave11Android.binaryRpc"),
}


# =====================================================================
# مصدر Java للـruntime (نفس ملف runtime/ بالحرف — اختبار بيأكد)
# =====================================================================
JAVA_SOURCE = 'package com.sahl.runtime;\n\nimport android.app.Activity;\nimport android.app.Notification;\nimport android.app.NotificationChannel;\nimport android.app.NotificationManager;\nimport android.app.PendingIntent;\nimport android.app.job.JobInfo;\nimport android.app.job.JobParameters;\nimport android.app.job.JobScheduler;\nimport android.app.job.JobService;\nimport android.content.BroadcastReceiver;\nimport android.content.ComponentName;\nimport android.content.Context;\nimport android.content.Intent;\nimport android.content.SharedPreferences;\nimport android.content.pm.PackageManager;\nimport android.net.VpnService;\nimport android.os.Build;\nimport android.os.Handler;\nimport android.os.IBinder;\nimport android.os.Looper;\nimport android.os.ParcelFileDescriptor;\n\nimport org.json.JSONArray;\nimport org.json.JSONObject;\n\nimport java.io.ByteArrayOutputStream;\nimport java.io.FileInputStream;\nimport java.io.InputStream;\nimport java.io.OutputStream;\nimport java.lang.reflect.InvocationHandler;\nimport java.lang.reflect.Method;\nimport java.lang.reflect.Proxy;\nimport java.net.HttpURLConnection;\nimport java.net.URL;\nimport java.nio.ByteBuffer;\nimport java.nio.ByteOrder;\nimport java.nio.charset.StandardCharsets;\nimport java.security.MessageDigest;\nimport java.util.ArrayList;\nimport java.util.Base64;\nimport java.util.Collections;\nimport java.util.Comparator;\nimport java.util.Iterator;\nimport java.util.LinkedHashMap;\nimport java.util.List;\nimport java.util.Map;\nimport java.util.concurrent.ConcurrentHashMap;\n\n/**\n * موجة 1.1 — أندرويد متقدم في سهل (wave11)، من غير مكتبات خارجية\n * إجبارية:\n *\n * - VpnService حقيقي: prepare بموافقة النظام، خدمة معلنة في\n *   المانيفست (بس لو مستخدمة)، واجهة TUN، بدء/إيقاف/حالة ودالة رد.\n *   حد صادق: مفيش خادم VPN ولا نفق إنترنت — الوضع الافتراضي حلقة\n *   محلية (مسار لعنوان وهمي، الحزم بتتعد وتتسقط، وتطبيقك بس).\n *   توجيه كل الحركة من غير خادم بيحجب الإنترنت فمرفوض إلا بإقرار\n *   صريح «سماح_حجب_كامل».\n * - عمل محفوظ: طابور إجراءات معلنة (إشعار/طلب ويب/حفظ/نداء ثنائي)\n *   في SharedPreferences بيتنفذ من JobService مثبت بعد موت العملية\n *   وإعادة التشغيل، على قد ما أندرويد يسمح. كود سهل نفسه مش\n *   بيشتغل بعد موت العملية — الإجراءات بيانات، والدوال مش بتتسلسل.\n * - فوترة Play: كتالوج وحالة شراء محفوظة وجسر انعكاسي لمكتبة Play\n *   Billing لو اتضافت كتبعية. الشراء الحقيقي محتاج Play Console\n *   ومنتجات وتطبيق موقع منشور — من غيرهم حالة صريحة، مفيش نجاح\n *   متفبرك.\n * - نداء ثنائي SBRPC: RPC مكتوب النوع فوق HTTP بترميز\n *   protobuf-lite. ده مش gRPC (مفيش HTTP/2 ولا .proto).\n */\npublic final class SahlWave11Android {\n    private SahlWave11Android() {}\n\n    private static final String CHANNEL = "sahl_wave11";\n    private static final int REQ_VPN = 7721;\n    private static final int JOB_ID = 7711;\n    private static final int NOTIFY_VPN = 7720;\n    private static final String RPC_CONTENT_TYPE =\n            "application/x-sahl-binary-rpc";\n    private static final Object WORK_LOCK = new Object();\n\n    // ---------- مساعدات قيم ----------\n    private static String str(Object v) {\n        return v == null ? "" : SahlRT.text(v);\n    }\n\n    private static boolean bool(Object v, boolean fallback) {\n        return v == null ? fallback : SahlRT.truthy(v);\n    }\n\n    private static double num(Object v, double fallback) {\n        return v instanceof Number ? ((Number) v).doubleValue() : fallback;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Map<String, Object> opts(Object v) {\n        if (v instanceof Map) {\n            Map<String, Object> out = new LinkedHashMap<>();\n            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {\n                out.put(String.valueOf(e.getKey()), e.getValue());\n            }\n            return out;\n        }\n        return new LinkedHashMap<>();\n    }\n\n    private static Object opt(Map<String, Object> m, String... keys) {\n        for (String k : keys) if (m.containsKey(k)) return m.get(k);\n        return null;\n    }\n\n    private static Map<String, Object> map(Object... kv) {\n        Map<String, Object> m = new LinkedHashMap<>();\n        for (int i = 0; i + 1 < kv.length; i += 2) {\n            m.put(String.valueOf(kv[i]), kv[i + 1]);\n        }\n        return m;\n    }\n\n    private static List<Object> listOf(Object v) {\n        List<Object> out = new ArrayList<>();\n        if (v instanceof List) out.addAll((List<?>) v);\n        else if (v != null) out.add(v);\n        return out;\n    }\n\n    private static Activity activity() { return SahlRT.activity; }\n\n    private static Context context() {\n        Activity a = activity();\n        return a != null ? a.getApplicationContext() : null;\n    }\n\n    private static void deliver(final Object fn, final Object value) {\n        if (fn == null) return;\n        new Handler(Looper.getMainLooper()).post(new Runnable() {\n            @Override public void run() {\n                try { SahlRT.callFn(fn, value); }\n                catch (Throwable ignored) {}\n            }\n        });\n    }\n\n    private static NotificationManager notifications(Context c) {\n        NotificationManager nm = (NotificationManager)\n                c.getSystemService(Context.NOTIFICATION_SERVICE);\n        if (nm != null && Build.VERSION.SDK_INT >= 26) {\n            nm.createNotificationChannel(new NotificationChannel(\n                    CHANNEL, "سهل — خلفية وVPN",\n                    NotificationManager.IMPORTANCE_DEFAULT));\n        }\n        return nm;\n    }\n\n    private static Notification.Builder builder(Context c) {\n        notifications(c);\n        return Build.VERSION.SDK_INT >= 26\n                ? new Notification.Builder(c, CHANNEL)\n                : new Notification.Builder(c);\n    }\n\n    private static PendingIntent launchPending(Context c, int code) {\n        Intent i = c.getPackageManager()\n                .getLaunchIntentForPackage(c.getPackageName());\n        if (i == null) {\n            i = new Intent(Intent.ACTION_MAIN);\n            i.setPackage(c.getPackageName());\n        }\n        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK\n                | Intent.FLAG_ACTIVITY_CLEAR_TOP\n                | Intent.FLAG_ACTIVITY_SINGLE_TOP);\n        return PendingIntent.getActivity(c, code, i,\n                PendingIntent.FLAG_UPDATE_CURRENT\n                        | PendingIntent.FLAG_IMMUTABLE);\n    }\n\n    // ---------- JSON <-> قيم سهل ----------\n    private static Object toJson(Object v) {\n        if (v == null || v instanceof String || v instanceof Number\n                || v instanceof Boolean) return v;\n        if (v instanceof Map) {\n            JSONObject o = new JSONObject();\n            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {\n                try { o.put(String.valueOf(e.getKey()), toJson(e.getValue())); }\n                catch (Exception ignored) {}\n            }\n            return o;\n        }\n        if (v instanceof List) {\n            JSONArray a = new JSONArray();\n            for (Object item : (List<?>) v) a.put(toJson(item));\n            return a;\n        }\n        return String.valueOf(v);\n    }\n\n    private static Object fromJson(Object v) {\n        if (v == null || v == JSONObject.NULL) return null;\n        if (v instanceof JSONObject) {\n            Map<String, Object> out = new LinkedHashMap<>();\n            Iterator<String> keys = ((JSONObject) v).keys();\n            while (keys.hasNext()) {\n                String k = keys.next();\n                out.put(k, fromJson(((JSONObject) v).opt(k)));\n            }\n            return out;\n        }\n        if (v instanceof JSONArray) {\n            List<Object> out = new ArrayList<>();\n            JSONArray a = (JSONArray) v;\n            for (int i = 0; i < a.length(); i++) out.add(fromJson(a.opt(i)));\n            return out;\n        }\n        return v;\n    }\n\n    /** تهيئة من MainActivity: جدولة العمل المحفوظ المستحق/القادم. */\n    public static void init(Activity activity) {\n        if (activity == null) return;\n        try { scheduleWork(activity.getApplicationContext()); }\n        catch (Throwable ignored) {}\n    }\n\n    public static void handleActivityResult(Activity activity,\n            int requestCode, int resultCode, Intent data) {\n        if (requestCode != REQ_VPN) return;\n        boolean granted = resultCode == Activity.RESULT_OK;\n        Object fn = vpnPrepareCallback;\n        vpnPrepareCallback = null;\n        Map<String, Object> pending = vpnPendingConfig;\n        vpnPendingConfig = null;\n        if (granted && pending != null && activity != null) {\n            startVpnService(activity, pending);\n        } else if (!granted) {\n            vpnState = "مرفوض";\n            vpnError = "المستخدم رفض موافقة VPN من النظام";\n            persistVpn(activity);\n            notifyVpnChange();\n        }\n        deliver(fn, vpnStatusMap(granted));\n    }\n\n    // ================= VPN =================\n    private static volatile String vpnState = "موقوف";\n    private static volatile String vpnError = "";\n    private static volatile long vpnPackets = 0;\n    private static volatile long vpnBytes = 0;\n    private static volatile Map<String, Object> vpnConfig = null;\n    private static Object vpnCallback;\n    private static Object vpnPrepareCallback;\n    private static Map<String, Object> vpnPendingConfig;\n\n    private static Map<String, Object> defaultVpnConfig() {\n        return map("session", "سهل", "mtu", 1500L,\n                "address", "10.77.0.2", "prefix", 32L,\n                "routes", new ArrayList<Object>(\n                        Collections.singletonList("10.77.0.1/32")),\n                "dns", new ArrayList<Object>(),\n                "allowed", new ArrayList<Object>(),\n                "disallowed", new ArrayList<Object>(),\n                "blocking", false, "allow_blackhole", false);\n    }\n\n    private static Map<String, Object> parseVpnConfig(Object arg) {\n        Map<String, Object> cfg = defaultVpnConfig();\n        if (!(arg instanceof Map)) return cfg;\n        Map<String, Object> o = opts(arg);\n        String session = str(opt(o, "جلسة", "اسم", "session", "name"));\n        if (!session.isEmpty()) cfg.put("session", session);\n        Object mtu = opt(o, "mtu", "وحدة_نقل");\n        if (mtu != null) {\n            long m = (long) num(mtu, -1);\n            if (m < 576 || m > 9000) {\n                throw new RuntimeException(\n                        "MTU الـVPN رقم صحيح من 576 لـ 9000، جاله " + mtu);\n            }\n            cfg.put("mtu", m);\n        }\n        String address = str(opt(o, "عنوان", "address"));\n        if (!address.isEmpty()) {\n            String[] parts = address.split("/", -1);\n            cfg.put("address", parts[0]);\n            if (parts.length > 1) {\n                cfg.put("prefix", Long.parseLong(parts[1]));\n            }\n        }\n        Object routes = opt(o, "مسارات", "routes");\n        if (routes != null) cfg.put("routes", listOf(routes));\n        Object dns = opt(o, "dns", "خوادم_أسماء");\n        if (dns != null) cfg.put("dns", listOf(dns));\n        Object allowed = opt(o, "تطبيقات_مسموحة", "allowed_apps");\n        if (allowed != null) cfg.put("allowed", listOf(allowed));\n        Object disallowed = opt(o, "تطبيقات_مستثناة", "disallowed_apps");\n        if (disallowed != null) cfg.put("disallowed", listOf(disallowed));\n        cfg.put("blocking", bool(opt(o, "حاجب", "blocking"), false));\n        cfg.put("allow_blackhole", bool(\n                opt(o, "سماح_حجب_كامل", "allow_blackhole"), false));\n        List<Object> routeList = listOf(cfg.get("routes"));\n        if (routeList.isEmpty()) {\n            throw new RuntimeException(\n                    "VPN محتاج مسار واحد على الأقل (الافتراضي حلقة "\n                    + "محلية 10.77.0.1/32)");\n        }\n        for (Object route : routeList) {\n            String r = str(route);\n            if ((r.equals("0.0.0.0/0") || r.equals("::/0"))\n                    && !bool(cfg.get("allow_blackhole"), false)) {\n                throw new RuntimeException(\n                        "مسار VPN شامل (0.0.0.0/0) من غير خادم نفق "\n                        + "بيحجب إنترنت الجهاز كله — سهل مفيهاش خادم "\n                        + "VPN. للحجب الكامل الصريح اكتب "\n                        + "{\\"سماح_حجب_كامل\\": صح}");\n            }\n        }\n        if (!listOf(cfg.get("allowed")).isEmpty()\n                && !listOf(cfg.get("disallowed")).isEmpty()) {\n            throw new RuntimeException(\n                    "VPN: يا تطبيقات مسموحة يا مستثناة — أندرويد "\n                    + "مايقبلش الاتنين معاً");\n        }\n        return cfg;\n    }\n\n    private static Map<String, Object> vpnStatusMap(Boolean prepared) {\n        Map<String, Object> cfg = vpnConfig != null\n                ? vpnConfig : defaultVpnConfig();\n        return map(\n                "حالة", vpnState, "state", vpnState,\n                "وضع", "local-loopback-sinkhole",\n                "mode", "local-loopback-sinkhole",\n                "خادم", null, "server", null,\n                "نفق_إنترنت", false, "internet_tunnel", false,\n                "جلسة", cfg.get("session"), "session", cfg.get("session"),\n                "مسارات", cfg.get("routes"), "routes", cfg.get("routes"),\n                "حزم", vpnPackets, "packets", vpnPackets,\n                "بايتات", vpnBytes, "bytes", vpnBytes,\n                "مجهز", prepared, "prepared", prepared,\n                "خطأ", vpnError, "error", vpnError,\n                "ملحوظة", "حلقة محلية: الحزم اللي تدخل النفق بتتعد "\n                        + "وتتسقط — مفيش خادم ولا تغيير لعنوان IP "\n                        + "الخارجي");\n    }\n\n    private static void persistVpn(Context c) {\n        if (c == null) return;\n        try {\n            c.getSharedPreferences("sahl_wave11_vpn", Context.MODE_PRIVATE)\n                    .edit()\n                    .putString("state", vpnState)\n                    .putString("error", vpnError)\n                    .putLong("packets", vpnPackets)\n                    .putLong("bytes", vpnBytes)\n                    .putLong("updated_at", System.currentTimeMillis())\n                    .apply();\n        } catch (Throwable ignored) {}\n    }\n\n    private static void notifyVpnChange() {\n        deliver(vpnCallback, vpnStatusMap(null));\n    }\n\n    public static Object onVpnChange(Object... a) {\n        vpnCallback = a.length > 0 ? a[0] : null;\n        return true;\n    }\n\n    /** جهز_في_بي_ان(إعداد?, دالة?): موافقة نظام VPN الحقيقية. */\n    public static Object vpnPrepare(Object... a) {\n        Activity act = activity();\n        Object fn = null;\n        for (Object arg : a) {\n            if (arg instanceof Map) vpnConfig = parseVpnConfig(arg);\n            else if (arg instanceof SahlRT.SahlFn) fn = arg;\n        }\n        if (act == null) {\n            vpnState = "غير_متاح";\n            vpnError = "مفيش نشاط شغال لطلب موافقة VPN";\n            Map<String, Object> s = vpnStatusMap(false);\n            deliver(fn, s);\n            return s;\n        }\n        Intent intent = VpnService.prepare(act);\n        if (intent == null) {\n            Map<String, Object> s = vpnStatusMap(true);\n            deliver(fn, s);\n            return s;\n        }\n        vpnPrepareCallback = fn;\n        vpnState = "بانتظار_موافقة";\n        act.startActivityForResult(intent, REQ_VPN);\n        return vpnStatusMap(false);\n    }\n\n    private static void startVpnService(Context c,\n            Map<String, Object> cfg) {\n        vpnConfig = cfg;\n        Intent i = new Intent(c, SahlVpnService.class);\n        i.setAction("com.sahl.wave11.VPN_START");\n        i.putExtra("config", new JSONObject(\n                (Map<?, ?>) toJson(cfg)).toString());\n        vpnState = "بيبدأ";\n        vpnError = "";\n        c.startService(i);\n    }\n\n    /** شغل_في_بي_ان(إعداد?, دالة?): بيجهز الموافقة لو لزم ويبدأ. */\n    public static Object vpnStart(Object... a) {\n        Activity act = activity();\n        Map<String, Object> cfg = defaultVpnConfig();\n        Object fn = null;\n        for (Object arg : a) {\n            if (arg instanceof Map) cfg = parseVpnConfig(arg);\n            else if (arg instanceof SahlRT.SahlFn) fn = arg;\n        }\n        if (act == null) {\n            vpnState = "غير_متاح";\n            vpnError = "مفيش نشاط شغال لبدء VPN";\n            Map<String, Object> s = vpnStatusMap(false);\n            deliver(fn, s);\n            return s;\n        }\n        Intent prepare = VpnService.prepare(act);\n        if (prepare != null) {\n            vpnPendingConfig = cfg;\n            vpnPrepareCallback = fn;\n            vpnState = "بانتظار_موافقة";\n            act.startActivityForResult(prepare, REQ_VPN);\n            return vpnStatusMap(false);\n        }\n        startVpnService(act, cfg);\n        Map<String, Object> s = vpnStatusMap(true);\n        deliver(fn, s);\n        return s;\n    }\n\n    public static Object vpnStop(Object... a) {\n        Context c = context();\n        Object fn = a.length > 0 && a[0] instanceof SahlRT.SahlFn\n                ? a[0] : null;\n        vpnPendingConfig = null;\n        if (c != null) {\n            Intent i = new Intent(c, SahlVpnService.class);\n            i.setAction("com.sahl.wave11.VPN_STOP");\n            try { c.startService(i); } catch (Throwable ignored) {}\n        }\n        vpnState = "بيقف";\n        Map<String, Object> s = vpnStatusMap(null);\n        deliver(fn, s);\n        return s;\n    }\n\n    public static Object vpnStatus(Object... a) {\n        Context c = context();\n        Boolean prepared = null;\n        Activity act = activity();\n        if (act != null) {\n            try { prepared = VpnService.prepare(act) == null; }\n            catch (Throwable ignored) {}\n        }\n        if (c != null && vpnState.equals("موقوف")) {\n            SharedPreferences p = c.getSharedPreferences(\n                    "sahl_wave11_vpn", Context.MODE_PRIVATE);\n            // حالة محفوظة من عملية ماتت: الخدمة مش شغالة في العملية\n            // دي، فمانعرضش «شغال» قديمة كأنها حقيقة\n            vpnPackets = p.getLong("packets", vpnPackets);\n            vpnBytes = p.getLong("bytes", vpnBytes);\n        }\n        return vpnStatusMap(prepared);\n    }\n\n    /** خدمة VPN الحقيقية: TUN حلقة محلية، عدّ وإسقاط، من غير خادم. */\n    public static final class SahlVpnService extends VpnService {\n        private ParcelFileDescriptor tun;\n        private Thread reader;\n        private volatile boolean running;\n\n        @Override public IBinder onBind(Intent intent) {\n            return super.onBind(intent);\n        }\n\n        @Override public int onStartCommand(Intent intent, int flags,\n                int startId) {\n            if (intent != null && "com.sahl.wave11.VPN_STOP"\n                    .equals(intent.getAction())) {\n                stopTunnel("موقوف");\n                stopSelf();\n                return START_NOT_STICKY;\n            }\n            Map<String, Object> cfg = defaultVpnConfig();\n            try {\n                String raw = intent == null ? null\n                        : intent.getStringExtra("config");\n                if (raw != null) {\n                    cfg = opts(fromJson(new JSONObject(raw)));\n                    Map<String, Object> merged = defaultVpnConfig();\n                    merged.putAll(cfg);\n                    cfg = merged;\n                }\n                establish(cfg);\n            } catch (Throwable e) {\n                vpnState = "خطأ";\n                vpnError = String.valueOf(e.getMessage());\n                persistVpn(this);\n                notifyVpnChange();\n                stopSelf();\n                return START_NOT_STICKY;\n            }\n            return START_STICKY;\n        }\n\n        private void establish(Map<String, Object> cfg) throws Exception {\n            stopTunnel(null);\n            Builder builder = new Builder();\n            builder.setSession(str(cfg.get("session")));\n            builder.setMtu((int) num(cfg.get("mtu"), 1500));\n            builder.addAddress(str(cfg.get("address")),\n                    (int) num(cfg.get("prefix"), 32));\n            for (Object route : listOf(cfg.get("routes"))) {\n                String[] parts = str(route).split("/", -1);\n                int prefix = parts.length > 1\n                        ? Integer.parseInt(parts[1]) : 32;\n                builder.addRoute(parts[0], prefix);\n            }\n            for (Object dns : listOf(cfg.get("dns"))) {\n                builder.addDnsServer(str(dns));\n            }\n            List<Object> allowed = listOf(cfg.get("allowed"));\n            List<Object> disallowed = listOf(cfg.get("disallowed"));\n            try {\n                if (!allowed.isEmpty()) {\n                    for (Object app : allowed) {\n                        builder.addAllowedApplication(str(app));\n                    }\n                } else if (!disallowed.isEmpty()) {\n                    for (Object app : disallowed) {\n                        builder.addDisallowedApplication(str(app));\n                    }\n                } else {\n                    // الافتراضي الآمن: تطبيقك بس يدخل النفق المحلي\n                    builder.addAllowedApplication(getPackageName());\n                }\n            } catch (PackageManager.NameNotFoundException e) {\n                throw new IllegalStateException(\n                        "تطبيق في قائمة VPN مش موجود: " + e.getMessage());\n            }\n            builder.setBlocking(bool(cfg.get("blocking"), false));\n            tun = builder.establish();\n            if (tun == null) {\n                throw new IllegalStateException(\n                        "النظام رفض إنشاء واجهة TUN (موافقة VPN "\n                        + "مسحوبة أو VPN تاني شغال)");\n            }\n            vpnConfig = cfg;\n            vpnState = "شغال";\n            vpnError = "";\n            vpnPackets = 0;\n            vpnBytes = 0;\n            running = true;\n            persistVpn(this);\n            notifyVpnChange();\n            NotificationManager nm = notifications(this);\n            if (nm != null) {\n                nm.notify(NOTIFY_VPN, builder(this)\n                        .setSmallIcon(android.R.drawable.ic_dialog_info)\n                        .setContentTitle(str(cfg.get("session")))\n                        .setContentText("VPN محلي شغال (حلقة محلية، "\n                                + "من غير خادم)")\n                        .setContentIntent(launchPending(this, NOTIFY_VPN))\n                        .setOngoing(true)\n                        .build());\n            }\n            final int mtu = (int) num(cfg.get("mtu"), 1500);\n            final ParcelFileDescriptor fd = tun;\n            reader = new Thread(new Runnable() {\n                @Override public void run() {\n                    byte[] buffer = new byte[Math.max(mtu, 4096)];\n                    try (FileInputStream in = new FileInputStream(\n                            fd.getFileDescriptor())) {\n                        int read;\n                        while (running\n                                && (read = in.read(buffer)) >= 0) {\n                            if (read == 0) continue;\n                            // حلقة محلية: عدّ وإسقاط بس. مفيش خادم\n                            // يتبعتله، ومفيش ادعاء نفق إنترنت.\n                            vpnPackets++;\n                            vpnBytes += read;\n                            if (vpnPackets % 50 == 0) {\n                                persistVpn(SahlVpnService.this);\n                            }\n                        }\n                    } catch (Throwable ignored) {\n                        // إغلاق TUN عند الإيقاف بيقطع القراءة — متوقع\n                    }\n                }\n            }, "sahl-vpn-loopback");\n            reader.setDaemon(true);\n            reader.start();\n        }\n\n        private void stopTunnel(String newState) {\n            running = false;\n            if (tun != null) {\n                try { tun.close(); } catch (Throwable ignored) {}\n                tun = null;\n            }\n            NotificationManager nm = notifications(this);\n            if (nm != null) nm.cancel(NOTIFY_VPN);\n            if (newState != null) {\n                vpnState = newState;\n                persistVpn(this);\n                notifyVpnChange();\n            }\n        }\n\n        @Override public void onRevoke() {\n            stopTunnel("مسحوب");\n            stopSelf();\n            super.onRevoke();\n        }\n\n        @Override public void onDestroy() {\n            stopTunnel("موقوف");\n            super.onDestroy();\n        }\n    }\n\n    // ================= عمل محفوظ بعد موت العملية =================\n    private static Object workCallback;\n\n    private static String canonicalAction(String action) {\n        if (action.equals("اشعار") || action.equals("إشعار")\n                || action.equals("notify")) return "notify";\n        if (action.equals("طلب_ويب") || action.equals("http_post")\n                || action.equals("http")) return "http_post";\n        if (action.equals("حفظ") || action.equals("save")) return "save";\n        if (action.equals("نداء_ثنائي") || action.equals("binary_rpc")) {\n            return "binary_rpc";\n        }\n        return null;\n    }\n\n    private static SharedPreferences workPrefs(Context c) {\n        return c.getSharedPreferences("sahl_wave11_work",\n                Context.MODE_PRIVATE);\n    }\n\n    private static JSONArray loadQueue(Context c) {\n        try {\n            return new JSONArray(workPrefs(c).getString("queue", "[]"));\n        } catch (Exception e) {\n            return new JSONArray();\n        }\n    }\n\n    private static void saveQueue(Context c, JSONArray queue) {\n        // تاريخ منتهي محدود: آخر 50 منجز/ميت/ملغي\n        List<JSONObject> jobs = new ArrayList<>();\n        for (int i = 0; i < queue.length(); i++) {\n            JSONObject job = queue.optJSONObject(i);\n            if (job != null) jobs.add(job);\n        }\n        int finished = 0;\n        for (JSONObject job : jobs) {\n            String s = job.optString("state");\n            if (s.equals("done") || s.equals("dead")\n                    || s.equals("canceled")) finished++;\n        }\n        JSONArray out = new JSONArray();\n        int drop = Math.max(0, finished - 50);\n        for (JSONObject job : jobs) {\n            String s = job.optString("state");\n            if (drop > 0 && (s.equals("done") || s.equals("dead")\n                    || s.equals("canceled"))) {\n                drop--;\n                continue;\n            }\n            out.put(job);\n        }\n        // commit مش apply: العمل لازم يتحفظ قبل ما العملية تموت\n        workPrefs(c).edit().putString("queue", out.toString()).commit();\n    }\n\n    private static Map<String, Object> workPublic(JSONObject job) {\n        if (job == null) return null;\n        return map(\n                "اسم", job.optString("name"), "name", job.optString("name"),\n                "معرف", job.optString("id"),\n                "فعل", job.optString("action"),\n                "action", job.optString("action"),\n                "حالة", job.optString("state"),\n                "state", job.optString("state"),\n                "محاولات", (long) job.optInt("attempts"),\n                "attempts", (long) job.optInt("attempts"),\n                "أقصى_محاولات", (long) job.optInt("max_attempts", 3),\n                "يشتغل_في", job.optLong("run_at") / 1000.0,\n                "run_at", job.optLong("run_at") / 1000.0,\n                "آخر_خطأ", job.optString("last_error"),\n                "نتيجة", fromJson(job.opt("result")));\n    }\n\n    private static void checkHttpUrl(String url) {\n        if (url == null || url.isEmpty()) {\n            throw new RuntimeException("رابط العمل المحفوظ لازم نص");\n        }\n        if (url.startsWith("https://")) return;\n        if (url.startsWith("http://localhost")\n                || url.startsWith("http://127.0.0.1")\n                || url.startsWith("http://10.0.2.2")) return;\n        throw new RuntimeException(\n                "http المكشوف مرفوض — https، أو http للحلقة "\n                + "المحلية بس (localhost/127.0.0.1)");\n    }\n\n    /** عمل_محفوظ(اسم، فعل، بيانات، خيارات?) — بيتحفظ ويتجدول فوراً. */\n    public static Object enqueueWork(Object... a) {\n        Context c = context();\n        if (c == null) {\n            throw new RuntimeException(\n                    "عمل_محفوظ محتاج تطبيق شغال عشان يتحفظ ويتجدول");\n        }\n        String name = str(a[0]).trim();\n        if (name.isEmpty() || name.length() > 80) {\n            throw new RuntimeException(\n                    "اسم العمل المحفوظ لازم نص مش فاضي لحد 80 حرف");\n        }\n        String action = canonicalAction(str(a[1]));\n        if (action == null) {\n            throw new RuntimeException(\n                    "فعل عمل محفوظ مش معروف «" + str(a[1]) + "» — "\n                    + "المتاح: اشعار، طلب_ويب، حفظ، نداء_ثنائي "\n                    + "(إجراءات معلنة بس، كود سهل مش بيشتغل بعد "\n                    + "موت العملية)");\n        }\n        Map<String, Object> payload = a.length > 2 ? opts(a[2])\n                : new LinkedHashMap<String, Object>();\n        Map<String, Object> options = a.length > 3 ? opts(a[3])\n                : new LinkedHashMap<String, Object>();\n        double delay = num(opt(options, "تأخير_ثواني", "تأخير",\n                "delay_seconds", "delay"), 0);\n        if (delay < 0 || delay > 30.0 * 24 * 3600) {\n            throw new RuntimeException(\n                    "تأخير العمل المحفوظ من 0 لـ 30 يوم");\n        }\n        long maxAttempts = (long) num(opt(options, "محاولات",\n                "max_attempts", "attempts"), 3);\n        if (maxAttempts < 1 || maxAttempts > 10) {\n            throw new RuntimeException(\n                    "محاولات العمل المحفوظ رقم صحيح من 1 لـ 10");\n        }\n        double backoff = num(opt(options, "انتظار_إعادة",\n                "backoff_seconds", "backoff"), 60);\n        if (backoff < 1 || backoff > 86400) {\n            throw new RuntimeException(\n                    "انتظار إعادة العمل المحفوظ من ثانية ليوم");\n        }\n        boolean unique = bool(opt(options, "فريد", "unique"), true);\n        // تحقق خاص بكل فعل قبل الحفظ\n        if (action.equals("notify")\n                && str(opt(payload, "عنوان", "title")).isEmpty()) {\n            throw new RuntimeException(\n                    "عمل محفوظ «اشعار» محتاج {عنوان، نص}");\n        }\n        if (action.equals("http_post")) {\n            checkHttpUrl(str(opt(payload, "رابط", "url")));\n        }\n        if (action.equals("save")\n                && str(opt(payload, "مفتاح", "key")).isEmpty()) {\n            throw new RuntimeException(\n                    "عمل محفوظ «حفظ» محتاج {مفتاح، قيمة}");\n        }\n        if (action.equals("binary_rpc")) {\n            checkHttpUrl(str(opt(payload, "رابط", "url")));\n            checkMethod(str(opt(payload, "طريقة", "method")));\n            if (opt(payload, "مخطط_طلب", "request_schema") == null\n                    || opt(payload, "مخطط_رد", "response_schema")\n                            == null) {\n                throw new RuntimeException(\n                        "عمل محفوظ «نداء_ثنائي» محتاج مخطط_طلب "\n                        + "ومخطط_رد وطلب ورابط وطريقة");\n            }\n        }\n        JSONObject payloadJson = (JSONObject) toJson(payload);\n        if (payloadJson.toString().getBytes(StandardCharsets.UTF_8).length\n                > 64 * 1024) {\n            throw new RuntimeException(\n                    "بيانات العمل المحفوظ أكبر من 64KB (حد التخزين "\n                    + "والجدولة) — ابعت مرجع مش البيانات كلها");\n        }\n        long now = System.currentTimeMillis();\n        JSONObject job = new JSONObject();\n        try {\n            job.put("id", Long.toHexString(now)\n                    + Integer.toHexString(name.hashCode()));\n            job.put("name", name);\n            job.put("action", action);\n            job.put("payload", payloadJson);\n            job.put("state", "pending");\n            job.put("attempts", 0);\n            job.put("max_attempts", maxAttempts);\n            job.put("backoff_seconds", backoff);\n            job.put("created_at", now);\n            job.put("run_at", now + (long) (delay * 1000));\n            job.put("last_error", "");\n        } catch (Exception e) {\n            throw new RuntimeException(String.valueOf(e.getMessage()));\n        }\n        synchronized (WORK_LOCK) {\n            JSONArray queue = loadQueue(c);\n            JSONArray out = new JSONArray();\n            for (int i = 0; i < queue.length(); i++) {\n                JSONObject old = queue.optJSONObject(i);\n                if (old == null) continue;\n                if (unique && old.optString("name").equals(name)\n                        && (old.optString("state").equals("pending")\n                            || old.optString("state").equals("running"))) {\n                    continue;  // فريد: الجديد بيحل محل المنتظر\n                }\n                out.put(old);\n            }\n            out.put(job);\n            saveQueue(c, out);\n        }\n        scheduleWork(c);\n        return workPublic(job);\n    }\n\n    public static Object listWork(Object... a) {\n        Context c = context();\n        List<Object> out = new ArrayList<>();\n        if (c == null) return out;\n        String wanted = a.length > 0 ? str(a[0]) : "";\n        if (wanted.equals("منتظر")) wanted = "pending";\n        if (wanted.equals("شغال")) wanted = "running";\n        if (wanted.equals("ناجح")) wanted = "done";\n        if (wanted.equals("فاشل")) wanted = "dead";\n        if (wanted.equals("ملغي")) wanted = "canceled";\n        synchronized (WORK_LOCK) {\n            JSONArray queue = loadQueue(c);\n            for (int i = 0; i < queue.length(); i++) {\n                JSONObject job = queue.optJSONObject(i);\n                if (job == null) continue;\n                if (!wanted.isEmpty()\n                        && !job.optString("state").equals(wanted)) continue;\n                out.add(workPublic(job));\n            }\n        }\n        return out;\n    }\n\n    public static Object cancelWork(Object... a) {\n        Context c = context();\n        if (c == null) return false;\n        String name = str(a[0]);\n        boolean hit = false;\n        synchronized (WORK_LOCK) {\n            JSONArray queue = loadQueue(c);\n            for (int i = 0; i < queue.length(); i++) {\n                JSONObject job = queue.optJSONObject(i);\n                if (job != null && job.optString("name").equals(name)\n                        && job.optString("state").equals("pending")) {\n                    try { job.put("state", "canceled"); }\n                    catch (Exception ignored) {}\n                    hit = true;\n                }\n            }\n            saveQueue(c, queue);\n        }\n        scheduleWork(c);\n        return hit;\n    }\n\n    public static Object workStatus(Object... a) {\n        Context c = context();\n        if (c == null) return null;\n        String name = str(a[0]);\n        synchronized (WORK_LOCK) {\n            JSONArray queue = loadQueue(c);\n            for (int i = queue.length() - 1; i >= 0; i--) {\n                JSONObject job = queue.optJSONObject(i);\n                if (job != null && job.optString("name").equals(name)) {\n                    return workPublic(job);\n                }\n            }\n        }\n        return null;\n    }\n\n    public static Object onWorkDone(Object... a) {\n        workCallback = a.length > 0 ? a[0] : null;\n        return true;\n    }\n\n    /** جدولة JobScheduler مثبتة لأقرب عمل منتظر (بتعيش بعد الموت\n     *  وإعادة التشغيل على قد ما أندرويد يسمح — قيود البطارية ممكن\n     *  تأخر التنفيذ عن run_at). */\n    static void scheduleWork(Context c) {\n        if (c == null) return;\n        JobScheduler scheduler = (JobScheduler)\n                c.getSystemService(Context.JOB_SCHEDULER_SERVICE);\n        if (scheduler == null) return;\n        long next = Long.MAX_VALUE;\n        synchronized (WORK_LOCK) {\n            JSONArray queue = loadQueue(c);\n            for (int i = 0; i < queue.length(); i++) {\n                JSONObject job = queue.optJSONObject(i);\n                if (job != null\n                        && job.optString("state").equals("pending")) {\n                    next = Math.min(next, job.optLong("run_at"));\n                }\n            }\n        }\n        if (next == Long.MAX_VALUE) {\n            scheduler.cancel(JOB_ID);\n            return;\n        }\n        long latency = Math.max(0, next - System.currentTimeMillis());\n        JobInfo info = new JobInfo.Builder(JOB_ID, new ComponentName(\n                c, SahlWorkJobService.class))\n                .setPersisted(true)\n                .setMinimumLatency(latency)\n                .setBackoffCriteria(60_000, JobInfo.BACKOFF_POLICY_EXPONENTIAL)\n                .build();\n        scheduler.schedule(info);\n    }\n\n    private static Object executeAction(Context c, JSONObject job)\n            throws Exception {\n        String action = job.optString("action");\n        Map<String, Object> payload = opts(\n                fromJson(job.optJSONObject("payload")));\n        if (action.equals("notify")) {\n            String title = str(opt(payload, "عنوان", "title"));\n            String body = str(opt(payload, "نص", "body"));\n            NotificationManager nm = notifications(c);\n            if (nm != null) {\n                int id = 7800 + Math.abs(\n                        job.optString("name").hashCode() % 1000);\n                nm.notify(id, builder(c)\n                        .setSmallIcon(android.R.drawable.ic_dialog_info)\n                        .setContentTitle(title)\n                        .setContentText(body)\n                        .setStyle(new Notification.BigTextStyle()\n                                .bigText(body))\n                        .setContentIntent(launchPending(c, id))\n                        .setAutoCancel(true)\n                        .build());\n            }\n            return map("notified", title);\n        }\n        if (action.equals("save")) {\n            String key = str(opt(payload, "مفتاح", "key"));\n            Object value = opt(payload, "قيمة", "value");\n            c.getSharedPreferences("sahl_wave11_kv", Context.MODE_PRIVATE)\n                    .edit().putString(key,\n                            String.valueOf(toJson(value))).commit();\n            return map("saved", key);\n        }\n        if (action.equals("http_post")) {\n            String url = str(opt(payload, "رابط", "url"));\n            checkHttpUrl(url);\n            Object body = opt(payload, "جسم", "body");\n            byte[] raw = body instanceof String\n                    ? str(body).getBytes(StandardCharsets.UTF_8)\n                    : String.valueOf(toJson(body == null\n                            ? new LinkedHashMap<String, Object>() : body))\n                            .getBytes(StandardCharsets.UTF_8);\n            HttpURLConnection conn = (HttpURLConnection)\n                    new URL(url).openConnection();\n            conn.setRequestMethod("POST");\n            conn.setConnectTimeout(15_000);\n            conn.setReadTimeout(15_000);\n            conn.setDoOutput(true);\n            conn.setRequestProperty("Content-Type", str(opt(payload,\n                    "نوع_محتوى", "content_type")) .isEmpty()\n                    ? "application/json"\n                    : str(opt(payload, "نوع_محتوى", "content_type")));\n            Map<String, Object> headers = opts(\n                    opt(payload, "ترويسات", "headers"));\n            for (Map.Entry<String, Object> e : headers.entrySet()) {\n                conn.setRequestProperty(e.getKey(), str(e.getValue()));\n            }\n            try (OutputStream os = conn.getOutputStream()) {\n                os.write(raw);\n            }\n            int code = conn.getResponseCode();\n            InputStream in = code >= 400 ? conn.getErrorStream()\n                    : conn.getInputStream();\n            int bytes = 0;\n            if (in != null) {\n                byte[] buf = new byte[8192];\n                int read;\n                while ((read = in.read(buf)) >= 0 && bytes < 65536) {\n                    bytes += read;\n                }\n                in.close();\n            }\n            conn.disconnect();\n            if (code < 200 || code >= 300) {\n                throw new RuntimeException(\n                        "طلب ويب العمل المحفوظ رجع HTTP " + code);\n            }\n            return map("status", (long) code, "bytes", (long) bytes);\n        }\n        if (action.equals("binary_rpc")) {\n            return doBinaryRpc(\n                    str(opt(payload, "رابط", "url")),\n                    str(opt(payload, "طريقة", "method")),\n                    opt(payload, "مخطط_طلب", "request_schema"),\n                    opt(payload, "طلب", "request"),\n                    opt(payload, "مخطط_رد", "response_schema"),\n                    null);\n        }\n        throw new RuntimeException("فعل عمل محفوظ مش معروف: " + action);\n    }\n\n    /** تنفيذ المستحق (من JobService أو يدوياً). على الأقل مرة\n     *  واحدة: عمل اتقتلت عمليته وهو شغال بيسترد بعد إيجار 10 دقائق. */\n    static List<Object> executeDueWork(Context c) {\n        List<Object> results = new ArrayList<>();\n        long now = System.currentTimeMillis();\n        List<JSONObject> due = new ArrayList<>();\n        synchronized (WORK_LOCK) {\n            JSONArray queue = loadQueue(c);\n            for (int i = 0; i < queue.length(); i++) {\n                JSONObject job = queue.optJSONObject(i);\n                if (job == null) continue;\n                boolean isDue = (job.optString("state").equals("pending")\n                        && job.optLong("run_at") <= now)\n                        || (job.optString("state").equals("running")\n                            && job.optLong("claimed_at")\n                                    + 600_000 <= now);\n                if (isDue) {\n                    try {\n                        job.put("state", "running");\n                        job.put("claimed_at", now);\n                    } catch (Exception ignored) {}\n                    due.add(job);\n                }\n            }\n            if (!due.isEmpty()) saveQueue(c, queue);\n        }\n        for (JSONObject job : due) {\n            String id = job.optString("id");\n            try {\n                Object result = executeAction(c, job);\n                synchronized (WORK_LOCK) {\n                    JSONArray queue = loadQueue(c);\n                    for (int i = 0; i < queue.length(); i++) {\n                        JSONObject item = queue.optJSONObject(i);\n                        if (item != null\n                                && item.optString("id").equals(id)) {\n                            item.put("attempts",\n                                    item.optInt("attempts") + 1);\n                            item.put("state", "done");\n                            item.put("finished_at",\n                                    System.currentTimeMillis());\n                            item.put("result", toJson(result));\n                        }\n                    }\n                    saveQueue(c, queue);\n                }\n                results.add(map("اسم", job.optString("name"),\n                        "name", job.optString("name"),\n                        "ناجح", true, "ok", true, "state", "done",\n                        "نتيجة", result));\n            } catch (Throwable e) {\n                String state = "pending";\n                int attempts = job.optInt("attempts") + 1;\n                synchronized (WORK_LOCK) {\n                    JSONArray queue = loadQueue(c);\n                    for (int i = 0; i < queue.length(); i++) {\n                        JSONObject item = queue.optJSONObject(i);\n                        if (item != null\n                                && item.optString("id").equals(id)) {\n                          try {\n                            item.put("attempts", attempts);\n                            item.put("last_error",\n                                    e.getClass().getSimpleName()\n                                    + ": " + e.getMessage());\n                            if (attempts >= item.optInt(\n                                    "max_attempts", 3)) {\n                                item.put("state", "dead");\n                                state = "dead";\n                            } else {\n                                item.put("state", "pending");\n                                double wait = Math.min(\n                                        item.optDouble(\n                                                "backoff_seconds", 60)\n                                        * Math.pow(2, attempts - 1),\n                                        6 * 3600);\n                                item.put("run_at", System.currentTimeMillis()\n                                        + (long) (wait * 1000));\n                            }\n                          } catch (Exception ignored) {}\n                        }\n                    }\n                    saveQueue(c, queue);\n                }\n                results.add(map("اسم", job.optString("name"),\n                        "name", job.optString("name"),\n                        "ناجح", false, "ok", false, "state", state,\n                        "خطأ", String.valueOf(e.getMessage())));\n            }\n        }\n        scheduleWork(c);\n        if (!results.isEmpty()) deliver(workCallback, results);\n        return results;\n    }\n\n    /** نفذ_اعمال_مستحقة(): تنفيذ يدوي فوري (خيط خلفي + انتظار). */\n    public static Object runDueWork(Object... a) {\n        final Context c = context();\n        if (c == null) return new ArrayList<Object>();\n        final List<Object> holder = new ArrayList<>();\n        Thread worker = new Thread(new Runnable() {\n            @Override public void run() {\n                holder.addAll(executeDueWork(c));\n            }\n        }, "sahl-work-manual");\n        worker.start();\n        try { worker.join(60_000); }\n        catch (InterruptedException e) {\n            Thread.currentThread().interrupt();\n        }\n        return holder;\n    }\n\n    public static final class SahlWorkJobService extends JobService {\n        @Override public boolean onStartJob(final JobParameters params) {\n            final Context app = getApplicationContext();\n            new Thread(new Runnable() {\n                @Override public void run() {\n                    try { executeDueWork(app); }\n                    catch (Throwable ignored) {}\n                    // الجدولة الجاية اتعملت جوه executeDueWork\n                    jobFinished(params, false);\n                }\n            }, "sahl-work-job").start();\n            return true;  // شغل غير متزامن على خيط\n        }\n\n        @Override public boolean onStopJob(JobParameters params) {\n            // النظام وقفنا (بطارية/قيود): العمل الشغال بيسترد\n            // بالإيجار، والجدولة بتتعاد\n            scheduleWork(getApplicationContext());\n            return true;\n        }\n    }\n\n    public static final class BootReceiver extends BroadcastReceiver {\n        @Override public void onReceive(Context context, Intent intent) {\n            // JobScheduler المثبت بيعيش بعد إعادة التشغيل لوحده،\n            // وده تأكيد إضافي بعد الإقلاع/تحديث التطبيق\n            scheduleWork(context.getApplicationContext());\n        }\n    }\n\n    // ================= فوترة Play (جسر انعكاسي) =================\n    // المكتبة مش مربوطة افتراضياً (حجم واعتماد Play): لو ضفت\n    // com.android.billingclient:billing كتبعية Maven، الجسر ده\n    // بيشتغل معاها بالانعكاس. من غيرها، أو من غير منتجات Play\n    // Console وتطبيق موقع منشور، الشراء بيرجع حالة صريحة.\n\n    private static Object billingClient;\n    private static volatile boolean billingConnected = false;\n    private static final Map<String, Object> productDetailsCache =\n            new ConcurrentHashMap<>();\n    private static final Map<String, String> productPriceCache =\n            new ConcurrentHashMap<>();\n    private static String pendingPurchaseId;\n    private static Object pendingPurchaseCallback;\n\n    private static boolean billingLibraryPresent() {\n        try {\n            Class.forName("com.android.billingclient.api.BillingClient");\n            return true;\n        } catch (Throwable e) {\n            return false;\n        }\n    }\n\n    private static SharedPreferences billingPrefs(Context c) {\n        return c.getSharedPreferences("sahl_wave11_billing",\n                Context.MODE_PRIVATE);\n    }\n\n    private static Map<String, Object> loadCatalog(Context c) {\n        if (c == null) return new LinkedHashMap<>();\n        try {\n            return opts(fromJson(new JSONObject(billingPrefs(c)\n                    .getString("catalog", "{}"))));\n        } catch (Exception e) {\n            return new LinkedHashMap<>();\n        }\n    }\n\n    private static Map<String, Object> loadPurchases(Context c) {\n        if (c == null) return new LinkedHashMap<>();\n        try {\n            return opts(fromJson(new JSONObject(billingPrefs(c)\n                    .getString("purchases", "{}"))));\n        } catch (Exception e) {\n            return new LinkedHashMap<>();\n        }\n    }\n\n    private static void saveBilling(Context c, String key,\n            Map<String, Object> value) {\n        if (c == null) return;\n        billingPrefs(c).edit().putString(key,\n                new JSONObject((Map<?, ?>) toJson(value)).toString())\n                .commit();\n    }\n\n    private static Map<String, Object> billingUnavailable(\n            String action, String productId) {\n        return map("ناجح", false, "ok", false, "action", action,\n                "معرف", productId, "id", productId,\n                "سبب", billingLibraryPresent()\n                        ? "يحتاج_منتجات_بلاي" : "مكتبة_مش_مربوطة",\n                "reason", billingLibraryPresent()\n                        ? "needs_play_products" : "library_not_linked",\n                "خطأ", "الشراء الحقيقي محتاج مكتبة Play Billing "\n                        + "مربوطة كتبعية (com.android.billingclient:"\n                        + "billing) ومنتجات معرفة في Play Console "\n                        + "وتطبيق موقع منشور ولو على مسار اختبار — "\n                        + "مفيش شراء متفبرك",\n                "error", "needs Play Billing library, Play Console "\n                        + "products and a signed published app");\n    }\n\n    private static Map<String, Object> purchasePublic(String productId,\n            Map<String, Object> catalog, Map<String, Object> purchases) {\n        Map<String, Object> entry = opts(catalog.get(productId));\n        Map<String, Object> record = opts(purchases.get(productId));\n        String state = record.isEmpty() ? "none"\n                : str(record.get("state"));\n        boolean entitled = state.equals("purchased")\n                && !bool(record.get("consumed"), false);\n        boolean ack = bool(record.get("acknowledged"), false);\n        String token = str(record.get("token"));\n        String hint = "";\n        if (!token.isEmpty()) {\n            try {\n                byte[] digest = MessageDigest.getInstance("SHA-256")\n                        .digest(token.getBytes(StandardCharsets.UTF_8));\n                StringBuilder sb = new StringBuilder();\n                for (int i = 0; i < 6 && i < digest.length; i++) {\n                    sb.append(String.format("%02x", digest[i]));\n                }\n                hint = sb.toString();\n            } catch (Exception ignored) {}\n        }\n        return map("معرف", productId, "id", productId,\n                "نوع", entry.get("type"), "type", entry.get("type"),\n                "عنوان", entry.get("title"),\n                "حالة", state, "state", state,\n                "مستحق", entitled, "entitled", entitled,\n                "مقر", ack, "acknowledged", ack,\n                "يحتاج_إقرار", entitled && !ack,\n                "needs_acknowledge", entitled && !ack,\n                "بصمة_رمز", hint,\n                "سعر", productPriceCache.containsKey(productId)\n                        ? productPriceCache.get(productId)\n                        : entry.get("declared_price"),\n                "مصدر_السعر", productPriceCache.containsKey(productId)\n                        ? "play" : "محلي_للعرض_بس");\n    }\n\n    /** عرف_منتجات_متجر([{معرف، نوع، عنوان}...]) */\n    public static Object defineProducts(Object... a) {\n        Context c = context();\n        List<Object> items = listOf(a.length > 0 ? a[0] : null);\n        if (items.isEmpty()) {\n            throw new RuntimeException(\n                    "كتالوج منتجات المتجر لازم قائمة مش فاضية: "\n                    + "[{\\"معرف\\": \\"pro_monthly\\", \\"نوع\\": "\n                    + "\\"اشتراك\\", \\"عنوان\\": \\"برو شهري\\"}]");\n        }\n        Map<String, Object> catalog = new LinkedHashMap<>();\n        for (Object item : items) {\n            Map<String, Object> o = opts(item);\n            String pid = str(opt(o, "معرف", "id", "product_id"));\n            if (!pid.matches("[a-z0-9][a-z0-9._-]{0,127}")) {\n                throw new RuntimeException(\n                        "معرف منتج Play مش سليم «" + pid + "» — حروف "\n                        + "إنجليزية صغيرة وأرقام و._- بس، ولازم يطابق "\n                        + "معرف Play Console بالحرف");\n            }\n            if (catalog.containsKey(pid)) {\n                throw new RuntimeException(\n                        "معرف المنتج مكرر في الكتالوج: " + pid);\n            }\n            String rawType = str(opt(o, "نوع", "type"));\n            String type = rawType.equals("اشتراك")\n                    || rawType.equals("subs")\n                    || rawType.equals("subscription") ? "subs" : "inapp";\n            if (!rawType.isEmpty() && !rawType.equals("منتج")\n                    && !rawType.equals("inapp")\n                    && !type.equals("subs")) {\n                throw new RuntimeException(\n                        "نوع منتج «" + pid + "» مش معروف «" + rawType\n                        + "» — منتج أو اشتراك");\n            }\n            String title = str(opt(o, "عنوان", "title")).trim();\n            if (title.isEmpty()) {\n                throw new RuntimeException(\n                        "منتج «" + pid + "» محتاج عنوان");\n            }\n            catalog.put(pid, map("id", pid, "type", type,\n                    "title", title,\n                    "description", str(opt(o, "وصف", "description")),\n                    "declared_price", str(opt(o, "سعر", "price"))));\n        }\n        saveBilling(c, "catalog", catalog);\n        if (billingLibraryPresent() && c != null) {\n            connectBilling(c, null);\n        }\n        return billingProducts();\n    }\n\n    public static Object billingProducts(Object... a) {\n        Context c = context();\n        Map<String, Object> catalog = loadCatalog(c);\n        Map<String, Object> purchases = loadPurchases(c);\n        List<Object> out = new ArrayList<>();\n        for (String pid : catalog.keySet()) {\n            out.add(purchasePublic(pid, catalog, purchases));\n        }\n        return out;\n    }\n\n    public static Object billingStatus(Object... a) {\n        Context c = context();\n        return map("مكتبة_موجودة", billingLibraryPresent(),\n                "library_present", billingLibraryPresent(),\n                "متصل", billingConnected,\n                "connected", billingConnected,\n                "منتجات", (long) loadCatalog(c).size(),\n                "products", (long) loadCatalog(c).size(),\n                "بيئة", "apk", "environment", "apk",\n                "ملحوظة", "الشراء الحقيقي محتاج مكتبة Play Billing "\n                        + "مربوطة ومنتجات Play Console وتطبيق موقع "\n                        + "منشور ولو على مسار اختبار");\n    }\n\n    public static Object purchaseState(Object... a) {\n        Context c = context();\n        String pid = str(a[0]);\n        Map<String, Object> catalog = loadCatalog(c);\n        if (!catalog.isEmpty() && !catalog.containsKey(pid)) {\n            throw new RuntimeException("منتج مش في الكتالوج: " + pid);\n        }\n        return purchasePublic(pid, catalog, loadPurchases(c));\n    }\n\n    public static Object billingPurchases(Object... a) {\n        return billingProducts();\n    }\n\n    public static Object billingPurchase(Object... a) {\n        String pid = str(a[0]);\n        Object fn = a.length > 1 && a[1] instanceof SahlRT.SahlFn\n                ? a[1] : null;\n        Context c = context();\n        Map<String, Object> catalog = loadCatalog(c);\n        if (!catalog.isEmpty() && !catalog.containsKey(pid)) {\n            throw new RuntimeException(\n                    "منتج مش في الكتالوج: " + pid + " — عرفه الأول بـ"\n                    + "«عرف_منتجات_متجر» وبنفس معرف Play Console");\n        }\n        if (!billingLibraryPresent() || activity() == null) {\n            Map<String, Object> result =\n                    billingUnavailable("purchase", pid);\n            deliver(fn, result);\n            return result;\n        }\n        pendingPurchaseId = pid;\n        pendingPurchaseCallback = fn;\n        connectBilling(c, new Runnable() {\n            @Override public void run() { launchPurchase(pid); }\n        });\n        return map("ناجح", false, "ok", false, "action", "purchase",\n                "معرف", pid, "id", pid, "حالة", "جار_البدء",\n                "state", "starting",\n                "ملحوظة", "النتيجة النهائية في دالة الرد وحالة_شراء");\n    }\n\n    public static Object billingAcknowledge(Object... a) {\n        return ackOrConsume(str(a[0]),\n                a.length > 1 && a[1] instanceof SahlRT.SahlFn\n                        ? a[1] : null, false);\n    }\n\n    public static Object billingConsume(Object... a) {\n        return ackOrConsume(str(a[0]),\n                a.length > 1 && a[1] instanceof SahlRT.SahlFn\n                        ? a[1] : null, true);\n    }\n\n    private static Object ackOrConsume(String pid, Object fn,\n            boolean consume) {\n        Context c = context();\n        String action = consume ? "consume" : "acknowledge";\n        Map<String, Object> record = opts(loadPurchases(c).get(pid));\n        String token = str(record.get("token"));\n        if (!billingLibraryPresent() || token.isEmpty()\n                || billingClient == null) {\n            Map<String, Object> result = billingUnavailable(action, pid);\n            if (billingLibraryPresent() && token.isEmpty()) {\n                result.put("خطأ", "مفيش عملية شراء مسجلة للمنتج "\n                        + pid + " عشان تتقر/تستهلك");\n            }\n            deliver(fn, result);\n            return result;\n        }\n        try {\n            String base = "com.android.billingclient.api.";\n            Class<?> paramsClass = Class.forName(base\n                    + (consume ? "ConsumeParams"\n                               : "AcknowledgePurchaseParams"));\n            Object builder = callStatic(paramsClass, "newBuilder");\n            builder = call(builder, "setPurchaseToken", token);\n            Object params = call(builder, "build");\n            Class<?> listenerClass = Class.forName(base + (consume\n                    ? "ConsumeResponseListener"\n                    : "AcknowledgePurchaseResponseListener"));\n            Object listener = Proxy.newProxyInstance(\n                    SahlWave11Android.class.getClassLoader(),\n                    new Class<?>[]{listenerClass},\n                    new InvocationHandler() {\n                        @Override public Object invoke(Object proxy,\n                                Method method, Object[] args) {\n                            if (method.getName().startsWith("on")) {\n                                int code = billingResultCode(\n                                        args != null && args.length > 0\n                                                ? args[0] : null);\n                                if (code == 0) {\n                                    updatePurchaseRecord(pid,\n                                            consume ? "consumed"\n                                                    : null,\n                                            true, consume, null);\n                                }\n                                deliver(fn, map(\n                                        "ناجح", code == 0,\n                                        "ok", code == 0,\n                                        "action", action,\n                                        "معرف", pid, "id", pid,\n                                        "كود", (long) code));\n                            }\n                            return null;\n                        }\n                    });\n            call(billingClient, consume ? "consumeAsync"\n                    : "acknowledgePurchase", params, listener);\n            return map("ناجح", false, "ok", false, "action", action,\n                    "حالة", "جار", "state", "pending_callback");\n        } catch (Throwable e) {\n            Map<String, Object> result = billingUnavailable(action, pid);\n            result.put("خطأ", "جسر Play Billing فشل: " + e.getMessage());\n            deliver(fn, result);\n            return result;\n        }\n    }\n\n    private static void updatePurchaseRecord(String pid, String state,\n            boolean acknowledged, boolean consumed, String token) {\n        Context c = context();\n        if (c == null) return;\n        synchronized (WORK_LOCK) {\n            Map<String, Object> purchases = loadPurchases(c);\n            Map<String, Object> record = opts(purchases.get(pid));\n            if (state != null) record.put("state", state);\n            if (acknowledged) record.put("acknowledged", true);\n            if (consumed) {\n                record.put("consumed", true);\n                record.put("acknowledged", true);\n            }\n            if (token != null && !token.isEmpty()) {\n                record.put("token", token);\n            }\n            record.put("updated_at", System.currentTimeMillis());\n            purchases.put(pid, record);\n            saveBilling(c, "purchases", purchases);\n        }\n    }\n\n    // -- انعكاس مكتبة Play Billing --\n    private static Object callStatic(Class<?> cls, String name,\n            Object... args) throws Exception {\n        Method m = findMethod(cls, name, args);\n        return m.invoke(null, args);\n    }\n\n    private static Object call(Object target, String name,\n            Object... args) throws Exception {\n        Method m = findMethod(target.getClass(), name, args);\n        return m.invoke(target, args);\n    }\n\n    private static Method findMethod(Class<?> cls, String name,\n            Object[] args) throws Exception {\n        for (Method m : cls.getMethods()) {\n            if (!m.getName().equals(name)\n                    || m.getParameterCount() != args.length) continue;\n            Class<?>[] types = m.getParameterTypes();\n            boolean ok = true;\n            for (int i = 0; i < args.length; i++) {\n                if (args[i] != null\n                        && !wrap(types[i]).isAssignableFrom(\n                                args[i].getClass())) {\n                    ok = false;\n                    break;\n                }\n            }\n            if (ok) return m;\n        }\n        throw new NoSuchMethodException(cls.getName() + "." + name);\n    }\n\n    private static Class<?> wrap(Class<?> type) {\n        if (!type.isPrimitive()) return type;\n        if (type == boolean.class) return Boolean.class;\n        if (type == int.class) return Integer.class;\n        if (type == long.class) return Long.class;\n        if (type == double.class) return Double.class;\n        if (type == float.class) return Float.class;\n        return type;\n    }\n\n    private static int billingResultCode(Object result) {\n        if (result == null) return -1;\n        try {\n            Object code = call(result, "getResponseCode");\n            return code instanceof Number\n                    ? ((Number) code).intValue() : -1;\n        } catch (Throwable e) {\n            return -1;\n        }\n    }\n\n    private static void connectBilling(final Context c,\n            final Runnable afterConnect) {\n        if (c == null || !billingLibraryPresent()) return;\n        try {\n            if (billingClient != null && billingConnected) {\n                queryProductDetails(c);\n                queryPurchases(c);\n                if (afterConnect != null) afterConnect.run();\n                return;\n            }\n            String base = "com.android.billingclient.api.";\n            Class<?> clientClass = Class.forName(base + "BillingClient");\n            Class<?> listenerClass = Class.forName(\n                    base + "PurchasesUpdatedListener");\n            Object purchasesListener = Proxy.newProxyInstance(\n                    SahlWave11Android.class.getClassLoader(),\n                    new Class<?>[]{listenerClass},\n                    new InvocationHandler() {\n                        @Override public Object invoke(Object proxy,\n                                Method method, Object[] args) {\n                            if (method.getName()\n                                    .equals("onPurchasesUpdated")\n                                    && args != null && args.length > 1) {\n                                int code = billingResultCode(args[0]);\n                                if (code == 0 && args[1] instanceof List) {\n                                    for (Object purchase\n                                            : (List<?>) args[1]) {\n                                        recordPurchase(purchase);\n                                    }\n                                }\n                                Object fn = pendingPurchaseCallback;\n                                String pid = pendingPurchaseId;\n                                pendingPurchaseCallback = null;\n                                pendingPurchaseId = null;\n                                if (fn != null && pid != null) {\n                                    Map<String, Object> state =\n                                            opts(purchaseState(pid));\n                                    state.put("ناجح", code == 0);\n                                    state.put("ok", code == 0);\n                                    state.put("كود", (long) code);\n                                    deliver(fn, state);\n                                }\n                            }\n                            return null;\n                        }\n                    });\n            Object builder = callStatic(clientClass, "newBuilder", c);\n            builder = call(builder, "setListener", purchasesListener);\n            try {\n                builder = call(builder, "enablePendingPurchases");\n            } catch (Throwable noArgRemoved) {\n                // مكتبة 7+: PendingPurchasesParams صريح\n                Class<?> paramsClass = Class.forName(\n                        base + "PendingPurchasesParams");\n                Object paramsBuilder = callStatic(paramsClass,\n                        "newBuilder");\n                try {\n                    paramsBuilder = call(paramsBuilder,\n                            "enableOneTimeProducts");\n                } catch (Throwable ignored) {}\n                try {\n                    paramsBuilder = call(paramsBuilder,\n                            "enablePrepaidPlans");\n                } catch (Throwable ignored) {}\n                builder = call(builder, "enablePendingPurchases",\n                        call(paramsBuilder, "build"));\n            }\n            billingClient = call(builder, "build");\n            Class<?> stateListenerClass = Class.forName(\n                    base + "BillingClientStateListener");\n            Object stateListener = Proxy.newProxyInstance(\n                    SahlWave11Android.class.getClassLoader(),\n                    new Class<?>[]{stateListenerClass},\n                    new InvocationHandler() {\n                        @Override public Object invoke(Object proxy,\n                                Method method, Object[] args) {\n                            if (method.getName()\n                                    .equals("onBillingSetupFinished")) {\n                                int code = billingResultCode(\n                                        args != null && args.length > 0\n                                                ? args[0] : null);\n                                billingConnected = code == 0;\n                                if (billingConnected) {\n                                    queryProductDetails(c);\n                                    queryPurchases(c);\n                                    if (afterConnect != null) {\n                                        // إمهال قصير لوصول تفاصيل\n                                        // المنتج قبل إطلاق الشراء\n                                        new Handler(Looper.getMainLooper())\n                                                .postDelayed(afterConnect,\n                                                        800);\n                                    }\n                                }\n                            } else if (method.getName().equals(\n                                    "onBillingServiceDisconnected")) {\n                                billingConnected = false;\n                            }\n                            return null;\n                        }\n                    });\n            call(billingClient, "startConnection", stateListener);\n        } catch (Throwable e) {\n            billingConnected = false;\n        }\n    }\n\n    private static void queryProductDetails(final Context c) {\n        try {\n            String base = "com.android.billingclient.api.";\n            Map<String, Object> catalog = loadCatalog(c);\n            if (catalog.isEmpty() || billingClient == null) return;\n            Class<?> productClass = Class.forName(\n                    base + "QueryProductDetailsParams$Product");\n            List<Object> products = new ArrayList<>();\n            for (Map.Entry<String, Object> e : catalog.entrySet()) {\n                Map<String, Object> entry = opts(e.getValue());\n                Object b = callStatic(productClass, "newBuilder");\n                b = call(b, "setProductId", e.getKey());\n                b = call(b, "setProductType",\n                        str(entry.get("type")).isEmpty()\n                                ? "inapp" : str(entry.get("type")));\n                products.add(call(b, "build"));\n            }\n            Class<?> paramsClass = Class.forName(\n                    base + "QueryProductDetailsParams");\n            Object paramsBuilder = callStatic(paramsClass, "newBuilder");\n            paramsBuilder = call(paramsBuilder, "setProductList",\n                    products);\n            Object params = call(paramsBuilder, "build");\n            Class<?> listenerClass = Class.forName(\n                    base + "ProductDetailsResponseListener");\n            Object listener = Proxy.newProxyInstance(\n                    SahlWave11Android.class.getClassLoader(),\n                    new Class<?>[]{listenerClass},\n                    new InvocationHandler() {\n                        @Override public Object invoke(Object proxy,\n                                Method method, Object[] args) {\n                            if (method.getName().startsWith("on")\n                                    && args != null && args.length > 1) {\n                                Object details = args[1];\n                                if (!(details instanceof List)) {\n                                    try {\n                                        details = call(details,\n                                                "getProductDetailsList");\n                                    } catch (Throwable ignored) {}\n                                }\n                                if (details instanceof List) {\n                                    for (Object pd : (List<?>) details) {\n                                        cacheProductDetails(pd);\n                                    }\n                                }\n                            }\n                            return null;\n                        }\n                    });\n            call(billingClient, "queryProductDetailsAsync", params,\n                    listener);\n        } catch (Throwable ignored) {}\n    }\n\n    private static void cacheProductDetails(Object details) {\n        try {\n            String pid = str(call(details, "getProductId"));\n            productDetailsCache.put(pid, details);\n            String price = "";\n            try {\n                Object offer = call(details,\n                        "getOneTimePurchaseOfferDetails");\n                if (offer != null) {\n                    price = str(call(offer, "getFormattedPrice"));\n                }\n            } catch (Throwable ignored) {}\n            if (price.isEmpty()) {\n                try {\n                    Object offers = call(details,\n                            "getSubscriptionOfferDetails");\n                    if (offers instanceof List\n                            && !((List<?>) offers).isEmpty()) {\n                        Object phases = call(((List<?>) offers).get(0),\n                                "getPricingPhases");\n                        Object phaseList = call(phases,\n                                "getPricingPhaseList");\n                        if (phaseList instanceof List\n                                && !((List<?>) phaseList).isEmpty()) {\n                            price = str(call(\n                                    ((List<?>) phaseList).get(0),\n                                    "getFormattedPrice"));\n                        }\n                    }\n                } catch (Throwable ignored) {}\n            }\n            if (!price.isEmpty()) productPriceCache.put(pid, price);\n        } catch (Throwable ignored) {}\n    }\n\n    private static void queryPurchases(final Context c) {\n        if (billingClient == null) return;\n        for (final String type : new String[]{"inapp", "subs"}) {\n            try {\n                String base = "com.android.billingclient.api.";\n                Class<?> paramsClass = Class.forName(\n                        base + "QueryPurchasesParams");\n                Object b = callStatic(paramsClass, "newBuilder");\n                b = call(b, "setProductType", type);\n                Object params = call(b, "build");\n                Class<?> listenerClass = Class.forName(\n                        base + "PurchasesResponseListener");\n                Object listener = Proxy.newProxyInstance(\n                        SahlWave11Android.class.getClassLoader(),\n                        new Class<?>[]{listenerClass},\n                        new InvocationHandler() {\n                            @Override public Object invoke(Object proxy,\n                                    Method method, Object[] args) {\n                                if (method.getName().startsWith("on")\n                                        && args != null\n                                        && args.length > 1\n                                        && args[1] instanceof List) {\n                                    for (Object purchase\n                                            : (List<?>) args[1]) {\n                                        recordPurchase(purchase);\n                                    }\n                                }\n                                return null;\n                            }\n                        });\n                call(billingClient, "queryPurchasesAsync", params,\n                        listener);\n            } catch (Throwable ignored) {}\n        }\n    }\n\n    private static void recordPurchase(Object purchase) {\n        try {\n            Object products = call(purchase, "getProducts");\n            int stateCode = ((Number) call(purchase,\n                    "getPurchaseState")).intValue();\n            String state = stateCode == 1 ? "purchased"\n                    : stateCode == 2 ? "pending" : "canceled";\n            boolean ack = Boolean.TRUE.equals(\n                    call(purchase, "isAcknowledged"));\n            String token = str(call(purchase, "getPurchaseToken"));\n            if (products instanceof List) {\n                for (Object pid : (List<?>) products) {\n                    updatePurchaseRecord(str(pid), state, ack, false,\n                            token);\n                }\n            }\n        } catch (Throwable ignored) {}\n    }\n\n    private static void launchPurchase(String pid) {\n        Activity act = activity();\n        Object details = productDetailsCache.get(pid);\n        if (act == null || billingClient == null || details == null) {\n            Object fn = pendingPurchaseCallback;\n            pendingPurchaseCallback = null;\n            pendingPurchaseId = null;\n            Map<String, Object> result =\n                    billingUnavailable("purchase", pid);\n            result.put("خطأ", "تفاصيل المنتج " + pid + " ماوصلتش من "\n                    + "Play — اتأكد إن المنتج معرف في Play Console "\n                    + "والتطبيق موقع منشور ولو على مسار اختبار، "\n                    + "وحاول تاني");\n            deliver(fn, result);\n            return;\n        }\n        try {\n            String base = "com.android.billingclient.api.";\n            Class<?> pdpClass = Class.forName(\n                    base + "BillingFlowParams$ProductDetailsParams");\n            Object pdpBuilder = callStatic(pdpClass, "newBuilder");\n            pdpBuilder = call(pdpBuilder, "setProductDetails", details);\n            // اشتراك: عرض (offer token) إجباري في مكتبة 5+\n            try {\n                Object offers = call(details,\n                        "getSubscriptionOfferDetails");\n                if (offers instanceof List\n                        && !((List<?>) offers).isEmpty()) {\n                    String offerToken = str(call(\n                            ((List<?>) offers).get(0), "getOfferToken"));\n                    if (!offerToken.isEmpty()) {\n                        pdpBuilder = call(pdpBuilder, "setOfferToken",\n                                offerToken);\n                    }\n                }\n            } catch (Throwable ignored) {}\n            List<Object> pdpList = new ArrayList<>();\n            pdpList.add(call(pdpBuilder, "build"));\n            Class<?> flowClass = Class.forName(base + "BillingFlowParams");\n            Object flowBuilder = callStatic(flowClass, "newBuilder");\n            flowBuilder = call(flowBuilder, "setProductDetailsParamsList",\n                    pdpList);\n            Object flow = call(flowBuilder, "build");\n            Object result = call(billingClient, "launchBillingFlow",\n                    act, flow);\n            int code = billingResultCode(result);\n            if (code != 0) {\n                Object fn = pendingPurchaseCallback;\n                pendingPurchaseCallback = null;\n                pendingPurchaseId = null;\n                Map<String, Object> error =\n                        billingUnavailable("purchase", pid);\n                error.put("كود", (long) code);\n                error.put("خطأ", "Play رفض بدء الشراء (كود " + code\n                        + ") — منتج/حساب/نشر التطبيق");\n                deliver(fn, error);\n            }\n            // النجاح/الإلغاء بيوصلوا من PurchasesUpdatedListener\n        } catch (Throwable e) {\n            Object fn = pendingPurchaseCallback;\n            pendingPurchaseCallback = null;\n            pendingPurchaseId = null;\n            Map<String, Object> error =\n                    billingUnavailable("purchase", pid);\n            error.put("خطأ", "جسر Play Billing فشل: " + e.getMessage());\n            deliver(fn, error);\n        }\n    }\n\n    // ================= ترميز protobuf-lite + نداء ثنائي =================\n    private static final class ProtoField {\n        String name;\n        int number;\n        String type;\n        boolean repeated;\n    }\n\n    private static String canonicalType(String raw) {\n        if (raw.equals("عدد") || raw.equals("varint")\n                || raw.equals("uint32") || raw.equals("uint64")) {\n            return "varint";\n        }\n        if (raw.equals("رقم_صحيح") || raw.equals("int32")\n                || raw.equals("int64")) return "int64";\n        if (raw.equals("متعرج") || raw.equals("sint32")\n                || raw.equals("sint64") || raw.equals("zigzag")) {\n            return "sint64";\n        }\n        if (raw.equals("منطقي") || raw.equals("bool")) return "bool";\n        if (raw.equals("نص") || raw.equals("string")) return "string";\n        if (raw.equals("بايتات") || raw.equals("bytes")) return "bytes";\n        if (raw.equals("عشري32") || raw.equals("float")) return "float";\n        if (raw.equals("عشري64") || raw.equals("double")) return "double";\n        if (raw.equals("ثابت32") || raw.equals("fixed32")) {\n            return "fixed32";\n        }\n        if (raw.equals("ثابت64") || raw.equals("fixed64")) {\n            return "fixed64";\n        }\n        return null;\n    }\n\n    private static int wireType(String type) {\n        if (type.equals("fixed64") || type.equals("double")) return 1;\n        if (type.equals("string") || type.equals("bytes")) return 2;\n        if (type.equals("fixed32") || type.equals("float")) return 5;\n        return 0;\n    }\n\n    private static boolean packable(String type) {\n        return !type.equals("string") && !type.equals("bytes");\n    }\n\n    private static List<ProtoField> parseSchema(Object schemaObj) {\n        Map<String, Object> schema = opts(schemaObj);\n        if (schema.isEmpty()) {\n            throw new RuntimeException(\n                    "مخطط الرسالة الثنائية لازم قاموس مش فاضي: "\n                    + "{\\"الاسم\\": [1, \\"نص\\"]}");\n        }\n        List<ProtoField> fields = new ArrayList<>();\n        Map<Integer, String> seen = new LinkedHashMap<>();\n        for (Map.Entry<String, Object> e : schema.entrySet()) {\n            List<Object> spec = listOf(e.getValue());\n            if (spec.size() < 2 || spec.size() > 3) {\n                throw new RuntimeException(\n                        "حقل «" + e.getKey() + "» في المخطط لازم "\n                        + "[رقم_حقل، نوع] أو [رقم_حقل، نوع، \\"مكرر\\"]");\n            }\n            ProtoField field = new ProtoField();\n            field.name = e.getKey();\n            field.number = (int) num(spec.get(0), -1);\n            if (field.number < 1 || field.number > 536870911) {\n                throw new RuntimeException(\n                        "حقل «" + field.name + "»: رقم الحقل من 1 لـ "\n                        + "536870911");\n            }\n            if (field.number >= 19000 && field.number <= 19999) {\n                throw new RuntimeException(\n                        "حقل «" + field.name + "»: أرقام 19000..19999 "\n                        + "محجوزة في protobuf نفسه وممنوعة");\n            }\n            if (seen.containsKey(field.number)) {\n                throw new RuntimeException(\n                        "رقم الحقل " + field.number + " مستخدم مرتين");\n            }\n            seen.put(field.number, field.name);\n            String rawType = str(spec.get(1));\n            field.repeated = spec.size() > 2\n                    && (str(spec.get(2)).equals("مكرر")\n                        || str(spec.get(2)).equals("repeated"));\n            if (rawType.endsWith("[]")) {\n                field.repeated = true;\n                rawType = rawType.substring(0, rawType.length() - 2);\n            }\n            field.type = canonicalType(rawType);\n            if (field.type == null) {\n                throw new RuntimeException(\n                        "حقل «" + field.name + "»: نوع مش معروف «"\n                        + rawType + "»");\n            }\n            fields.add(field);\n        }\n        Collections.sort(fields, new Comparator<ProtoField>() {\n            @Override public int compare(ProtoField a, ProtoField b) {\n                return Integer.compare(a.number, b.number);\n            }\n        });\n        return fields;\n    }\n\n    private static void writeVarint(ByteArrayOutputStream out,\n            long value) {\n        long v = value;\n        while (true) {\n            int b = (int) (v & 0x7F);\n            v >>>= 7;\n            if (v == 0) {\n                out.write(b);\n                return;\n            }\n            out.write(b | 0x80);\n        }\n    }\n\n    private static byte[] encodeScalar(String type, Object value) {\n        ByteArrayOutputStream out = new ByteArrayOutputStream();\n        if (type.equals("varint") || type.equals("int64")) {\n            writeVarint(out, (long) num(value, 0));\n        } else if (type.equals("sint64")) {\n            long v = (long) num(value, 0);\n            writeVarint(out, (v << 1) ^ (v >> 63));\n        } else if (type.equals("bool")) {\n            writeVarint(out, bool(value, false) ? 1 : 0);\n        } else if (type.equals("string")) {\n            byte[] raw = str(value).getBytes(StandardCharsets.UTF_8);\n            out.write(raw, 0, raw.length);\n        } else if (type.equals("bytes")) {\n            byte[] raw = value instanceof byte[] ? (byte[]) value\n                    : Base64.getDecoder().decode(str(value));\n            out.write(raw, 0, raw.length);\n        } else if (type.equals("float")) {\n            byte[] raw = ByteBuffer.allocate(4)\n                    .order(ByteOrder.LITTLE_ENDIAN)\n                    .putFloat((float) num(value, 0)).array();\n            out.write(raw, 0, 4);\n        } else if (type.equals("double")) {\n            byte[] raw = ByteBuffer.allocate(8)\n                    .order(ByteOrder.LITTLE_ENDIAN)\n                    .putDouble(num(value, 0)).array();\n            out.write(raw, 0, 8);\n        } else if (type.equals("fixed32")) {\n            byte[] raw = ByteBuffer.allocate(4)\n                    .order(ByteOrder.LITTLE_ENDIAN)\n                    .putInt((int) num(value, 0)).array();\n            out.write(raw, 0, 4);\n        } else if (type.equals("fixed64")) {\n            byte[] raw = ByteBuffer.allocate(8)\n                    .order(ByteOrder.LITTLE_ENDIAN)\n                    .putLong((long) num(value, 0)).array();\n            out.write(raw, 0, 8);\n        }\n        return out.toByteArray();\n    }\n\n    private static boolean isDefault(String type, Object value) {\n        if (value == null) return true;\n        if (type.equals("bool")) return !bool(value, false);\n        if (type.equals("string") || type.equals("bytes")) {\n            return str(value).isEmpty();\n        }\n        return num(value, 0) == 0;\n    }\n\n    static byte[] protoEncodeBytes(Object schemaObj, Object valuesObj) {\n        List<ProtoField> fields = parseSchema(schemaObj);\n        Map<String, Object> values = opts(valuesObj);\n        for (String key : values.keySet()) {\n            boolean known = false;\n            for (ProtoField f : fields) {\n                if (f.name.equals(key)) known = true;\n            }\n            if (!known) {\n                throw new RuntimeException(\n                        "قيمة مش في مخطط الرسالة: " + key);\n            }\n        }\n        ByteArrayOutputStream out = new ByteArrayOutputStream();\n        for (ProtoField field : fields) {\n            Object value = values.get(field.name);\n            if (value == null) continue;\n            if (field.repeated) {\n                List<Object> items = listOf(value);\n                if (items.isEmpty()) continue;\n                if (packable(field.type)) {\n                    ByteArrayOutputStream packed =\n                            new ByteArrayOutputStream();\n                    for (Object item : items) {\n                        byte[] raw = encodeScalar(field.type, item);\n                        packed.write(raw, 0, raw.length);\n                    }\n                    writeVarint(out, ((long) field.number << 3) | 2);\n                    writeVarint(out, packed.size());\n                    byte[] raw = packed.toByteArray();\n                    out.write(raw, 0, raw.length);\n                } else {\n                    for (Object item : items) {\n                        byte[] raw = encodeScalar(field.type, item);\n                        writeVarint(out,\n                                ((long) field.number << 3) | 2);\n                        writeVarint(out, raw.length);\n                        out.write(raw, 0, raw.length);\n                    }\n                }\n                continue;\n            }\n            if (isDefault(field.type, value)) continue;\n            byte[] raw = encodeScalar(field.type, value);\n            int wire = wireType(field.type);\n            writeVarint(out, ((long) field.number << 3) | wire);\n            if (wire == 2) writeVarint(out, raw.length);\n            out.write(raw, 0, raw.length);\n        }\n        return out.toByteArray();\n    }\n\n    private static final class Cursor {\n        byte[] data;\n        int pos;\n        long readVarint() {\n            long result = 0;\n            int shift = 0;\n            while (true) {\n                if (pos >= data.length) {\n                    throw new RuntimeException(\n                            "رسالة ثنائية مقطوعة: varint مش كامل");\n                }\n                int b = data[pos++] & 0xFF;\n                result |= (long) (b & 0x7F) << shift;\n                if ((b & 0x80) == 0) return result;\n                shift += 7;\n                if (shift >= 70) {\n                    throw new RuntimeException(\n                            "رسالة ثنائية فاسدة: varint أطول من 64 بت");\n                }\n            }\n        }\n    }\n\n    private static Object decodeScalar(String type, Cursor cursor,\n            int wire) {\n        if (wire == 0) {\n            long raw = cursor.readVarint();\n            if (type.equals("sint64")) return (raw >>> 1) ^ -(raw & 1);\n            if (type.equals("bool")) return raw != 0;\n            return raw;\n        }\n        if (wire == 1) {\n            if (cursor.pos + 8 > cursor.data.length) {\n                throw new RuntimeException("رسالة ثنائية مقطوعة (64 بت)");\n            }\n            ByteBuffer buf = ByteBuffer.wrap(cursor.data, cursor.pos, 8)\n                    .order(ByteOrder.LITTLE_ENDIAN);\n            cursor.pos += 8;\n            return type.equals("double") ? (Object) buf.getDouble()\n                    : (Object) buf.getLong();\n        }\n        if (wire == 5) {\n            if (cursor.pos + 4 > cursor.data.length) {\n                throw new RuntimeException("رسالة ثنائية مقطوعة (32 بت)");\n            }\n            ByteBuffer buf = ByteBuffer.wrap(cursor.data, cursor.pos, 4)\n                    .order(ByteOrder.LITTLE_ENDIAN);\n            cursor.pos += 4;\n            return type.equals("float")\n                    ? (Object) (double) buf.getFloat()\n                    : (Object) (long) (buf.getInt() & 0xFFFFFFFFL);\n        }\n        throw new RuntimeException(\n                "نوع سلك مش مدعوم في protobuf-lite: " + wire);\n    }\n\n    private static void skipField(Cursor cursor, int wire) {\n        if (wire == 0) {\n            cursor.readVarint();\n        } else if (wire == 1) {\n            if (cursor.pos + 8 > cursor.data.length) {\n                throw new RuntimeException("رسالة ثنائية مقطوعة");\n            }\n            cursor.pos += 8;\n        } else if (wire == 5) {\n            if (cursor.pos + 4 > cursor.data.length) {\n                throw new RuntimeException("رسالة ثنائية مقطوعة");\n            }\n            cursor.pos += 4;\n        } else if (wire == 2) {\n            long length = cursor.readVarint();\n            if (cursor.pos + length > cursor.data.length) {\n                throw new RuntimeException(\n                        "رسالة ثنائية مقطوعة (طول معلن أكبر من البيانات)");\n            }\n            cursor.pos += (int) length;\n        } else {\n            throw new RuntimeException(\n                    "نوع سلك مش مدعوم في protobuf-lite: " + wire);\n        }\n    }\n\n    static Map<String, Object> protoDecodeBytes(Object schemaObj,\n            byte[] data) {\n        List<ProtoField> fields = parseSchema(schemaObj);\n        Map<Integer, ProtoField> byNumber = new LinkedHashMap<>();\n        Map<String, Object> result = new LinkedHashMap<>();\n        for (ProtoField field : fields) {\n            byNumber.put(field.number, field);\n            if (field.repeated) {\n                result.put(field.name, new ArrayList<Object>());\n            } else if (field.type.equals("bool")) {\n                result.put(field.name, false);\n            } else if (field.type.equals("string")\n                    || field.type.equals("bytes")) {\n                result.put(field.name, "");\n            } else if (field.type.equals("float")\n                    || field.type.equals("double")) {\n                result.put(field.name, 0.0);\n            } else {\n                result.put(field.name, 0L);\n            }\n        }\n        List<Object> unknown = new ArrayList<>();\n        Cursor cursor = new Cursor();\n        cursor.data = data;\n        while (cursor.pos < data.length) {\n            long tag = cursor.readVarint();\n            int number = (int) (tag >>> 3);\n            int wire = (int) (tag & 7);\n            if (number == 0) {\n                throw new RuntimeException(\n                        "رسالة ثنائية فاسدة: رقم حقل صفر");\n            }\n            ProtoField field = byNumber.get(number);\n            if (field == null) {\n                int start = cursor.pos;\n                skipField(cursor, wire);\n                byte[] chunk = new byte[cursor.pos - start];\n                System.arraycopy(data, start, chunk, 0, chunk.length);\n                unknown.add(map("حقل", (long) number, "سلك", (long) wire,\n                        "field", (long) number, "wire", (long) wire,\n                        "بيانات", Base64.getEncoder()\n                                .encodeToString(chunk)));\n                continue;\n            }\n            int expected = wireType(field.type);\n            if (field.repeated && packable(field.type) && wire == 2) {\n                long length = cursor.readVarint();\n                int end = cursor.pos + (int) length;\n                if (end > data.length) {\n                    throw new RuntimeException(\n                            "رسالة ثنائية مقطوعة (packed)");\n                }\n                List<Object> items = listOf(result.get(field.name));\n                while (cursor.pos < end) {\n                    items.add(decodeScalar(field.type, cursor, expected));\n                }\n                result.put(field.name, items);\n                continue;\n            }\n            if (wire != expected) {\n                throw new RuntimeException(\n                        "حقل «" + field.name + "» نوع سلكه " + wire\n                        + " والمخطط مستني " + expected\n                        + " — المخطط والمرسل مش متفقين");\n            }\n            Object value;\n            if (wire == 2) {\n                long length = cursor.readVarint();\n                if (cursor.pos + length > data.length) {\n                    throw new RuntimeException(\n                            "حقل «" + field.name + "» مقطوع");\n                }\n                byte[] chunk = new byte[(int) length];\n                System.arraycopy(data, cursor.pos, chunk, 0,\n                        (int) length);\n                cursor.pos += (int) length;\n                value = field.type.equals("string")\n                        ? new String(chunk, StandardCharsets.UTF_8)\n                        : Base64.getEncoder().encodeToString(chunk);\n            } else {\n                value = decodeScalar(field.type, cursor, wire);\n            }\n            if (field.repeated) {\n                List<Object> items = listOf(result.get(field.name));\n                items.add(value);\n                result.put(field.name, items);\n            } else {\n                result.put(field.name, value);\n            }\n        }\n        if (!unknown.isEmpty()) {\n            result.put("_مجهول", unknown);\n            result.put("_unknown", unknown);\n        }\n        return result;\n    }\n\n    /** رمز_رسالة_ثنائية(مخطط، قيم) -> base64 */\n    public static Object protoEncode(Object... a) {\n        return Base64.getEncoder().encodeToString(\n                protoEncodeBytes(a[0], a[1]));\n    }\n\n    /** فك_رسالة_ثنائية(مخطط، base64) -> قاموس */\n    public static Object protoDecode(Object... a) {\n        return protoDecodeBytes(a[0],\n                Base64.getDecoder().decode(str(a[1])));\n    }\n\n    private static void checkMethod(String method) {\n        if (method == null || !method.matches(\n                "\\\\p{L}[\\\\p{L}\\\\p{N}_]*(/\\\\p{L}[\\\\p{L}\\\\p{N}_]*)*")) {\n            throw new RuntimeException(\n                    "اسم طريقة النداء الثنائي لازم زي «حاسبة/اجمع» "\n                    + "(حروف عربية أو إنجليزية وشرطة مائلة)، جاله "\n                    + method);\n        }\n    }\n\n    private static Map<String, Object> rpcRequestSchema() {\n        Map<String, Object> schema = new LinkedHashMap<>();\n        schema.put("طريقة", listOf(new Object[]{1L, "نص"}));\n        schema.put("معرف", listOf(new Object[]{2L, "عدد"}));\n        schema.put("حمولة", listOf(new Object[]{3L, "بايتات"}));\n        schema.put("وصفي", listOf(new Object[]{4L, "نص", "مكرر"}));\n        return schema;\n    }\n\n    private static Map<String, Object> rpcResponseSchema() {\n        Map<String, Object> schema = new LinkedHashMap<>();\n        schema.put("حالة", listOf(new Object[]{1L, "عدد"}));\n        schema.put("حمولة", listOf(new Object[]{2L, "بايتات"}));\n        schema.put("خطأ", listOf(new Object[]{3L, "نص"}));\n        schema.put("معرف", listOf(new Object[]{4L, "عدد"}));\n        return schema;\n    }\n\n    private static List<Object> listOf(Object[] items) {\n        List<Object> out = new ArrayList<>();\n        Collections.addAll(out, items);\n        return out;\n    }\n\n    private static volatile long rpcCounter = 0;\n\n    static Map<String, Object> doBinaryRpc(String url, String method,\n            Object requestSchema, Object requestValues,\n            Object responseSchema, Object optionsObj) throws Exception {\n        checkHttpUrl(url);\n        checkMethod(method);\n        Map<String, Object> options = opts(optionsObj);\n        double timeout = num(opt(options, "مهلة", "timeout"), 15);\n        byte[] payload = protoEncodeBytes(requestSchema,\n                requestValues == null\n                        ? new LinkedHashMap<String, Object>()\n                        : requestValues);\n        long requestId = ++rpcCounter;\n        List<Object> metadata = new ArrayList<>();\n        for (Map.Entry<String, Object> e\n                : opts(opt(options, "وصفي", "metadata")).entrySet()) {\n            metadata.add(e.getKey() + "=" + str(e.getValue()));\n        }\n        byte[] body = protoEncodeBytes(rpcRequestSchema(), map(\n                "طريقة", method, "معرف", requestId,\n                "حمولة", Base64.getEncoder().encodeToString(payload),\n                "وصفي", metadata));\n        HttpURLConnection conn = (HttpURLConnection)\n                new URL(url).openConnection();\n        conn.setRequestMethod("POST");\n        conn.setConnectTimeout((int) (timeout * 1000));\n        conn.setReadTimeout((int) (timeout * 1000));\n        conn.setDoOutput(true);\n        conn.setRequestProperty("Content-Type", RPC_CONTENT_TYPE);\n        conn.setRequestProperty("Accept", RPC_CONTENT_TYPE);\n        for (Map.Entry<String, Object> e\n                : opts(opt(options, "ترويسات", "headers")).entrySet()) {\n            conn.setRequestProperty(e.getKey(), str(e.getValue()));\n        }\n        try (OutputStream os = conn.getOutputStream()) {\n            os.write(body);\n        }\n        int code = conn.getResponseCode();\n        InputStream in = code >= 400 ? conn.getErrorStream()\n                : conn.getInputStream();\n        ByteArrayOutputStream raw = new ByteArrayOutputStream();\n        if (in != null) {\n            byte[] buf = new byte[8192];\n            int read;\n            while ((read = in.read(buf)) >= 0) {\n                raw.write(buf, 0, read);\n                if (raw.size() > 4 * 1024 * 1024) {\n                    throw new RuntimeException(\n                            "رد النداء الثنائي أكبر من الحد المسموح");\n                }\n            }\n            in.close();\n        }\n        String contentType = conn.getContentType();\n        conn.disconnect();\n        Map<String, Object> envelope;\n        try {\n            envelope = protoDecodeBytes(rpcResponseSchema(),\n                    raw.toByteArray());\n        } catch (Throwable e) {\n            throw new RuntimeException(\n                    "النداء الثنائي «" + method + "» فشل: HTTP " + code\n                    + " ورد مش ظرف SBRPC (" + contentType + ")");\n        }\n        long status = (long) num(envelope.get("حالة"), -1);\n        if (code >= 400 || status != 0) {\n            throw new RuntimeException(\n                    "النداء الثنائي «" + method + "» رجع خطأ من "\n                    + "الخادم: " + str(envelope.get("خطأ")));\n        }\n        long responseId = (long) num(envelope.get("معرف"), 0);\n        if (responseId != 0 && responseId != requestId) {\n            throw new RuntimeException(\n                    "رد النداء الثنائي معرفه مش مطابق للطلب");\n        }\n        byte[] responsePayload = Base64.getDecoder().decode(\n                str(envelope.get("حمولة")));\n        return protoDecodeBytes(responseSchema, responsePayload);\n    }\n\n    /** نداء_ثنائي(رابط، طريقة، مخطط_طلب، طلب، مخطط_رد، خيارات?)\n     *  SBRPC فوق HTTP — مش gRPC. بيشتغل على خيط خلفي وبيستنى. */\n    public static Object binaryRpc(final Object... a) {\n        final Object[] holder = new Object[1];\n        final Throwable[] failure = new Throwable[1];\n        Thread worker = new Thread(new Runnable() {\n            @Override public void run() {\n                try {\n                    holder[0] = doBinaryRpc(str(a[0]), str(a[1]), a[2],\n                            a[3], a[4], a.length > 5 ? a[5] : null);\n                } catch (Throwable e) {\n                    failure[0] = e;\n                }\n            }\n        }, "sahl-binary-rpc");\n        worker.start();\n        try { worker.join(70_000); }\n        catch (InterruptedException e) {\n            Thread.currentThread().interrupt();\n        }\n        if (failure[0] != null) {\n            throw new RuntimeException(\n                    String.valueOf(failure[0].getMessage()));\n        }\n        if (holder[0] == null) {\n            throw new RuntimeException(\n                    "النداء الثنائي ماخلصش في المهلة");\n        }\n        return holder[0];\n    }\n}\n'


def runtime_java_source():
    """مصدر SahlWave11Android.java المولد — نسخة runtime/ مطابقة."""
    return JAVA_SOURCE


def write_runtime_java(path):
    """يكتب مصدر الـruntime في مسار (لأدوات البناء/التكامل)."""
    parent = os.path.dirname(os.path.abspath(str(path)))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(JAVA_SOURCE)
    return str(path)
