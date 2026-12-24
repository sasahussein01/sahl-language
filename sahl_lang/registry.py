"""عميل سجل حزم سهل (wave1.1): فهرس JSON محلي أو HTTPS.

    python3 sahlc.py registry list   --index registry.json
    python3 sahlc.py registry search خرائط --index https://example.com/index.json
    python3 sahlc.py registry add maps-lib myapp --index registry.json

صيغة الفهرس (كل عنصر = إصدار واحد من حزمة)::

    {"packages": [
      {"name": "maps-lib", "version": "1.2.0",
       "description": "أدوات خرائط", "author": "...", "license": "MIT",
       "keywords": ["خرائط", "maps"],
       "url": "maps-lib-1.2.0.sahlpkg",          # أو https://…/maps-lib.sahlpkg
       "sha256": "<64 hex — إلزامية>"}]}

قواعد صريحة:
- الشبكة HTTPS بس؛ ``http://`` مرفوض للفهرس وللحزمة على حد سواء.
  المسارات المحلية و``file://`` مسموحة (سجل على القرص/داخل فريق).
  رابط حزمة نسبي في فهرس محلي بيتحل جنب ملف الفهرس، وفي فهرس
  HTTPS بيتحل نسبة لرابط الفهرس (ولازم يفضل HTTPS).
- ``sha256`` إلزامية في الفهرس، وبتتأكد قبل أي تثبيت؛ بصمة غلط =
  رفض كامل، ومفيش حاجة بتتكتب في المشروع ولا في كاش الحزم.
- الفهرس البعيد بيتخزن في كاش (افتراضياً ساعة)؛ لو الشبكة وقعت
  وفيه كاش قديم بيُستخدم مع تحذير صريح في ``client.warnings``.
  الحزم نفسها بتتخزن في الكاش ببصمتها، فإعادة الإضافة من غير شبكة.
- التثبيت نفسه هو ``packages.add_package`` المحلي: فك في
  ``<project>/libs/<name>/`` + تسجيل في ``sahl.json`` (وزيادة:
  مصدر السجل وبصمة الحزمة وبصمة الموقّع لو موقعة).
- توقيع ناشر Ed25519 (موجة 32، ``sahl_lang/signing.py``):
  ``registry keygen`` بيولد مفتاحاً (ملف خاص 0600)، و
  ``registry sign`` بيوقع عناصر فهرس محلي على حمولة قانونية
  (الاسم/الإصدار/الرابط/sha256/التبعيات/المهجور/المسحوب)، و
  ``registry verify`` بيفحصها. العميل بـ``trusted_keys`` و/أو
  ``require_signed`` بيرفض غير الموقع أو الموقع بمفتاح غير
  موثوق؛ توقيع باطل (عبث) مرفوض دايماً حتى من غير إعداد ثقة.
  من غير إعداد ثقة، غير الموقع بيعدي كما كان (توافق خلفي) —
  الثقة قرار صريح من المستخدم، مش افتراض صامت.
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from . import signing
from .errors import SahlError
from .packages import add_package, read_package

MAX_INDEX_BYTES = 5 * 1024 * 1024
MAX_PACKAGE_BYTES = 50 * 1024 * 1024
DEFAULT_MAX_AGE = 3600          # ثانية: عمر كاش الفهرس البعيد
_SHA_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_NAME_RE = re.compile(r"^[\w\u0600-\u06FF][\w\u0600-\u06FF.-]*$")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def normalize_search(text):
    """تطبيع عربي للبحث: تشكيل وهمزات وتاء مربوطة وألف مقصورة."""
    text = str(text or "").lower()
    text = re.sub(r"[\u064b-\u0652\u0640]", "", text)
    for src, dst in (("إ", "ا"), ("أ", "ا"), ("آ", "ا"), ("ة", "ه"),
                     ("ى", "ي"), ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(src, dst)
    return text


def satisfies(version, constraint):
    """هل إصدار يحقق قيداً؟ صيغ: 1.2.3 | ^1.2(.3) | ~1.2 | >=1.0 <2.0
    | 1.x | 1.2.x | * | فارغ (أي إصدار). قيد غلط = SahlError."""
    constraint = str(constraint or "").strip()
    if constraint in ("", "*", "latest", "أحدث"):
        return True
    key = _version_key(version)
    for part in re.split(r"[\s,،]+", constraint):
        if not part:
            continue
        if part.endswith((".x", ".X", ".*")):
            base = part[:-2].split(".")
            have = str(version).split("-")[0].split(".")
            if have[:len(base)] != base:
                return False
            continue
        m = re.match(r"^(\^|~|>=|<=|>|<|=)?(\d+(?:\.\d+){0,2}(?:-[\w.]+)?)$",
                     part)
        if not m:
            raise SahlError(
                f"قيد إصدار غلط: «{constraint}» — أمثلة: ^1.2 أو "
                "~1.2.3 أو >=1.0 <2.0 أو 1.x أو 1.2.3")
        op, wanted = m.group(1) or "=", m.group(2)
        wkey = _version_key(wanted)
        if op == "=" and key != wkey:
            return False
        if op == ">=" and key < wkey:
            return False
        if op == "<=" and key > wkey:
            return False
        if op == ">" and key <= wkey:
            return False
        if op == "<" and key >= wkey:
            return False
        if op == "~":
            upper = (wkey[0][0], wkey[0][1] + 1, 0)
            if key < wkey or key[0] >= upper:
                return False
        if op == "^":
            major = wkey[0][0]
            upper = (major + 1, 0, 0) if major else (0, wkey[0][1] + 1, 0)
            if key < wkey or key[0] >= upper:
                return False
    return True


def _version_key(version):
    """مفتاح مقارنة إصدار: أجزاء رقمية، واللاحقة (-beta) أقل من النهائي."""
    core, _, suffix = str(version).partition("-")
    parts = []
    for piece in core.split("."):
        parts.append(int(piece) if piece.isdigit() else 0)
    while len(parts) < 3:
        parts.append(0)
    return (tuple(parts), 0 if suffix else 1, suffix)


def default_cache_dir():
    env = os.environ.get("SAHL_REGISTRY_CACHE")
    if env:
        return env
    base = os.environ.get("SAHL_CACHE_DIR") or os.path.join(
        os.path.expanduser("~"), ".cache", "sahl")
    return os.path.join(base, "registry")


def _is_https(source):
    return source.lower().startswith("https://")


def _is_http(source):
    return source.lower().startswith("http://")


def _local_path(source):
    """مسار محلي من مصدر، أو None لو المصدر بعيد."""
    if _is_https(source):
        return None
    if source.lower().startswith("file://"):
        parsed = urllib.parse.urlparse(source)
        return urllib.request.url2pathname(parsed.path)
    return source


def _normalize_deps(raw):
    """تبعيات عنصر فهرس -> {اسم: قيد}. صيغ مقبولة: قاموس، أو قائمة
    «اسم@^1.2» / «اسم» / {name, version|constraint}."""
    deps = {}
    if isinstance(raw, dict):
        items = list(raw.items())
    elif isinstance(raw, list):
        items = []
        for item in raw:
            if isinstance(item, dict):
                items.append((item.get("name"),
                              item.get("constraint") or item.get("version")
                              or ""))
            else:
                name, _, constraint = str(item).partition("@")
                items.append((name, constraint))
    elif raw is None:
        items = []
    else:
        raise SahlError("dependencies في الفهرس لازم قاموس أو قائمة")
    for name, constraint in items:
        if not name or not _NAME_RE.match(str(name)) or ".." in str(name):
            raise SahlError(f"اسم تبعية غلط في الفهرس: «{name}»")
        deps[str(name)] = str(constraint or "")
    return deps


# ---------- توقيع الناشر (موجة 32) ----------

def entry_payload(entry):
    """الحمولة القانونية الموقعة لعنصر فهرس (bytes حتمية).

    JSON بمفاتيح مرتبة من غير مسافات، على الحقول اللي بتحدد
    الحزمة ومصدرها وحالتها. الوصف/المؤلف/الكلمات بره التوقيع
    عمداً (عرض بس)؛ أي تغيير في الاسم أو الإصدار أو الرابط أو
    البصمة أو التبعيات أو حالة yanked/deprecated بيبطل التوقيع.
    """
    payload = {
        "v": 1,
        "name": str(entry.get("name") or ""),
        "version": str(entry.get("version") or ""),
        "url": str(entry.get("url") or entry.get("download") or ""),
        "sha256": str(entry.get("sha256") or "").lower(),
        "dependencies": _normalize_deps(entry.get("dependencies")),
        "deprecated": str(entry.get("deprecated") or ""),
        "yanked": bool(entry.get("yanked")),
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def sign_entry(entry, seed):
    """يوقع عنصر فهرس (dict خام) في مكانه ويرجع كائن التوقيع."""
    pub = signing.public_key(seed)
    signature = {
        "alg": "ed25519",
        "public_key": signing.to_hex(pub),
        "key_id": signing.key_id(pub),
        "signature": signing.to_hex(signing.sign(seed,
                                                  entry_payload(entry))),
    }
    entry["signature"] = signature
    return signature


def parse_signature(entry):
    """كائن توقيع العنصر مطبّعاً أو None لو غير موقع.

    الصيغة الرسمية dict؛ والصيغة المختصرة ``signature: hex`` +
    ``signer: public_key hex`` مقبولة للقراءة. توقيع مشوه =
    SahlError (مش «غير موقع» — التشوه نفسه علامة عبث).
    """
    raw = entry.get("signature")
    if raw is None:
        return None
    if isinstance(raw, str):
        raw = {"alg": "ed25519", "public_key": entry.get("signer"),
               "signature": raw}
    if not isinstance(raw, dict):
        raise SahlError("توقيع حزمة في الفهرس لازم قاموس أو hex")
    if str(raw.get("alg") or "ed25519").lower() != "ed25519":
        raise SahlError(
            f"خوارزمية توقيع مش مدعومة: «{raw.get('alg')}» "
            "(المدعوم: ed25519)")
    try:
        pub = signing.from_hex(raw.get("public_key"), 32,
                               "المفتاح العام للموقّع")
        sig = signing.from_hex(raw.get("signature"), 64, "التوقيع")
    except ValueError as e:
        raise SahlError(f"توقيع حزمة مشوه في الفهرس: {e}")
    return {"alg": "ed25519", "public_key": signing.to_hex(pub),
            "key_id": signing.key_id(pub),
            "fingerprint": signing.fingerprint(pub),
            "signature": signing.to_hex(sig),
            "_pub": pub, "_sig": sig}


def verify_entry(entry):
    """حالة توقيع عنصر: dict فيه signed/valid/fingerprint.

    ``valid`` False للعبث أو التوقيع المشوه؛ غير الموقع
    signed=False وvalid=None.
    """
    try:
        parsed = parse_signature(entry)
    except SahlError as e:
        return {"signed": True, "valid": False, "fingerprint": None,
                "public_key": None, "error": str(e)}
    if parsed is None:
        return {"signed": False, "valid": None, "fingerprint": None,
                "public_key": None, "error": None}
    valid = signing.verify(parsed["_pub"], entry_payload(entry),
                           parsed["_sig"])
    return {"signed": True, "valid": valid,
            "fingerprint": parsed["fingerprint"],
            "public_key": parsed["public_key"],
            "key_id": parsed["key_id"],
            "error": None if valid else "التوقيع مش مطابق للحمولة"}


def write_key_file(path, seed=None, force=False):
    """يكتب ملف مفتاح ناشر JSON بصلاحيات 0600 ويرجع معلوماته العامة.

    البذرة الخاصة جوه الملف بس؛ اللي بيرجع/بيتطبع هو المفتاح
    العام وبصمته. رفض الكتابة فوق ملف موجود من غير force.
    """
    if os.path.exists(path) and not force:
        raise SahlError(
            f"ملف المفتاح موجود أصلاً: {path} — استخدم --force "
            "للكتابة فوقه (المفتاح القديم هيضيع)")
    seed = seed or signing.generate_seed()
    pub = signing.public_key(seed)
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"alg": "ed25519",
                       "seed_hex": signing.to_hex(seed),
                       "public_key": signing.to_hex(pub),
                       "key_id": signing.key_id(pub)},
                      f, ensure_ascii=False, indent=2)
            f.write("\n")
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    os.replace(tmp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return {"path": os.path.abspath(path),
            "public_key": signing.to_hex(pub),
            "fingerprint": signing.fingerprint(pub),
            "key_id": signing.key_id(pub)}


def load_key_file(path):
    """بذرة خاصة من ملف مفتاح JSON (أو ملف hex خام 64 حرف)."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise SahlError(f"مش قادر أقرا ملف المفتاح {path}: {e}")
    seed_hex = text.strip()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            seed_hex = data.get("seed_hex") or data.get("seed") or ""
    except ValueError:
        pass
    try:
        return signing.from_hex(seed_hex, 32, "بذرة المفتاح الخاص")
    except ValueError as e:
        raise SahlError(f"ملف مفتاح غلط {path}: {e}")


