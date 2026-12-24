"""موجة 22 — أمان وإصدار أعمق (wave9 of 12h mission).

فوق الموجود (احفظ_آمن AES-GCM بـAndroidKeyStore، تثبيت شهادة SPKI،
R8 تصغير، AAB بـbundletool، SBOM CycloneDX، HMAC/PBKDF2 موجة 16):
- تخزين آمن: حفظ مؤقت بمهلة (TTL) تنتهي القيمة بعده، قائمة مفاتيح
  (أسماء بس)، وجود/مسح الكل، تدوير مفتاح التشفير، حالة التخزين.
- تشفير نص بكلمة سر: AES-256-GCM + PBKDF2-HMAC-SHA256 (210 ألف
  دورة، ملح وIV عشوائيين) بصيغة «sahl1:...» — المفسر بينفذ
  AES-GCM بنفسه (stdlib مفيهوش AES) وJava بـjavax.crypto، والصيغة
  واحدة فالنص المشفر في واحد يتفك في التاني.
- رمز ويب JWT HS256: إنشاء/تحقق (alg غير HS256 مرفوض، انتهاء
  الصلاحية مفحوص، التوقيع مقارنة ثابتة الوقت).
- مولد كلمة سر آمن + كشف كلمات سر شائعة (قائمة محلية صغيرة).
- تثبيت شهادة: فحص شكل البصمة، هل مضيف مثبت، قائمة التثبيت.
- مسح أسرار في شجرة مشروع (مفاتيح API/مفاتيح خاصة/keystore)
  بتقارير منقحة — بيشتغل بوابة في بناء release.

حدود صريحة: المفسر تخزينه ذاكرة مؤقتة مش مشفرة (زي احفظ_آمن)؛
تدوير المفتاح الحقيقي في APK بس؛ قائمة الكلمات الشائعة محلية
صغيرة مش فحص تسريب شبكي؛ تشفير النص للنصوص الصغيرة (≤256KB)
مش بديل تشفير ملفات كبيرة.
"""
import base64
import hashlib
import hmac as _hmac
import json
import os
import re
import secrets
import time

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE22_ARITY", "make_wave22_builtins", "check_wave22",
           "encrypt_text", "decrypt_text", "make_jwt", "verify_jwt",
           "generate_password", "is_common_password", "valid_pin",
           "host_pinned", "scan_secrets", "aes_gcm_encrypt",
           "aes_gcm_decrypt", "secure_envelope", "secure_unwrap"]

_PBKDF2_ITER = 210000
_MAX_TEXT = 256 * 1024


def _err(msg, line=None):
    raise SahlError(msg, line)


def _need_text(v, name, line=None):
    if not isinstance(v, str):
        _err(f"«{name}» بتاخد نص، جالها {type(v).__name__}", line)
    return v


def _need_int(v, name, line=None, lo=None, hi=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or int(v) != v:
        _err(f"«{name}» بتاخد رقم صحيح، جالها {v!r}", line)
    n = int(v)
    if lo is not None and n < lo:
        _err(f"«{name}» لازم تكون {lo} على الأقل، جالها {n}", line)
    if hi is not None and n > hi:
        _err(f"«{name}» لازم تكون {hi} على الأكثر، جالها {n}", line)
    return n


# ---------------------------------------------------------------- AES-GCM
# تنفيذ AES (تشفير كتلة بس — GCM بيستخدم CTR) + GHASH في Python نقي.
# الجداول مولدة حسابياً (S-box من معكوس GF(2^8) + تحويل أفيني) عشان
# مفيش جدول منسوخ يغلط. متتحقق منه بمتجهات NIST وبـJava في الاختبارات.

def _gf_mul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return p


def _gf_pow(a, e):
    r = 1
    while e:
        if e & 1:
            r = _gf_mul(r, a)
        a = _gf_mul(a, a)
        e >>= 1
    return r


def _make_sbox():
    box = []
    for i in range(256):
        inv = 0 if i == 0 else _gf_pow(i, 254)
        s = inv
        for shift in (1, 2, 3, 4):
            s ^= ((inv << shift) | (inv >> (8 - shift))) & 0xFF
        box.append((s ^ 0x63) & 0xFF)
    return box


_SBOX = _make_sbox()
_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80,
         0x1B, 0x36, 0x6C, 0xD8, 0xAB, 0x4D]


