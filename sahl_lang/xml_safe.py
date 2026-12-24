"""تحليل XML آمن لملفات جاية من بره (POM تبعيات، مانيفست AAR).

ElementTree بيوسع كيانات DTD الداخلية (billion laughs) حتى لو
مش بيجيب كيانات خارجية، فأي XML من مستودع/حزمة لازم يعدي من
هنا: DOCTYPE/ENTITY مرفوضين صراحة (زي حلل_xml في المكتبة)
وحد حجم قبل التحليل. المانيفست/POM الشرعيين مش محتاجين DTD.
"""
import re
import xml.etree.ElementTree as ET

_DOCTYPE_RE = re.compile(r"<!DOCTYPE|<!ENTITY", re.IGNORECASE)
MAX_XML_BYTES = 10 * 1024 * 1024


def parse_xml_bytes(data, max_bytes=MAX_XML_BYTES):
    """bytes -> جذر ElementTree، أو ET.ParseError/ValueError.

    ValueError للرفض الأمني (DOCTYPE/حجم) وParseError للتلف،
    عشان اللي بينادي يفرق «مرفوض» عن «تالف» لو عايز."""
    if len(data) > max_bytes:
        raise ValueError(
            f"XML أكبر من الحد {max_bytes // (1024 * 1024)}MB")
    # فحص على البايتات بعد فك ترميزات شائعة: DOCTYPE ASCII في
    # UTF-8/16/32 بيظهر بنفس الحروف مع بايتات صفرية بينها في
    # UTF-16/32، فبنشيل الأصفار قبل البحث بدل تخمين الترميز
    probe = data.replace(b"\x00", b"").decode("ascii", "ignore")
    if _DOCTYPE_RE.search(probe):
        raise ValueError("XML فيه DOCTYPE/ENTITY — مرفوض للأمان "
                         "(هجمات XXE وتوسيع الكيانات)")
    return ET.fromstring(data)


def parse_xml_file(path, max_bytes=MAX_XML_BYTES):
    with open(path, "rb") as f:
        data = f.read(max_bytes + 1)
    return parse_xml_bytes(data, max_bytes)
