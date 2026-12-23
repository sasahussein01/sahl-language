#!/usr/bin/env python3
# اختبارات wave1.1: سجل حزم + مصمم بصري + كاش تزايدي أسرع
# شغلها: python3 tests/test_wave11_tools.py
import hashlib
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import designer as DS
from sahl_lang import registry as RG
from sahl_lang.cache import BuildCache
from sahl_lang.cli import main as cli_main
from sahl_lang.errors import SahlError
from sahl_lang.packages import publish_package
from sahl_lang.project import check_target

passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


def raises(fn, needle=""):
    try:
        fn()
    except SahlError as e:
        assert needle in str(e), f"{needle!r} not in {e}"
        return
    raise AssertionError("كان لازم يرمي SahlError")


def _make_lib(root, name="maps-lib", version="1.2.0"):
    lib = os.path.join(root, f"{name}-{version}-src")
    os.makedirs(lib, exist_ok=True)
    with open(os.path.join(lib, "main.sahl"), "w", encoding="utf-8") as f:
        f.write('دالة تحية() { رجع "أهلا" }\n')
    pkg, _manifest = publish_package(
        lib, out=os.path.join(root, f"{name}-{version}.sahlpkg"),
        name=name, version=version)
    return pkg


def _index_file(root, entries):
    path = os.path.join(root, "registry.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"packages": entries}, f, ensure_ascii=False)
    return path


def _entry(pkg_path, name="maps-lib", version="1.2.0", **extra):
    data = open(pkg_path, "rb").read()
    entry = {"name": name, "version": version,
             "description": "أدوات خرائط وموقع", "author": "فريق سهل",
             "license": "MIT", "keywords": ["خرائط", "maps"],
             "url": os.path.basename(pkg_path),
             "sha256": hashlib.sha256(data).hexdigest()}
    entry.update(extra)
    return entry


def _project(root):
    proj = os.path.join(root, "myapp")
    os.makedirs(os.path.join(proj, "src"))
    with open(os.path.join(proj, "sahl.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "myapp"}, f)
    with open(os.path.join(proj, "src", "main.sahl"), "w",
              encoding="utf-8") as f:
        f.write('تطبيق "تجربة" {\n    بطاقة { عنوان "أهلا" }\n}\n')
    return proj


# ---------- سجل: فهرس محلي ----------
def _registry_local():
    root = tempfile.mkdtemp()
    pkg = _make_lib(root)
    pkg_old = _make_lib(root, version="1.0.0")
    other = _make_lib(root, name="charts", version="0.3.0")
    index = _index_file(root, [_entry(pkg_old, version="1.0.0"),
                               _entry(pkg), _entry(other, name="charts",
                                                   version="0.3.0",
                                                   description="رسوم",
                                                   keywords=["charts"])])
    client = RG.RegistryClient(index, cache_dir=os.path.join(root, "cache"))
    eq([e["name"] for e in client.list_packages()], ["charts", "maps-lib"])
    eq(client.list_packages()[1]["version"], "1.2.0")     # الأحدث بس
    eq(len(client.list_packages(all_versions=True)), 3)
    eq([e["name"] for e in client.search("خرائط")], ["maps-lib"])
    eq([e["name"] for e in client.search("MAPS")], ["maps-lib"])
    eq(client.search("مش-موجودة"), [])
    eq(client.get("maps-lib")["version"], "1.2.0")
    eq(client.get("maps-lib", "1.0.0")["version"], "1.0.0")
    raises(lambda: client.get("nope"), "مش في فهرس السجل")
    # تثبيت فعلي: libs/ + تسجيل مصدر وبصمة في sahl.json
    proj = _project(root)
    added = client.add("maps-lib", proj)
    eq(added["version"], "1.2.0")
    assert not added["from_cache"]
    assert os.path.isfile(os.path.join(proj, "libs", "maps-lib", "main.sahl"))
    config = json.load(open(os.path.join(proj, "sahl.json"), encoding="utf-8"))
    record = config["packages"]["maps-lib"]
    eq(record["registry"], index)
    eq(record["sha256"], _entry(pkg)["sha256"])
    # إعادة الإضافة من كاش الحزم حتى لو ملف الحزمة الأصلي اتشال
    os.remove(pkg)
    os.makedirs(os.path.join(root, "second"), exist_ok=True)
    proj2 = _project(os.path.join(root, "second"))
    added2 = RG.RegistryClient(
        index, cache_dir=os.path.join(root, "cache")).add("maps-lib", proj2)
    assert added2["from_cache"]
check("سجل محلي: list/search/get/add + كاش حزم", _registry_local)


def _registry_rejects():
    root = tempfile.mkdtemp()
    pkg = _make_lib(root)
    proj = _project(root)
    # بصمة غلط: رفض كامل، مفيش libs ومفيش كاش ملوث
    bad = _entry(pkg, sha256="0" * 64)
    client = RG.RegistryClient(_index_file(root, [bad]),
                               cache_dir=os.path.join(root, "c1"))
    raises(lambda: client.add("maps-lib", proj), "مش مطابقة للفهرس")
    assert not os.path.exists(os.path.join(proj, "libs"))
    assert not os.path.exists(os.path.join(root, "c1", "artifacts",
                                           "0" * 64 + ".sahlpkg"))
    # بصمة ناقصة/رابط http/فهرس http/تكرار: كلها مرفوضة صراحة
    no_sha = _entry(pkg)
    del no_sha["sha256"]
    raises(lambda: RG.RegistryClient(
        _index_file(root, [no_sha])).entries(), "البصمة إلزامية")
    raises(lambda: RG.RegistryClient(_index_file(
        root, [_entry(pkg, url="http://example.com/x.sahlpkg")])).entries(),
        "http مكشوف")
    raises(lambda: RG.RegistryClient("http://example.com/index.json"),
           "HTTPS")
    raises(lambda: RG.RegistryClient(_index_file(
        root, [_entry(pkg), _entry(pkg)])).entries(), "مكررة")
    raises(lambda: RG.RegistryClient(
        os.path.join(root, "nope.json")).entries(), "مش موجود")
    # manifest الحزمة مش مطابق للفهرس رغم صحة البصمة
    lying = _entry(pkg, name="other-lib")
    raises(lambda: RG.RegistryClient(
        _index_file(root, [lying]),
        cache_dir=os.path.join(root, "c2")).add("other-lib", proj),
        "مش «other-lib»")
check("سجل: بصمة غلط/http/تكرار/كذب manifest = رفض من غير كتابة",
      _registry_rejects)


def _registry_https():
    root = tempfile.mkdtemp()
    pkg = _make_lib(root)
    entry = _entry(pkg, url="pkgs/maps-lib-1.2.0.sahlpkg")   # نسبي للفهرس
    index_bytes = json.dumps({"packages": [entry]}).encode()
    pkg_bytes = open(pkg, "rb").read()
    calls = []

    def opener(url):
        calls.append(url)
        if url.endswith("index.json"):
            return index_bytes
        assert url == "https://example.com/reg/pkgs/maps-lib-1.2.0.sahlpkg", url
        return pkg_bytes

    cache = os.path.join(root, "cache")
    client = RG.RegistryClient("https://example.com/reg/index.json",
                               cache_dir=cache, opener=opener)
    proj = _project(root)
    added = client.add("maps-lib", proj)
    eq(added["version"], "1.2.0")
    # عميل جديد: الفهرس من الكاش (من غير أي نداء) والحزمة من الكاش
    calls.clear()

    def dead_opener(url):
        raise SahlError("شبكة واقعة")

    offline = RG.RegistryClient("https://example.com/reg/index.json",
                                cache_dir=cache, opener=dead_opener)
    eq([e["name"] for e in offline.list_packages()], ["maps-lib"])
    eq(offline.warnings, [])                # كاش طازة: مش تحذير
    # كاش قديم + شبكة واقعة = استخدام مع تحذير صريح
    stale = RG.RegistryClient("https://example.com/reg/index.json",
                              cache_dir=cache, opener=dead_opener, max_age=0)
    eq([e["name"] for e in stale.list_packages(refresh=True)], ["maps-lib"])
    assert stale.warnings and "كاش" in stale.warnings[0]
    # من غير كاش خالص والشبكة واقعة = خطأ صريح
    raises(lambda: RG.RegistryClient(
        "https://example.com/reg/index.json",
        cache_dir=os.path.join(root, "empty"),
        opener=dead_opener).entries(), "شبكة واقعة")
check("سجل HTTPS: رابط نسبي + كاش فهرس/حزم + سقوط شبكة", _registry_https)


def _registry_cli():
    root = tempfile.mkdtemp()
    pkg = _make_lib(root)
    index = _index_file(root, [_entry(pkg)])
    proj = _project(root)
    cache = os.path.join(root, "cache")
    out = io.StringIO()
    with redirect_stdout(out):
        eq(cli_main(["registry", "list", "--index", index,
                     "--cache-dir", cache]), 0)
        eq(cli_main(["registry", "search", "خرائط", "--index", index,
                     "--cache-dir", cache, "--json"]), 0)
        eq(cli_main(["registry", "add", "maps-lib", proj,
                     "--index", index, "--cache-dir", cache]), 0)
    assert "maps-lib 1.2.0" in out.getvalue()
    assert os.path.isdir(os.path.join(proj, "libs", "maps-lib"))
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        eq(cli_main(["registry", "add", "nope", proj, "--index", index,
                     "--cache-dir", cache]), 1)
check("CLI registry list/search/add", _registry_cli)


# ---------- مصمم بصري ----------
def _designer_export():
    components = [{"type": kind} for kind in DS.COMPONENTS] + [
        {"type": "button", "label": 'زر "خطر" \\ سطر\nجديد',
         "icon": "bad icon!"},
        {"type": "input", "var": "زر"},               # محجوزة -> بديل
        {"type": "input", "var": "حقل_الاسم"},
        {"type": "input", "var": "حقل_الاسم"},       # مكررة -> _2
        {"type": "progress", "value": 999, "var": "تقدمي"},
        {"type": "spacer", "value": -5},
    ]
    code = DS.export_sahl(components, 'تطبيق "تجربة"')
    assert code.count("بطاقة {") == 2                 # card فتحت التانية
    assert "شريط_تقدم(100)" in code and "مسافة 0" in code
    assert "حقل_الاسم_2" in code
    path = os.path.join(tempfile.mkdtemp(), "main.sahl")
    open(path, "w", encoding="utf-8").write(code)
    _t, _p, errors = check_target(path)               # تحليل + دلالي
    eq(errors, [])
    eq(DS.export_sahl([], "فاضي").count("بطاقة {"), 1)
    raises(lambda: DS.export_sahl([{"type": "video"}]), "مش معروف")
    raises(lambda: DS.export_sahl("مش قائمة"), "قائمة")
check("مصمم: تصدير كل الأنواع + هروب/تفريد + فحص دلالي", _designer_export)


def _designer_html_and_cli():
    page = DS.generate_designer_html("تطبيقي")
    for needle in ("dragstart", "dragover", "drop", 'id="palette"',
                   'id="canvas"', 'id="export"', "downloadSahl",
                   "importJson", "بطاقة جديدة", 'dir="rtl"'):
        assert needle in page, needle
    assert "http://" not in page and "https://" not in page   # مستقل تماماً
    assert "<script src" not in page and "<link" not in page
    root = tempfile.mkdtemp()
    html_out = os.path.join(root, "designer.html")
    design = os.path.join(root, "design.json")
    json.dump({"app_name": "من التصميم",
               "components": DS.default_components()},
              open(design, "w", encoding="utf-8"), ensure_ascii=False)
    sahl_out = os.path.join(root, "src", "main.sahl")
    with redirect_stdout(io.StringIO()):
        eq(cli_main(["designer", "-o", html_out, "--app-name", "تطبيقي"]), 0)
        eq(cli_main(["designer", "--from-json", design, "-o", sahl_out]), 0)
    assert os.path.getsize(html_out) > 5000
    _t, _p, errors = check_target(sahl_out)
    eq(errors, [])
    assert 'تطبيق "من التصميم"' in open(sahl_out, encoding="utf-8").read()
check("مصمم: HTML مستقل سحب/إفلات + CLI توليد وتصدير JSON",
      _designer_html_and_cli)


# ---------- كاش تزايدي wave1.1 ----------
def _cache_fast_path():
    root = tempfile.mkdtemp()
    src = os.path.join(root, "main.sahl")
    open(src, "w", encoding="utf-8").write("اطبع 1\n")
    BuildCache(root).record("check")
    record = json.load(open(os.path.join(root, ".sahl-cache", "cache.json"),
                            encoding="utf-8"))
    entry = record["steps"]["check"]["sources"][os.path.abspath(src)]
    assert entry["sha256"] and entry["size"] and entry["mtime_ns"]
    assert BuildCache(root).plan("check")["fresh"]
    # لمس الملف (mtime جديد، نفس المحتوى) لسه fresh بالتهشيم
    st = os.stat(src)
    os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
    assert BuildCache(root).plan("check")["fresh"]
    # تغيير حقيقي بيتلقط
    open(src, "w", encoding="utf-8").write("اطبع 2\n")
    plan = BuildCache(root).plan("check")
    assert not plan["fresh"] and plan["changed"]
    # تسجيل قديم الصيغة {مسار: بصمة} لسه شغال
    BuildCache(root).record("check")
    cache_file = os.path.join(root, ".sahl-cache", "cache.json")
    data = json.load(open(cache_file, encoding="utf-8"))
    data["steps"]["check"]["sources"] = {
        p: e["sha256"] for p, e in
        data["steps"]["check"]["sources"].items()}
    json.dump(data, open(cache_file, "w", encoding="utf-8"))
    assert BuildCache(root).plan("check")["fresh"]
check("كاش: stat سريع/لمس/تغيير/صيغة قديمة", _cache_fast_path)


def _cache_strict_tradeoff():
    # المقايضة الموثقة: نفس الحجم + نفس mtime_ns بالضبط
    root = tempfile.mkdtemp()
    src = os.path.join(root, "main.sahl")
    open(src, "w", encoding="utf-8").write("اطبع 1\n")
    BuildCache(root).record("check")
    st = os.stat(src)
    open(src, "w", encoding="utf-8").write("اطبع 2\n")   # نفس الحجم
    os.utime(src, ns=(st.st_atime_ns, st.st_mtime_ns))   # ونفس mtime
    assert BuildCache(root).plan("check")["fresh"]       # مسار سريع
    strict = BuildCache(root, strict_hash=True).plan("check")
    assert not strict["fresh"] and strict["changed"]     # صارم بيهشّم
check("كاش: مقايضة المسار السريع وstrict_hash بيكشفها",
      _cache_strict_tradeoff)


print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