def _expand_key(key):
    nk = len(key) // 4
    nr = nk + 6
    words = [list(key[i * 4:(i + 1) * 4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        temp = list(words[i - 1])
        if i % nk == 0:
            temp = [_SBOX[temp[1]] ^ _RCON[i // nk - 1],
                    _SBOX[temp[2]], _SBOX[temp[3]], _SBOX[temp[0]]]
        elif nk > 6 and i % nk == 4:
            temp = [_SBOX[b] for b in temp]
        words.append([words[i - nk][j] ^ temp[j] for j in range(4)])
    return words, nr


def _aes_block(words, nr, block):
    # الحالة عمود-رئيسي: state[r][c] = block[r + 4c]
    s = [[block[r + 4 * c] for c in range(4)] for r in range(4)]

    def add_round(rnd):
        for c in range(4):
            w = words[rnd * 4 + c]
            for r in range(4):
                s[r][c] ^= w[r]

    add_round(0)
    for rnd in range(1, nr + 1):
        for r in range(4):
            for c in range(4):
                s[r][c] = _SBOX[s[r][c]]
        for r in range(1, 4):
            s[r] = s[r][r:] + s[r][:r]
        if rnd < nr:
            for c in range(4):
                a = [s[r][c] for r in range(4)]
                s[0][c] = _gf_mul(a[0], 2) ^ _gf_mul(a[1], 3) ^ a[2] ^ a[3]
                s[1][c] = a[0] ^ _gf_mul(a[1], 2) ^ _gf_mul(a[2], 3) ^ a[3]
                s[2][c] = a[0] ^ a[1] ^ _gf_mul(a[2], 2) ^ _gf_mul(a[3], 3)
                s[3][c] = _gf_mul(a[0], 3) ^ a[1] ^ a[2] ^ _gf_mul(a[3], 2)
        add_round(rnd)
    return bytes(s[r][c] for c in range(4) for r in range(4))


def _ghash(h, data):
    """GHASH على بيانات مضروبة في 16 (مع حشو أصفار)."""
    h_int = int.from_bytes(h, "big")

    def mul(x, y):
        # ضرب GF(2^128) بمتعدد GCM ‏x^128+x^7+x^2+x+1
        z = 0
        v = y
        for i in range(128):
            if (x >> (127 - i)) & 1:
                z ^= v
            if v & 1:
                v = (v >> 1) ^ 0xE1000000000000000000000000000000
            else:
                v >>= 1
        return z

    y = 0
    for i in range(0, len(data), 16):
        block = data[i:i + 16].ljust(16, b"\x00")
        y = mul(y ^ int.from_bytes(block, "big"), h_int)
    return y.to_bytes(16, "big")


def _gcm_crypt(key, iv, data):
    words, nr = _expand_key(key)
    h = _aes_block(words, nr, b"\x00" * 16)
    j0 = iv + b"\x00\x00\x00\x01"
    out = bytearray()
    counter = 2
    for i in range(0, len(data), 16):
        ctr = iv + counter.to_bytes(4, "big")
        keystream = _aes_block(words, nr, ctr)
        chunk = data[i:i + 16]
        out.extend(b ^ k for b, k in zip(chunk, keystream))
        counter += 1
    return bytes(out), h, j0, words, nr


def aes_gcm_encrypt(key, iv, plaintext, aad=b""):
    """يرجع ciphertext+tag(16). iv لازم 12 بايت."""
    ct, h, j0, words, nr = _gcm_crypt(key, iv, plaintext)
    lengths = (len(aad) * 8).to_bytes(8, "big") \
        + (len(ct) * 8).to_bytes(8, "big")
    s = _ghash(h, aad.ljust((len(aad) + 15) // 16 * 16, b"\x00")
               + ct.ljust((len(ct) + 15) // 16 * 16, b"\x00") + lengths)
    tag = bytes(a ^ b for a, b in zip(s, _aes_block(words, nr, j0)))
    return ct + tag


def aes_gcm_decrypt(key, iv, ct_and_tag, aad=b""):
    """يفك ويتحقق من الوسم؛ أي تعديل = ValueError."""
    if len(ct_and_tag) < 16:
        raise ValueError("ciphertext too short")
    ct, tag = ct_and_tag[:-16], ct_and_tag[-16:]
    _pt, h, j0, words, nr = _gcm_crypt(key, iv, ct)
    lengths = (len(aad) * 8).to_bytes(8, "big") \
        + (len(ct) * 8).to_bytes(8, "big")
    s = _ghash(h, aad.ljust((len(aad) + 15) // 16 * 16, b"\x00")
               + ct.ljust((len(ct) + 15) // 16 * 16, b"\x00") + lengths)
    expected = bytes(a ^ b for a, b in zip(s, _aes_block(words, nr, j0)))
    if not _hmac.compare_digest(expected, tag):
        raise ValueError("tag mismatch")
    pt, _h, _j, _w, _n = _gcm_crypt(key, iv, ct)
    return pt


# ------------------------------------------------------- تشفير نص بكلمة سر

def encrypt_text(text, password, line=None):
    text = _need_text(text, "شفر_نص", line)
    password = _need_text(password, "شفر_نص", line)
    if not password:
        _err("«شفر_نص» كلمة السر مش فاضية", line)
    raw = text.encode("utf-8")
    if len(raw) > _MAX_TEXT:
        _err("«شفر_نص» للنصوص الصغيرة بس (256KB) — "
             "الملفات الكبيرة محتاجة تشفير ملفات", line)
    salt = secrets.token_bytes(16)
    iv = secrets.token_bytes(12)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                              salt, _PBKDF2_ITER, dklen=32)
    ct = aes_gcm_encrypt(key, iv, raw)
    b64 = lambda b: base64.b64encode(b).decode("ascii")
    return f"sahl1:{b64(salt)}:{b64(iv)}:{b64(ct)}"


def decrypt_text(blob, password, line=None):
    blob = _need_text(blob, "فك_تشفير_نص", line).strip()
    password = _need_text(password, "فك_تشفير_نص", line)
    parts = blob.split(":")
    if len(parts) != 4 or parts[0] != "sahl1":
        _err("«فك_تشفير_نص» الصيغة مش معروفة — المتوقع ناتج "
             "«شفر_نص» اللي بيبدأ بـsahl1:", line)
    try:
        salt, iv, ct = (base64.b64decode(p, validate=True)
                        for p in parts[1:])
    except Exception:
        _err("«فك_تشفير_نص» النص المشفر تالف (base64 غلط)", line)
    if len(salt) != 16 or len(iv) != 12:
        _err("«فك_تشفير_نص» النص المشفر تالف (أطوال غلط)", line)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                              salt, _PBKDF2_ITER, dklen=32)
    try:
        return aes_gcm_decrypt(key, iv, ct).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        _err("فك التشفير فشل — كلمة السر غلط أو النص اتعدل", line)


# ------------------------------------------------------------------- JWT

def _b64url(raw):
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64url_decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_jwt(claims, secret, ttl_seconds=3600, line=None):
    if not isinstance(claims, dict):
        _err("«انشئ_رمز_ويب» البيانات قاموس، مثال: {\"المستخدم\": 5}", line)
    secret = _need_text(secret, "انشئ_رمز_ويب", line)
    if len(secret) < 16:
        _err("«انشئ_رمز_ويب» السر لازم 16 حرف على الأقل — "
             "استخدم «رمز_آمن» واحفظه بـ«احفظ_آمن»", line)
    ttl = _need_int(ttl_seconds, "انشئ_رمز_ويب", line, lo=1,
                    hi=365 * 24 * 3600)
    now = int(time.time())
    payload = dict(claims)
    payload["iat"] = now
    payload["exp"] = now + ttl
    header = {"alg": "HS256", "typ": "JWT"}
    signing = (_b64url(json.dumps(header, ensure_ascii=False,
                                  separators=(",", ":")).encode())
               + "." + _b64url(json.dumps(
                   payload, ensure_ascii=False,
                   separators=(",", ":")).encode()))
    sig = _hmac.new(secret.encode(), signing.encode(),
                    hashlib.sha256).digest()
    return signing + "." + _b64url(sig)


def verify_jwt(token, secret, line=None):
    token = _need_text(token, "تحقق_رمز_ويب", line).strip()
    secret = _need_text(secret, "تحقق_رمز_ويب", line)
    parts = token.split(".")
    if len(parts) != 3:
        _err("«تحقق_رمز_ويب» الرمز مش JWT (لازم 3 أجزاء)", line)
    try:
        header = json.loads(_b64url_decode(parts[0]))
        payload = json.loads(_b64url_decode(parts[1]))
        given = _b64url_decode(parts[2])
    except Exception:
        _err("«تحقق_رمز_ويب» الرمز تالف ومش قابل للقراءة", line)
    if not isinstance(header, dict) or header.get("alg") != "HS256":
        _err("«تحقق_رمز_ويب» خوارزمية الرمز مرفوضة — HS256 بس "
             "(«none» وغيرها مش مقبولة)", line)
    expected = _hmac.new(secret.encode(),
                         (parts[0] + "." + parts[1]).encode(),
                         hashlib.sha256).digest()
    if not _hmac.compare_digest(expected, given):
        _err("«تحقق_رمز_ويب» التوقيع غلط — الرمز مزور أو السر غلط", line)
    if not isinstance(payload, dict):
        _err("«تحقق_رمز_ويب» بيانات الرمز مش قاموس", line)
    if len(secret) < 16:
        _err("«تحقق_رمز_ويب» السر لازم 16 حرف على الأقل — نفس شرط "
             "«انشئ_رمز_ويب»", line)
    now = time.time()
    for claim in ("exp", "nbf", "iat"):
        if claim in payload and (isinstance(payload[claim], bool)
                                 or not isinstance(payload[claim],
                                                   (int, float))):
            _err(f"«تحقق_رمز_ويب» ادعاء «{claim}» لازم يكون رقم "
                 "(ثواني Unix)، مش نص/منطقي", line)
    exp = payload.get("exp")
    if exp is not None and now > exp:
        _err("«تحقق_رمز_ويب» الرمز انتهت صلاحيته", line)
    nbf = payload.get("nbf")
    if nbf is not None and now < nbf:
        _err("«تحقق_رمز_ويب» الرمز لسه مش ساري (nbf في المستقبل)", line)
    return payload


# ------------------------------------------------------------- كلمات سر

_COMMON = {
    "123456", "123456789", "12345678", "12345", "1234567", "password",
    "qwerty", "abc123", "111111", "123123", "admin", "letmein",
    "welcome", "monkey", "dragon", "football", "iloveyou", "sunshine",
    "master", "shadow", "superman", "michael", "ninja", "mustang",
    "password1", "1234567890", "000000", "654321", "666666", "7777777",
    "123qwe", "qwerty123", "1q2w3e4r", "zxcvbnm", "asdfgh", "killer",
    "hunter", "charlie", "aa123456", "donald", "freedom", "whatever",
    "princess", "solo", "starwars", "cheese", "computer", "samsung",
    "egypt", "cairo", "ahmed", "mohamed", "mostafa", "allah", "islam",
    "quran", "habibi", "love123", "passw0rd", "p@ssw0rd", "secret",
    "123456a", "a123456", "abcd1234", "1qaz2wsx", "qazwsx", "123321",
    "112233", "121212", "123654", "777777", "555555", "999999",
    "888888", "333333", "444444", "222222", "010010", "0123456789",
    "987654321", "123456789a", "football1", "baseball", "jordan",
    "tigger", "buster", "soccer", "hockey", "george", "andrew",
    "joshua", "daniel", "matthew", "robert", "thomas", "hassan",
}


def is_common_password(password, line=None):
    password = _need_text(password, "كلمة_سر_شائعة", line)
    low = password.strip().lower()
    if low in _COMMON:
        return True
    # أنماط واضحة: كلها رقم واحد متكرر أو تسلسل لوحة مفاتيح قصير
    if len(low) >= 4 and len(set(low)) == 1:
        return True
    if low in ("0123456789", "9876543210", "qwertyuiop", "asdfghjkl",
               "zxcvbnm123"):
        return True
    return False


def generate_password(length=16, symbols=True, line=None):
    n = _need_int(length, "مولد_كلمة_سر", line, lo=8, hi=128)
    use_symbols = symbols is not False and symbols != "غلط"
    lower = "abcdefghjkmnpqrstuvwxyz"
    upper = "ABCDEFGHJKMNPQRSTUVWXYZ"
    digits = "23456789"
    syms = "!@#$%^&*()-_=+"
    pool = lower + upper + digits + (syms if use_symbols else "")
    chars = [secrets.choice(lower), secrets.choice(upper),
             secrets.choice(digits)]
    if use_symbols:
        chars.append(secrets.choice(syms))
    while len(chars) < n:
        chars.append(secrets.choice(pool))
    # خلط آمن (Fisher-Yates بـsecrets)
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars[:n])


# --------------------------------------------------------- تثبيت شهادة

def valid_pin(pin, line=None):
    pin = _need_text(pin, "بصمة_شهادة_صحيحة", line).strip()
    if not pin.startswith("sha256/"):
        return False
    try:
        return len(base64.b64decode(pin[7:], validate=True)) == 32
    except Exception:
        return False


def host_matches_pin_pattern(pattern, host):
    pattern = pattern.lower()
    host = host.lower()
    if pattern.startswith("*."):
        return host.endswith(pattern[1:]) and host != pattern[2:]
    return host == pattern


def host_pinned(host, pins=None, line=None):
    """المفسر: مفيش إعدادات مشروع محملة، فبيرجع غلط صريح التوثيق؛
    في APK بيقرا SahlSecurityConfig. pins للاختبار/الاستخدام الداخلي."""
    host = _need_text(host, "هل_مضيف_مثبت", line).strip()
    if pins is None:
        return False
    return any(host_matches_pin_pattern(p, host) for p in pins)


# ---------------------------------------------- مغلف التخزين المؤقت TTL
# القيمة بتتخزن كنص بمقدمة خاصة جوه التشفير نفسه، فاقرا_آمن القديمة
# بتفهمها: انتهت = تتمسح ويرجع الافتراضي. نفس الصيغة في Java.

_TTL_PREFIX = "\x01sahlttl:"


def secure_envelope(value, ttl_seconds, now_ms=None):
    expiry = int((now_ms if now_ms is not None else time.time() * 1000)
                 + ttl_seconds * 1000)
    return f"{_TTL_PREFIX}{expiry}:{value}"


def secure_unwrap(stored):
    """يرجع (قيمة, منتهية؟). قيمة عادية من غير مغلف تعدي زي ما هي."""
    if isinstance(stored, str) and stored.startswith(_TTL_PREFIX):
        rest = stored[len(_TTL_PREFIX):]
        head, sep, value = rest.partition(":")
        if sep and head.isdigit():
            if time.time() * 1000 > int(head):
                return None, True
            return value, False
    return stored, False


# ------------------------------------------------------------ مسح أسرار

_SECRET_PATTERNS = [
    ("مفتاح خاص PEM", "عالي",
     re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----")),
    ("مفتاح AWS", "عالي", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("مفتاح API بنمط sk-", "عالي",
     re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("توكن GitHub", "عالي",
     re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b"
                r"|\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("مفتاح Google API", "عالي", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("توكن Slack", "عالي", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("كلمة سر مكتوبة في الكود", "متوسط",
     re.compile(r"(?i)(?:password|passwd|كلمة_سر|كلمة_السر)\s*[:=]\s*"
                r"[\"'][^\"'\s]{6,}[\"']")),
    ("ترويسة Authorization ثابتة", "متوسط",
     re.compile(r"(?i)authorization[\"']?\s*[:=]\s*[\"']Bearer\s+"
                r"[A-Za-z0-9._-]{16,}[\"']")),
]
_SECRET_FILES = (".keystore", ".jks", ".p12", ".pfx", ".pem", ".key")
_SCAN_EXTS = {".sahl", ".json", ".md", ".txt", ".xml", ".properties",
              ".gradle", ".yml", ".yaml", ".env", ".py", ".java", ".js"}
_SKIP_DIRS = {"build", "__pycache__", ".git", ".sahl-cache", ".toolchain",
              "node_modules"}


def scan_secrets(root, max_file_bytes=512 * 1024):
    """مسح شجرة مشروع عن أسرار مكتوبة. يرجع قائمة نتائج منقحة
    (المسار/السطر/النوع/الخطورة — عمره ما يرجع السر نفسه)."""
    findings = []
    root = os.path.abspath(root)
    if os.path.isfile(root):
        files = [root]
        root = os.path.dirname(root)
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
            for fn in filenames:
                files.append(os.path.join(dirpath, fn))
    for full in sorted(files):
        rel = os.path.relpath(full, root)
        low = full.lower()
        if low.endswith(_SECRET_FILES):
            findings.append({"ملف": rel, "سطر": 0,
                             "نوع": "ملف مفتاح/keystore جوه المشروع",
                             "خطورة": "عالي"})
            continue
        if os.path.basename(low) == ".env" or low.endswith(".env"):
            findings.append({"ملف": rel, "سطر": 0,
                             "نوع": "ملف .env جوه المشروع",
                             "خطورة": "متوسط"})
        if os.path.splitext(low)[1] not in _SCAN_EXTS \
                and os.path.basename(low) != ".env":
            continue
        try:
            if os.path.getsize(full) > max_file_bytes:
                continue
            with open(full, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:
            continue
        for lineno, text in enumerate(lines, 1):
            if "sahl:allow-secret" in text:
                continue
            for kind, severity, pattern in _SECRET_PATTERNS:
                if pattern.search(text):
                    findings.append({"ملف": rel, "سطر": lineno,
                                     "نوع": kind, "خطورة": severity})
    return findings


# ----------------------------------------------------------------- مواصفات
# (عربي، إنجليزي، دالة Java، أدنى، أقصى) — Java في SahlWave22 ما عدا
# دوال التخزين اللي في SahlSecure (جنب المفتاح الأصلي).
_SPECS = [
    ("شفر_نص", "encrypt_text", "SahlWave22.encryptText", 2, 2),
    ("فك_تشفير_نص", "decrypt_text", "SahlWave22.decryptText", 2, 2),
    ("انشئ_رمز_ويب", "make_jwt", "SahlWave22.makeJwt", 2, 3),
    ("تحقق_رمز_ويب", "verify_jwt", "SahlWave22.verifyJwt", 2, 2),
    ("مولد_كلمة_سر", "generate_password", "SahlWave22.generatePassword",
     0, 2),
    ("كلمة_سر_شائعة", "is_common_password", "SahlWave22.isCommonPassword",
     1, 1),
    ("بصمة_شهادة_صحيحة", "valid_pin", "SahlWave22.validPin", 1, 1),
    ("هل_مضيف_مثبت", "host_pinned", "SahlWave22.hostPinned", 1, 1),
    ("قائمة_تثبيت_شهادة", "pinning_list", "SahlWave22.pinningList", 0, 0),
    ("احفظ_آمن_مؤقت", "secure_save_ttl", "SahlSecure.saveTtl", 3, 3),
    ("مفاتيح_آمنة", "secure_keys", "SahlSecure.keys", 0, 0),
    ("هل_آمن_موجود", "secure_exists", "SahlSecure.exists", 1, 1),
    ("امسح_كل_آمن", "secure_wipe_all", "SahlSecure.wipeAll", 0, 0),
    ("جدد_مفتاح_آمن", "secure_rotate_key", "SahlSecure.rotateKey", 0, 0),
    ("حالة_تخزين_آمن", "secure_status", "SahlSecure.status", 0, 0),
]
WAVE22_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE22_ARITY[_ar] = (_lo, _hi, _java)
    WAVE22_ARITY[_en] = (_lo, _hi, _java)


def make_wave22_builtins(secure_store):
    """دوال موجة 22 للمفسر. secure_store هو SECURE_STORE المشترك."""
    pure = {
        "شفر_نص": lambda a, line: encrypt_text(a[0], a[1], line),
        "فك_تشفير_نص": lambda a, line: decrypt_text(a[0], a[1], line),
        "انشئ_رمز_ويب": lambda a, line: make_jwt(
            a[0], a[1], a[2] if len(a) > 2 else 3600, line),
        "تحقق_رمز_ويب": lambda a, line: verify_jwt(a[0], a[1], line),
        "مولد_كلمة_سر": lambda a, line: generate_password(
            a[0] if a else 16, a[1] if len(a) > 1 else True, line),
        "كلمة_سر_شائعة": lambda a, line: is_common_password(a[0], line),
        "بصمة_شهادة_صحيحة": lambda a, line: valid_pin(a[0], line),
        "هل_مضيف_مثبت": lambda a, line: host_pinned(a[0], None, line),
        "قائمة_تثبيت_شهادة": lambda a, line: {},
    }

    def save_ttl(a, line):
        key = _need_text(a[0], "احفظ_آمن_مؤقت", line)
        ttl = _need_int(a[2], "احفظ_آمن_مؤقت", line, lo=1,
                        hi=365 * 24 * 3600)
        secure_store[key] = secure_envelope(str(a[1]), ttl)
        return a[1]

    def keys(a, line):
        out = []
        for k in list(secure_store):
            _v, expired = secure_unwrap(secure_store[k])
            if expired:
                del secure_store[k]
            else:
                out.append(k)
        return sorted(out)

    def exists(a, line):
        key = _need_text(a[0], "هل_آمن_موجود", line)
        if key not in secure_store:
            return False
        _v, expired = secure_unwrap(secure_store[key])
        if expired:
            del secure_store[key]
            return False
        return True

    def wipe(a, line):
        n = len(secure_store)
        secure_store.clear()
        return n

    def rotate(a, line):
        # المفسر مفيهوش مفتاح تشفير أصلاً — بيرجع العدد بصراحة
        return {"عدد": len(keys(a, line)), "مدور": False,
                "ملاحظة": "المفسر ذاكرة مؤقتة من غير تشفير — "
                          "التدوير الحقيقي في APK بـAndroidKeyStore"}

    def status(a, line):
        return {"عدد": len(keys(a, line)), "مشفر": False,
                "خوارزمية": "ذاكرة مؤقتة (المفسر)",
                "ملاحظة": "التشفير الحقيقي AES-256-GCM في APK"}

    store_fns = {
        "احفظ_آمن_مؤقت": save_ttl, "مفاتيح_آمنة": keys,
        "هل_آمن_موجود": exists, "امسح_كل_آمن": wipe,
        "جدد_مفتاح_آمن": rotate, "حالة_تخزين_آمن": status,
    }
    out = {}
    for ar, en, _java, lo, hi in _SPECS:
        fn = pure.get(ar) or store_fns[ar]

        def make(fn=fn, lo=lo, hi=hi, name=ar):
            def builtin(a, line):
                if not lo <= len(a) <= hi:
                    want = str(lo) if lo == hi else f"{lo}..{hi}"
                    _err(f"الدالة «{name}» بتاخد {want} قيمة، "
                         f"جالها {len(a)}", line)
                return fn(a, line)
            return builtin
        out[ar] = out[en] = make()
    return out


def _literal_str(node):
    if isinstance(node, tuple) and node and node[0] == "str":
        return node[1]
    return None


def check_wave22(stmts, errors):
    """فحص دلالي حرفي: بصمة شهادة غلط الشكل وكلمة سر شائعة حرفية
    في شفر_نص/رمز ويب بتتلقط بدري قبل البناء."""
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                line = node[3] if len(node) > 3 else None
                if name in ("بصمة_شهادة_صحيحة", "valid_pin") and args:
                    val = _literal_str(args[0])
                    if val is not None and not valid_pin(val):
                        errors.append(SahlError(
                            f"بصمة شهادة غلط الشكل «{val}» — الشكل: "
                            "sha256/<base64 لبصمة المفتاح العام 32 بايت>",
                            line))
                if name in ("شفر_نص", "encrypt_text") and len(args) > 1:
                    val = _literal_str(args[1])
                    if val is not None and is_common_password(val):
                        errors.append(SahlError(
                            "كلمة سر «شفر_نص» شائعة وضعيفة — "
                            "استخدم كلمة سر قوية من المستخدم أو "
                            "«مولد_كلمة_سر» محفوظة بـ«احفظ_آمن»", line))