def load_trusted_key(value):
    """مفتاح عام موثوق من hex مباشر أو ملف (JSON فيه public_key
    أو hex خام). يرجع hex صغير 64 حرف."""
    text = str(value or "").strip()
    if os.path.isfile(text):
        with open(text, encoding="utf-8") as f:
            content = f.read()
        try:
            data = json.loads(content)
            if isinstance(data, dict):
                text = str(data.get("public_key") or "").strip()
            else:
                text = content.strip()
        except ValueError:
            text = content.strip()
    try:
        pub = signing.from_hex(text, 32, "المفتاح العام الموثوق")
    except ValueError as e:
        raise SahlError(str(e))
    return signing.to_hex(pub)


class RegistryClient:
    """عميل فهرس واحد. ``opener(url) -> bytes`` قابل للحقن للاختبار."""

    def __init__(self, index_source, cache_dir=None, opener=None,
                 max_age=DEFAULT_MAX_AGE, timeout=30,
                 trusted_keys=None, require_signed=False,
                 strict_signatures=True):
        """``trusted_keys``: مفاتيح عامة hex (أو مسارات ملفات) موثوقة.
        ``require_signed``: رفض أي عنصر غير موقع أو موقع بمفتاح
        غير موثوق (لو فيه قائمة ثقة). ``strict_signatures=False``
        لأمر verify بس: التوقيع الباطل بيتميز في العنصر بدل ما
        يوقع القراءة كلها."""
        if not index_source:
            raise SahlError(
                "محتاج مصدر فهرس: --index <ملف JSON أو رابط HTTPS> "
                "أو متغير البيئة SAHL_REGISTRY_INDEX")
        if _is_http(index_source):
            raise SahlError(
                f"فهرس السجل لازم HTTPS أو ملف محلي، مش http مكشوف: "
                f"{index_source}")
        self.source = index_source
        self.cache_dir = cache_dir or default_cache_dir()
        self.opener = opener
        self.max_age = max_age
        self.timeout = timeout
        self.warnings = []
        self._entries = None
        self._from_cache = False
        self.trusted_keys = [load_trusted_key(k)
                             for k in (trusted_keys or [])]
        self.require_signed = bool(require_signed)
        self.strict_signatures = bool(strict_signatures)

    # ---------- جلب وقراءة ----------
    def _fetch(self, url, limit):
        if self.opener is not None:
            data = self.opener(url)
            if hasattr(data, "read"):
                data = data.read(limit + 1)
        else:
            request = urllib.request.Request(
                url, headers={"User-Agent": "sahl-registry/1.1"})
            try:
                # موجة BD: تحويل https -> http مرفوض (زي deps)
                from .deps import https_opener
                with https_opener().open(request,
                                         timeout=self.timeout) as resp:
                    data = resp.read(limit + 1)
            except (urllib.error.URLError, OSError) as e:
                raise SahlError(f"مش قادر أوصل للسجل {url}: {e}")
        if len(data) > limit:
            raise SahlError(
                f"الرد من السجل أكبر من الحد المسموح "
                f"({limit // 1048576}MB): {url}")
        return data

    def _index_cache_path(self):
        key = _sha256(self.source.encode("utf-8"))
        return os.path.join(self.cache_dir, f"index-{key}.json")

    def _read_cached_index(self):
        try:
            with open(self._index_cache_path(), encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("source") == self.source and \
                    isinstance(cached.get("index"), (dict, list)):
                return cached
        except (OSError, ValueError):
            pass
        return None

    def _write_cached_index(self, index):
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
            path = self._index_cache_path()
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"source": self.source,
                           "fetched_at": int(time.time()),
                           "index": index}, f, ensure_ascii=False)
            os.replace(tmp, path)
        except OSError:
            pass                    # الكاش تحسين، مش شرط نجاح

    def _load_raw_index(self, refresh=False):
        local = _local_path(self.source)
        if local is not None:
            if not os.path.isfile(local):
                raise SahlError(f"ملف فهرس السجل مش موجود: {local}")
            with open(local, "rb") as f:
                data = f.read(MAX_INDEX_BYTES + 1)
            if len(data) > MAX_INDEX_BYTES:
                raise SahlError("ملف فهرس السجل أكبر من 5MB")
            index = self._parse_index(data)
            self._write_cached_index(index)
            return index
        cached = self._read_cached_index()
        if cached and not refresh and self.max_age is not None and \
                time.time() - cached.get("fetched_at", 0) < self.max_age:
            self._from_cache = True
            return cached["index"]
        try:
            index = self._parse_index(self._fetch(self.source,
                                                  MAX_INDEX_BYTES))
        except SahlError:
            if cached:              # شبكة واقعة: كاش قديم + تحذير صريح
                self._from_cache = True
                age_min = int((time.time()
                               - cached.get("fetched_at", 0)) // 60)
                self.warnings.append(
                    f"السجل مش متاح دلوقتي — استخدمت كاش فهرس من "
                    f"{age_min} دقيقة (ممكن يكون قديم)")
                return cached["index"]
            raise
        self._write_cached_index(index)
        return index

    def _parse_index(self, data):
        try:
            index = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise SahlError(f"فهرس السجل مش JSON سليم: {e}")
        if not isinstance(index, (dict, list)):
            raise SahlError("فهرس السجل لازم يكون قاموس أو قائمة JSON")
        return index

    # ---------- تطبيع العناصر ----------
    def entries(self, refresh=False):
        """كل إصدارات الحزم في الفهرس، مطبّعة ومتحقق منها."""
        if self._entries is not None and not refresh:
            return self._entries
        index = self._load_raw_index(refresh=refresh)
        raw = index.get("packages") if isinstance(index, dict) else index
        if not isinstance(raw, list):
            raise SahlError(
                'فهرس السجل لازم فيه قائمة "packages" '
                "(أو يكون هو نفسه قائمة حزم)")
        entries, seen = [], set()
        for i, item in enumerate(raw):
            if not isinstance(item, dict):
                raise SahlError(f"عنصر فهرس رقم {i} مش قاموس JSON")
            name = item.get("name")
            version = item.get("version")
            url = item.get("url") or item.get("download")
            sha = item.get("sha256")
            if not name or not _NAME_RE.match(str(name)) or ".." in str(name):
                raise SahlError(f"اسم حزمة غلط في الفهرس: «{name}»")
            if not version or not re.match(r"^\d+\.\d+\.\d+",
                                           str(version)):
                raise SahlError(
                    f"إصدار غلط في الفهرس لحزمة «{name}»: «{version}»")
            if not url:
                raise SahlError(f"حزمة «{name}» في الفهرس من غير url")
            if _is_http(str(url)):
                raise SahlError(
                    f"رابط حزمة «{name}» http مكشوف ومرفوض: {url}")
            if not sha or not _SHA_RE.match(str(sha)):
                raise SahlError(
                    f"حزمة «{name}» {version} في الفهرس من غير بصمة "
                    f"sha256 سليمة — البصمة إلزامية للتحقق قبل التثبيت")
            if (name, version) in seen:
                raise SahlError(
                    f"حزمة مكررة في الفهرس: «{name}» {version}")
            seen.add((name, version))
            keywords = item.get("keywords") or []
            if isinstance(keywords, str):
                keywords = [k.strip() for k in keywords.split(",")
                            if k.strip()]
            entry = {
                "name": str(name), "version": str(version),
                "description": str(item.get("description") or ""),
                "author": str(item.get("author") or ""),
                "license": str(item.get("license") or ""),
                "keywords": [str(k) for k in keywords],
                "url": str(url), "sha256": str(sha).lower(),
                "size": item.get("size"),
                "dependencies": _normalize_deps(item.get("dependencies")),
                "deprecated": str(item.get("deprecated") or ""),
                "yanked": bool(item.get("yanked")),
            }
            # توقيع الناشر (موجة 32): الباطل مرفوض دايماً في الوضع
            # الصارم؛ غير الموقع/غير الموثوق حسب إعداد الثقة.
            if isinstance(item.get("signature"), (dict, str)):
                entry["signature"] = item["signature"]
                if item.get("signer"):
                    entry["signer"] = item["signer"]
            status = verify_entry(entry)
            entry["signed"] = status["signed"]
            entry["signature_valid"] = status["valid"]
            entry["signer_fingerprint"] = status["fingerprint"]
            entry["signer_public_key"] = status["public_key"]
            entry["trusted"] = bool(
                status["signed"] and status["valid"]
                and status["public_key"] in self.trusted_keys) \
                if self.trusted_keys else None
            if status["signed"] and not status["valid"] \
                    and self.strict_signatures:
                raise SahlError(
                    f"توقيع حزمة «{name}» {version} باطل "
                    f"({status['error']}) — الفهرس أو الحزمة اتعبث "
                    "فيهم، واترفضت القراءة كلها")
            if self.require_signed and self.strict_signatures:
                if not status["signed"]:
                    raise SahlError(
                        f"حزمة «{name}» {version} غير موقعة والسجل "
                        "مطلوب موقع (--require-signed) — التثبيت "
                        "اترفض")
                if self.trusted_keys and not entry["trusted"]:
                    raise SahlError(
                        f"حزمة «{name}» {version} موقعة بمفتاح غير "
                        f"موثوق ({status['fingerprint']}) — ضيف "
                        "مفتاح الناشر بـ--trusted-key لو واثق فيه")
            elif self.trusted_keys and status["signed"] \
                    and status["valid"] and not entry["trusted"]:
                self.warnings.append(
                    f"حزمة «{name}» {version} موقعة بمفتاح غير "
                    f"موثوق ({status['fingerprint']})")
            entries.append(entry)
        self._entries = entries
        return entries

    def list_packages(self, all_versions=False, refresh=False):
        """الحزم مرتبة بالاسم؛ افتراضياً أحدث إصدار من كل حزمة بس."""
        entries = self.entries(refresh=refresh)
        if all_versions:
            return sorted(entries, key=lambda e: (
                e["name"].lower(), _version_key(e["version"])))
        latest = {}
        for entry in entries:
            if entry.get("yanked"):
                continue            # المسحوب مبيظهرش كأحدث (موجة 17)
            current = latest.get(entry["name"])
            if current is None or _version_key(entry["version"]) > \
                    _version_key(current["version"]):
                latest[entry["name"]] = entry
        return [latest[name] for name in sorted(latest, key=str.lower)]

    def search(self, query, refresh=False):
        """بحث بالاسم/الوصف/الكلمات المفتاحية/المؤلف، الأقرب الأول."""
        needle = normalize_search((query or "").strip())
        if not needle:
            return self.list_packages(refresh=refresh)
        tokens = needle.split()
        scored = []
        for entry in self.list_packages(refresh=refresh):
            name = normalize_search(entry["name"])
            haystack = normalize_search(" ".join(
                [entry["name"], entry["description"], entry["author"]]
                + entry["keywords"]))
            if not all(token in haystack for token in tokens):
                continue
            score = (0 if name == needle else
                     1 if name.startswith(needle) else
                     2 if needle in name else 3)
            scored.append((score, name, entry))
        return [e for _s, _n, e in sorted(scored)]

    def get(self, name, version=None, refresh=False):
        """عنصر حزمة بإصدار/قيد محدد، أو أحدث إصدار غير مسحوب.

        ``version`` ممكن يكون قيداً (^1.2، ~1.2، >=1.0 <2.0، 1.x).
        إصدار دقيق مسحوب (yanked) بيترجع بتحذير صريح، لكن القيود
        والأحدث بيستبعدوا المسحوب دايماً.
        """
        # صيغة name@constraint في الاسم نفسه
        if "@" in str(name) and version is None:
            name, _, version = str(name).partition("@")
            version = version or None
        exact = bool(version) and re.match(
            r"^\d+\.\d+\.\d+(?:-[\w.]+)?$", str(version))
        matches = []
        for entry in self.entries(refresh=refresh):
            if entry["name"] != name:
                continue
            if exact:
                if entry["version"] == version:
                    matches.append(entry)
            elif not entry.get("yanked") and \
                    satisfies(entry["version"], version):
                matches.append(entry)
        if not matches:
            available = sorted({e["name"] for e in self.entries()})
            hint = ("المتاح: " + "، ".join(available)) if available \
                else "الفهرس فاضي"
            want = f" إصدار/قيد {version}" if version else ""
            raise SahlError(
                f"حزمة «{name}»{want} مش في فهرس السجل — {hint}")
        chosen = max(matches, key=lambda e: _version_key(e["version"]))
        if chosen.get("yanked"):
            self.warnings.append(
                f"حزمة «{name}» {chosen['version']} مسحوبة (yanked) "
                "من السجل — اتثبتت لأنك طلبت الإصدار ده بالضبط")
        if chosen.get("deprecated"):
            self.warnings.append(
                f"حزمة «{name}» مهجورة: {chosen['deprecated']}")
        return chosen

    def info(self, name, refresh=False):
        """كل إصدارات حزمة + أحدثها + تبعياته (لأمر registry info)."""
        versions = sorted(
            (e for e in self.entries(refresh=refresh)
             if e["name"] == name),
            key=lambda e: _version_key(e["version"]), reverse=True)
        if not versions:
            raise SahlError(f"حزمة «{name}» مش في فهرس السجل")
        latest = next((e for e in versions if not e.get("yanked")), None)
        return {"ok": True, "command": "registry info", "name": name,
                "latest": latest["version"] if latest else None,
                "versions": versions}

    def outdated(self, project=".", refresh=False):
        """حزم المشروع المسجلة في sahl.json مقابل أحدث إصدار بالسجل."""
        config_path = os.path.join(os.path.abspath(project), "sahl.json")
        try:
            with open(config_path, encoding="utf-8") as f:
                config = json.load(f)
        except (OSError, ValueError) as e:
            raise SahlError(f"مش قادر أقرا sahl.json المشروع: {e}")
        packages = config.get("packages") if isinstance(config, dict) \
            else None
        rows = []
        for name, record in sorted((packages or {}).items()):
            current = record.get("version") if isinstance(record, dict) \
                else str(record)
            try:
                latest = self.get(name, refresh=refresh)["version"]
            except SahlError:
                rows.append({"name": name, "current": current,
                             "latest": None, "outdated": False,
                             "note": "مش في فهرس السجل ده"})
                continue
            rows.append({"name": name, "current": current,
                         "latest": latest,
                         "outdated": _version_key(latest) >
                         _version_key(current or "0.0.0")})
        return {"ok": True, "command": "registry outdated",
                "project": os.path.abspath(project), "packages": rows,
                "outdated_count": sum(1 for r in rows if r["outdated"])}

    def resolve_plan(self, name, version=None, refresh=False):
        """خطة تثبيت بتبعيات متعدية: [عناصر بترتيب التثبيت، الأساسي آخراً].

        كشف دورات وتعاوض قيود صريح؛ نفس الحزمة بقيدين لازم إصدار
        واحد يحقق الاتنين وإلا خطأ بيقول القيود.
        """
        constraints = {}
        chosen = {}
        order = []

        def visit(pkg, constraint, chain):
            if pkg in chain:
                raise SahlError(
                    "دورة تبعيات في السجل: " + " -> ".join(chain + [pkg]))
            constraints.setdefault(pkg, [])
            if constraint and constraint not in constraints[pkg]:
                constraints[pkg].append(constraint)
            # اختر أعلى إصدار يحقق كل القيود المعروفة لحد دلوقتي
            entry = None
            candidates = [e for e in self.entries(refresh=refresh)
                          if e["name"] == pkg and not e.get("yanked")
                          and all(satisfies(e["version"], c)
                                  for c in constraints[pkg])]
            exact = [e for e in self.entries(refresh=refresh)
                     if e["name"] == pkg and constraint
                     and e["version"] == constraint]
            if exact and len(constraints[pkg]) == 1:
                candidates = exact
            if not candidates:
                raise SahlError(
                    f"مفيش إصدار من «{pkg}» يحقق القيود: "
                    + "، ".join(constraints[pkg] or ["(أي)"]))
            entry = max(candidates,
                        key=lambda e: _version_key(e["version"]))
            if chosen.get(pkg, {}).get("version") == entry["version"]:
                return
            chosen[pkg] = entry
            for dep, dep_constraint in entry["dependencies"].items():
                visit(dep, dep_constraint, chain + [pkg])
            if pkg not in order:
                order.append(pkg)

        visit(name, version, [])
        # إعادة تحقق أخيرة: قيود اتضافت بعد الاختيار ممكن تبطله
        for pkg, entry in chosen.items():
            if not all(satisfies(entry["version"], c)
                       for c in constraints[pkg]):
                raise SahlError(
                    f"تعارض قيود على «{pkg}»: "
                    + "، ".join(constraints[pkg]))
        return [chosen[pkg] for pkg in order]

    # ---------- تنزيل وتثبيت ----------
    def _artifact_bytes(self, entry):
        """بايتات الحزمة بعد التحقق من البصمة (من الكاش لو موجودة)."""
        cache_path = os.path.join(self.cache_dir, "artifacts",
                                  entry["sha256"] + ".sahlpkg")
        if os.path.isfile(cache_path):
            with open(cache_path, "rb") as f:
                data = f.read()
            if _sha256(data) == entry["sha256"]:
                return data, True
            os.remove(cache_path)   # كاش تالف: يتشال ويتنزل من جديد
        url = entry["url"]
        local_index = _local_path(self.source)
        if _is_https(url):
            data = self._fetch(url, MAX_PACKAGE_BYTES)
        elif _is_https(self.source):
            resolved = urllib.parse.urljoin(self.source, url)
            if not _is_https(resolved):
                raise SahlError(
                    f"رابط حزمة «{entry['name']}» مش HTTPS: {resolved}")
            data = self._fetch(resolved, MAX_PACKAGE_BYTES)
        else:
            path = _local_path(url)
            if not os.path.isabs(path):
                base = os.path.dirname(os.path.abspath(local_index))
                path = os.path.join(base, path)
            if not os.path.isfile(path):
                raise SahlError(f"ملف الحزمة مش موجود: {path}")
            if os.path.getsize(path) > MAX_PACKAGE_BYTES:
                raise SahlError("ملف الحزمة أكبر من 50MB")
            with open(path, "rb") as f:
                data = f.read()
        actual = _sha256(data)
        if actual != entry["sha256"]:
            raise SahlError(
                f"بصمة حزمة «{entry['name']}» {entry['version']} مش "
                f"مطابقة للفهرس (متوقع {entry['sha256'][:12]}…، "
                f"وصل {actual[:12]}…) — التثبيت اترفض ومفيش حاجة "
                f"اتكتبت")
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        tmp = cache_path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, cache_path)
        return data, False

    def add(self, name, project=".", version=None, refresh=False):
        """ينزل (أو من الكاش) ويتحقق ويثبت في libs/ المشروع،
        بتبعياته المتعدية الأول (موجة 17).

        يرجع dict بتاع ``add_package`` + registry/sha256/from_cache
        + dependencies (اللي اتثبت قبلها).
        """
        if "@" in str(name) and version is None:
            name, _, version = str(name).partition("@")
            version = version or None
        plan = self.resolve_plan(name, version=version, refresh=refresh)
        installed_deps = []
        added = None
        for entry in plan:
            added = self._add_entry(entry, project)
            if entry["name"] != name:
                installed_deps.append(
                    {"name": entry["name"], "version": entry["version"]})
        added["dependencies"] = installed_deps
        added["warnings"] = list(self.warnings)
        return added

    def _add_entry(self, entry, project="."):
        data, from_cache = self._artifact_bytes(entry)
        cache_path = os.path.join(self.cache_dir, "artifacts",
                                  entry["sha256"] + ".sahlpkg")
        manifest = read_package(cache_path)     # بصمات الملفات الداخلية
        if manifest["name"] != entry["name"] or \
                manifest["version"] != entry["version"]:
            raise SahlError(
                f"الحزمة اللي وصلت «{manifest['name']}» "
                f"{manifest['version']} مش «{entry['name']}» "
                f"{entry['version']} اللي في الفهرس — التثبيت اترفض")
        added = add_package(cache_path, project)
        # سجل المصدر والبصمة جنب تسجيل الحزمة في sahl.json
        config_path = os.path.join(os.path.abspath(project), "sahl.json")
        if os.path.isfile(config_path):
            with open(config_path, encoding="utf-8") as f:
                config = json.load(f)
            record = config.get("packages", {}).get(entry["name"])
            if isinstance(record, dict):
                record["registry"] = self.source
                record["sha256"] = entry["sha256"]
                if entry.get("signed"):
                    record["signer"] = entry.get("signer_fingerprint")
                    record["signer_public_key"] = \
                        entry.get("signer_public_key")
                with open(config_path, "w", encoding="utf-8") as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)
                    f.write("\n")
        added.update({"registry": self.source,
                      "sha256": entry["sha256"],
                      "signed": bool(entry.get("signed")),
                      "signer": entry.get("signer_fingerprint"),
                      "trusted": entry.get("trusted"),
                      "from_cache": from_cache,
                      "size_bytes": len(data)})
        return added


