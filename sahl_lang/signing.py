"""توقيع ناشر Ed25519 نقي بـPython (موجة 32) — من غير أي تبعية.

تنفيذ RFC 8032 مباشرة على منحنى Edwards25519 بإحداثيات أفينية
و``pow(x, -1, p)`` للمعكوس. ده بطيء نسبياً (ميلي ثواني لكل توقيع/
تحقق) لكنه بيشتغل مرة واحدة لكل عنصر فهرس سجل، والمقابل: صفر
تبعيات خارجية وصفر كود ناتيف في أداة التوقيع نفسها. **مش** تنفيذ
مقاوم لقنوات جانبية (side channels) — مناسب لتوقيع فهرس حزم على
جهاز الناشر والتحقق منه، مش لعمليات سرية عالية الحساسية بمعدل
عالي؛ المفتاح الخاص بذرة 32 بايت بتتخزن في ملف بصلاحيات 0600
ومبتطلعش في أي مخرجات.

    seed = generate_seed()              # 32 بايت عشوائية آمنة
    public = public_key(seed)           # 32 بايت
    sig = sign(seed, message)           # 64 بايت
    verify(public, message, sig)        # True/False، مبيوقعش استثناء

المفاتيح والتوقيعات بتتعامل كـhex صغير في JSON الفهرس، وبصمة
المفتاح (fingerprint) هي أول 16 حرف من sha256 للمفتاح العام —
للعرض والمقارنة البشرية بس، التحقق دايماً بالمفتاح الكامل.
"""
import hashlib
import os

_P = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, -1, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _xrecover(y):
    xx = (y * y - 1) * pow(_D * y * y + 1, -1, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = x * _I % _P
    if (x * x - xx) % _P != 0:
        raise ValueError("نقطة مش على المنحنى")
    if x & 1:
        x = _P - x
    return x


_BY = 4 * pow(5, -1, _P) % _P
_BX = _xrecover(_BY)
_B = (_BX, _BY)
_IDENTITY = (0, 1)


def _add(Pt, Qt):
    x1, y1 = Pt
    x2, y2 = Qt
    t = _D * x1 * x2 * y1 * y2 % _P
    x3 = (x1 * y2 + x2 * y1) * pow(1 + t, -1, _P) % _P
    y3 = (y1 * y2 + x1 * x2) * pow(1 - t, -1, _P) % _P
    return (x3, y3)


def _scalarmult(Pt, e):
    if e == 0:
        return _IDENTITY
    q = _scalarmult(Pt, e // 2)
    q = _add(q, q)
    if e & 1:
        q = _add(q, Pt)
    return q


def _encode_point(Pt):
    x, y = Pt
    bits = [(y >> i) & 1 for i in range(255)] + [x & 1]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8))
                 for i in range(32))


def _decode_point(data):
    if len(data) != 32:
        raise ValueError("نقطة Ed25519 لازم 32 بايت")
    y = int.from_bytes(data, "little") & ((1 << 255) - 1)
    sign = data[31] >> 7
    if y >= _P:
        raise ValueError("إحداثي y بره المجال")
    x = _xrecover(y)
    if x & 1 != sign:
        x = _P - x
    # تحقق معادلة المنحنى صراحة: -x^2 + y^2 = 1 + d x^2 y^2
    if (-x * x + y * y - 1 - _D * x * x * y * y) % _P != 0:
        raise ValueError("نقطة مش على المنحنى")
    return (x, y)


def _is_small_order(Pt):
    """نقطة ترتيبها صغير (بتقسم الـcofactor 8) — مرفوضة كمفتاح/‏R."""
    return _scalarmult(Pt, 8) == _IDENTITY


def _clamp(h):
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a


def _hash(*parts):
    h = hashlib.sha512()
    for part in parts:
        h.update(part)
    return h.digest()


def generate_seed():
    """بذرة مفتاح خاص جديدة: 32 بايت من مولد النظام الآمن."""
    return os.urandom(32)


def public_key(seed):
    """المفتاح العام (32 بايت) من بذرة خاصة (32 بايت)."""
    if len(seed) != 32:
        raise ValueError("بذرة Ed25519 لازم 32 بايت")
    a = _clamp(_hash(seed))
    return _encode_point(_scalarmult(_B, a))


def sign(seed, message):
    """توقيع Ed25519 (64 بايت) على رسالة bytes."""
    if len(seed) != 32:
        raise ValueError("بذرة Ed25519 لازم 32 بايت")
    h = _hash(seed)
    a = _clamp(h)
    pub = _encode_point(_scalarmult(_B, a))
    r = int.from_bytes(_hash(h[32:], message), "little") % _L
    r_point = _encode_point(_scalarmult(_B, r))
    k = int.from_bytes(_hash(r_point, pub, message), "little") % _L
    s = (r + k * a) % _L
    return r_point + s.to_bytes(32, "little")


def verify(pub, message, signature):
    """تحقق صارم: True بس لو التوقيع سليم والمفتاح وR مش صغيري
    الترتيب وS في المجال. أي مدخل غلط = False، من غير استثناءات."""
    try:
        if len(pub) != 32 or len(signature) != 64:
            return False
        a_point = _decode_point(pub)
        r_point = _decode_point(signature[:32])
        s = int.from_bytes(signature[32:], "little")
        if s >= _L:
            return False
        if _is_small_order(a_point) or _is_small_order(r_point):
            return False
        k = int.from_bytes(
            _hash(signature[:32], pub, message), "little") % _L
        return _scalarmult(_B, s) == _add(r_point,
                                           _scalarmult(a_point, k))
    except (ValueError, TypeError):
        return False


# ---------- hex / بصمة ----------

def to_hex(data):
    return bytes(data).hex()


def from_hex(text, expected_len, what="قيمة"):
    """hex -> bytes بطول مضبوط، أو ValueError برسالة عربية."""
    try:
        data = bytes.fromhex(str(text or "").strip())
    except ValueError:
        raise ValueError(f"{what} مش hex سليم")
    if len(data) != expected_len:
        raise ValueError(
            f"{what} لازم {expected_len} بايت "
            f"({expected_len * 2} حرف hex)، وصل {len(data)} بايت")
    return data


def fingerprint(pub):
    """بصمة عرض قصيرة للمفتاح العام: sha256 أول 16 حرف hex."""
    return hashlib.sha256(bytes(pub)).hexdigest()[:16]


def key_id(pub):
    """معرف مفتاح للفهرس: ``ed25519:<fingerprint>``."""
    return "ed25519:" + fingerprint(pub)