def _format_entry(entry):
    line = f"  {entry['name']} {entry['version']}"
    if entry.get("signed"):
        mark = "موقعة" + (" موثوقة" if entry.get("trusted") else "")
        line += f" [{mark} {entry.get('signer_fingerprint') or ''}]"
    if entry["license"]:
        line += f" [{entry['license']}]"
    if entry["description"]:
        line += f" — {entry['description']}"
    return line


def _sign_index_file(index_path, seed, name=None, version=None):
    """يوقع عناصر فهرس محلي في مكانه (كتابة ذرية) ويرجع تقريراً."""
    local = _local_path(index_path or "")
    if local is None:
        raise SahlError(
            "التوقيع على فهرس محلي بس — نزّل الفهرس، وقّعه، "
            "وبعدين ارفعه")
    if not os.path.isfile(local):
        raise SahlError(f"ملف فهرس السجل مش موجود: {local}")
    with open(local, encoding="utf-8") as f:
        index = json.load(f)
    raw = index.get("packages") if isinstance(index, dict) else index
    if not isinstance(raw, list):
        raise SahlError('فهرس السجل لازم فيه قائمة "packages"')
    signed = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        if name and item.get("name") != name:
            continue
        if version and str(item.get("version")) != str(version):
            continue
        sign_entry(item, seed)
        signed.append({"name": item.get("name"),
                       "version": item.get("version")})
    if not signed:
        want = f" «{name}»" if name else ""
        raise SahlError(f"مفيش عناصر مطابقة للتوقيع{want} في الفهرس")
    tmp = local + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, local)
    pub = signing.public_key(seed)
    return {"ok": True, "command": "registry sign",
            "index": os.path.abspath(local), "signed": signed,
            "count": len(signed),
            "public_key": signing.to_hex(pub),
            "fingerprint": signing.fingerprint(pub)}


def main_registry(args):
    """تنفيذ أوامر ``registry`` من CLI (list/search/add/info/
    outdated + keygen/sign/verify موجة 32)."""
    import sys
    as_json = getattr(args, "json", False)
    if args.registry_cmd == "keygen":
        info = write_key_file(
            getattr(args, "out", None) or "sahl-registry-key.json",
            force=getattr(args, "force", False))
        if as_json:
            print(json.dumps(dict(info, ok=True,
                                  command="registry keygen"),
                             ensure_ascii=False, indent=2))
        else:
            print(f"اتولد مفتاح ناشر: {info['path']} (خاص، 0600)")
            print(f"المفتاح العام: {info['public_key']}")
            print(f"البصمة: {info['fingerprint']} — شارك العام بس، "
                  "الخاص مبيتشاركش أبداً")
        return 0
    if args.registry_cmd == "sign":
        source = args.index or os.environ.get("SAHL_REGISTRY_INDEX") \
            or "registry.json"
        seed = load_key_file(args.key)
        report = _sign_index_file(source, seed,
                                  name=getattr(args, "name", None),
                                  version=getattr(args, "version", None))
        if as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            for item in report["signed"]:
                print(f"اتوقعت «{item['name']}» {item['version']}")
            print(f"الموقّع: {report['fingerprint']} "
                  f"({report['count']} عنصر في {report['index']})")
        return 0
    source = args.index or os.environ.get("SAHL_REGISTRY_INDEX") or (
        "registry.json" if os.path.isfile("registry.json") else None)
    client = RegistryClient(
        source, cache_dir=args.cache_dir,
        trusted_keys=getattr(args, "trusted_key", None) or [],
        require_signed=getattr(args, "require_signed", False),
        strict_signatures=args.registry_cmd != "verify")

    def warn():
        for warning in client.warnings:
            print("تحذير:", warning, file=sys.stderr)

    if args.registry_cmd == "verify":
        rows = []
        bad = 0
        for entry in client.entries(refresh=args.refresh):
            if not entry["signed"]:
                state = "غير موقعة"
                if client.require_signed:
                    bad += 1
            elif not entry["signature_valid"]:
                state, bad = "توقيع باطل", bad + 1
            elif client.trusted_keys and not entry["trusted"]:
                state = "موقعة بمفتاح غير موثوق"
                if client.require_signed:
                    bad += 1
            elif entry["trusted"]:
                state = "موقعة موثوقة"
            else:
                state = "موقعة"
            rows.append({"name": entry["name"],
                         "version": entry["version"], "state": state,
                         "signed": entry["signed"],
                         "valid": entry["signature_valid"],
                         "trusted": entry["trusted"],
                         "signer": entry["signer_fingerprint"]})
        warn()
        report = {"ok": bad == 0, "command": "registry verify",
                  "index": source, "packages": rows,
                  "bad_count": bad,
                  "require_signed": client.require_signed}
        if as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            for row in rows:
                signer = f" ({row['signer']})" if row["signer"] else ""
                print(f"  {row['name']} {row['version']} — "
                      f"{row['state']}{signer}")
            print(f"النتيجة: {'سليم' if bad == 0 else f'{bad} مشكلة'}"
                  f" من {len(rows)} عنصر")
        return 0 if bad == 0 else 1
    if args.registry_cmd == "add":
        added = client.add(args.name, project=args.project,
                           version=args.version, refresh=args.refresh)
        warn()
        if as_json:
            report = {k: v for k, v in added.items() if k != "manifest"}
            print(json.dumps(dict(report, ok=True,
                                  command="registry add"),
                             ensure_ascii=False, indent=2))
            return 0
        for dep in added.get("dependencies") or []:
            print(f"  تبعية: {dep['name']} {dep['version']}")
        print(f"اتثبتت «{added['name']}» {added['version']} من السجل "
              f"في {added['dir']} "
              f"({added['size_bytes'] / 1024:.1f}KB، "
              f"sha256:{added['sha256'][:12]}…"
              f"{'، من الكاش' if added['from_cache'] else ''})")
        print(f"استخدمها: {added['import_line']}")
        return 0
    if args.registry_cmd == "info":
        report = client.info(args.name, refresh=args.refresh)
        warn()
        if as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"{report['name']} — أحدث إصدار: {report['latest']}")
            for entry in report["versions"]:
                marks = (" [مسحوب]" if entry.get("yanked") else "") + \
                    (f" [مهجور: {entry['deprecated']}]"
                     if entry.get("deprecated") else "")
                deps = (" — تبعيات: " + "، ".join(
                    f"{k}@{v}" if v else k
                    for k, v in entry["dependencies"].items())
                    if entry["dependencies"] else "")
                print(_format_entry(entry) + marks + deps)
        return 0
    if args.registry_cmd == "outdated":
        report = client.outdated(args.project, refresh=args.refresh)
        warn()
        if as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        elif not report["packages"]:
            print("مفيش حزم سجل مسجلة في المشروع")
        else:
            for row in report["packages"]:
                state = (f"فيه أحدث: {row['latest']}" if row["outdated"]
                         else row.get("note") or "محدثة")
                print(f"  {row['name']} {row['current']} — {state}")
            print(f"القديمة: {report['outdated_count']}"
                  f"/{len(report['packages'])}")
        return 0
    if args.registry_cmd == "list":
        found = client.list_packages(all_versions=args.all_versions,
                                     refresh=args.refresh)
    elif args.registry_cmd == "search":
        found = client.search(args.query, refresh=args.refresh)
    else:                                   # argparse بيمنع ده
        raise SahlError(f"أمر سجل مش معروف: {args.registry_cmd}")
    warn()
    if as_json:
        print(json.dumps(found, ensure_ascii=False, indent=2))
    elif not found:
        print("مفيش حزم مطابقة في فهرس السجل")
    else:
        for entry in found:
            print(_format_entry(entry))
        print(f"الإجمالي: {len(found)} حزمة")
    return 0
