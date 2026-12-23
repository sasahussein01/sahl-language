#!/usr/bin/env python3
# اختبارات جسور AndroidX (CameraX/Media3/Room/WorkManager) — أوفلاين
# بالكامل (مفيش شبكة هنا). البرهان الشبكي الحقيقي موثق في
# examples/androidx-proof/README.md: تنزيل الإصدارات المثبّتة من
# Google Maven وبناء APK وفحص الـdex. لو الـAPK الحقيقي موجود
# محلياً الاختبار الأخير بيفحصه، ولو مش موجود بيتخطى بصراحة.
# شغلها: python3 tests/test_androidx_bridges.py
import io
import json
import os
import sys
import tempfile
import types
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang import androidx_bridges as B
from sahl_lang import deps as D
from sahl_lang import project as P
from sahl_lang.builtins import make_builtins
from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError

ROOT = os.path.join(os.path.dirname(__file__), "..")
EXAMPLE = os.path.join(ROOT, "examples", "androidx-proof")
PROOF_APK = os.path.join(EXAMPLE, "build", "AndroidXProof.apk")

passed = failed = skipped = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def skip(name, why):
    global skipped
    skipped += 1
    print(f"  ○ {name} — اتخطى: {why}")


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


SRC = (
    'تطبيق "x" {\n'
    '    متغير ك = كاميرا_احترافية("خلفية")\n'
    '    زر "صور" { التقط_صورة(ك, دالة(مسار) { اطبع(مسار) }) }\n'
    '    زر "بدل" { بدل_كاميرا(ك) }\n'
    '    زر "كشاف" { كشاف_كاميرا(ك, صح) }\n'
    '    متغير م = مشغل_احترافي("https://example.com/v.mp4")\n'
    '    زر "شغل" { شغل_مشغل(م) }\n'
    '    زر "اوقف" { اوقف_مشغل(م) }\n'
    '    متغير ق = قاعدة_روم("بياناتي")\n'
    '    روم_احفظ(ق, "اسم", "مصطفى")\n'
    '    اطبع(روم_اقرا(ق, "اسم"))\n'
    '    اطبع(روم_الكل(ق))\n'
    '    عمل_وورك("تذكير", 60, "عنوان", "نص")\n'
    '    عمل_وورك_دوري("يومي", 60, "عنوان", "نص")\n'
    '    الغ_وورك("تذكير")\n'
    '}\n')


# ---------- كتالوج التبعيات ----------
def _catalog():
    for name, coord in (
            ("camerax", "androidx.camera:camera-camera2"),
            ("media3", "androidx.media3:media3-exoplayer"),
            ("room", "androidx.room:room-runtime"),
            ("workmanager", "androidx.work:work-runtime")):
        key, entry = D.catalog_lookup(name)
        eq(key, name)
        eq(entry["coordinate"], coord)
        eq(entry["license"], "Apache-2.0")
    # الملاحظات بتسمي الوحدات المطلوبة فعلاً لكل جسر
    assert "camera-view" in D.CATALOG["camerax"]["notes"]
    assert "media3-ui" in D.CATALOG["media3"]["notes"]
    assert "annotation processing" in D.CATALOG["room"]["notes"]
    assert "15 دقيقة" in D.CATALOG["workmanager"]["notes"]
    # إعلان مثبّت من الكتالوج بيتحل لإحداثيات صح
    report = D.parse_dependencies({
        "dependencies": ["androidx.camera:camera-view:"
                         + B.CAMERAX_VERSION,
                         "androidx.media3:media3-ui:"
                         + B.MEDIA3_VERSION,
                         "androidx.room:room-runtime:" + B.ROOM_VERSION,
                         "androidx.work:work-runtime:" + B.WORK_VERSION]})
    eq(report.errors, [])
    eq([d.catalog for d in report.dependencies],
       ["camerax", "media3", "room", "workmanager"])
    assert all(d.pinned for d in report.dependencies)


check("كتالوج: camerax/media3/room/workmanager + وحدات مطلوبة",
      _catalog)


def _example_config():
    cfg = json.load(open(os.path.join(EXAMPLE, "sahl.json"),
                         encoding="utf-8"))
    deps = cfg["dependencies"]
    # كل جسر بوحداته كاملة وبإصدار مثبّت واحد لكل عيلة
    for bridge in B.BRIDGES:
        for coord in bridge["coords"]:
            assert coord in deps, coord
    src = open(os.path.join(EXAMPLE, "src", "main.sahl"),
               encoding="utf-8").read()
    for builtin in ("كاميرا_احترافية", "مشغل_احترافي", "قاعدة_روم",
                    "عمل_وورك"):
        assert builtin in src, builtin


check("مثال androidx-proof: إصدارات مثبّتة + الجسور الأربعة مستخدمة",
      _example_config)


# ---------- كودجين + صلاحيات ----------
def _codegen():
    java, _name, perms = transpile(SRC, "com.example.x")
    for needle in ("com.sahl.deps.SahlCameraX.camera(root",
                   "com.sahl.deps.SahlCameraX.capture(",
                   "com.sahl.deps.SahlCameraX.switchLens(",
                   "com.sahl.deps.SahlCameraX.torch(",
                   "com.sahl.deps.SahlMedia3.player(root",
                   "com.sahl.deps.SahlMedia3.play(",
                   "com.sahl.deps.SahlMedia3.pause(",
                   "com.sahl.deps.SahlRoom.open(",
                   "com.sahl.deps.SahlRoom.put(",
                   "com.sahl.deps.SahlRoom.get(",
                   "com.sahl.deps.SahlRoom.all(",
                   "com.sahl.deps.SahlWork.enqueue(",
                   "com.sahl.deps.SahlWork.periodic(",
                   "com.sahl.deps.SahlWork.cancel("):
        assert needle in java, needle
    assert "android.permission.CAMERA" in perms, perms
    assert "android.permission.INTERNET" in perms, perms
    assert "android.permission.POST_NOTIFICATIONS" in perms, perms


check("كودجين الجسور الأربعة + صلاحيات CAMERA/INTERNET/إشعارات",
      _codegen)


# ---------- مفسر: دلالات رمزية ----------
def _interpreter():
    b = make_builtins(io.StringIO(), lambda *a: None, lambda *a: None)
    cam = b["كاميرا_احترافية"](["خلفية"], 1)
    eq(cam["__camerax"], "خلفية")
    eq(b["بدل_كاميرا"]([cam], 2), "أمامية")
    eq(b["كشاف_كاميرا"]([cam, True], 3), True)
    assert b["التقط_صورة"]([cam], 4).endswith(".jpg")
    player = b["مشغل_احترافي"](["https://example.com/v.mp4"], 5)
    eq(b["قدم_مشغل"]([player, 30], 6), 30)
    eq(b["موضع_مشغل"]([player], 7), 30)
    eq(b["حمل_مشغل"]([player, "https://example.com/w.mp4"], 8),
       "https://example.com/w.mp4")
    db = b["قاعدة_روم"](["اختبار"], 9)
    b["روم_احفظ"]([db, "اسم", "مصطفى"], 10)
    eq(b["روم_اقرا"]([db, "اسم"], 11), "مصطفى")
    eq(b["روم_اقرا"]([db, "مش_موجود", "بديل"], 12), "بديل")
    eq(b["روم_الكل"]([db], 13), {"اسم": "مصطفى"})
    eq(b["روم_امسح"]([db, "اسم"], 14), True)
    eq(b["روم_الكل"]([db], 15), {})
    eq(b["عمل_وورك"](["تذكير", 60, "عنوان", "نص"], 16), "تذكير")
    eq(b["عمل_وورك_دوري"](["يومي", 60, "عنوان", "نص"], 17), "يومي")
    eq(b["الغ_وورك"](["تذكير"], 18), True)
    try:
        b["عمل_وورك_دوري"](["سريع", 5, "عنوان", "نص"], 19)
    except SahlError as e:
        assert "15 دقيقة" in str(e), e
    else:
        raise AssertionError("عمل_وورك_دوري عدى بأقل من 15 دقيقة!")


check("مفسر: كاميرا/مشغل/روم/وورك رمزي + حد 15 دقيقة", _interpreter)


# ---------- كود الجسور Java ----------
def _bridge_java():
    cam = B.CAMERAX_BRIDGE_JAVA
    for needle in ("androidx.camera.view.PreviewView",
                   "ProcessCameraProvider.getInstance(",
                   "bindToLifecycle(", "new Preview.Builder()",
                   "new ImageCapture.Builder()", "takePicture(",
                   "requireLensFacing(", "enableTorch(",
                   "LifecycleRegistry"):
        assert needle in cam, needle
    media = B.MEDIA3_BRIDGE_JAVA
    for needle in ("androidx.media3.ui.PlayerView",
                   "new ExoPlayer.Builder(", "MediaItem.fromUri(",
                   "setUseController(true)", "seekTo(",
                   "getCurrentPosition()", ".release()"):
        assert needle in media, needle
    room = B.ROOM_BRIDGE_JAVA
    for needle in ("extends RoomDatabase", "@Entity(tableName",
                   "@PrimaryKey", "RoomOpenHelper.Delegate",
                   "FrameworkSQLiteOpenHelperFactory",
                   "new InvalidationTracker(", "db.init(config)",
                   "CREATE TABLE IF NOT EXISTS `sahl_kv`"):
        assert needle in room, needle
    # صدق: مفيش ادعاء DAO مولّد — التعليق بيقولها صراحة
    assert "annotation processing" in room
    work = B.WORK_BRIDGE_JAVA + B.WORK_WORKER_JAVA
    for needle in ("OneTimeWorkRequest.Builder(SahlNotifyWorker.class)",
                   "PeriodicWorkRequest.Builder(",
                   "enqueueUniqueWork(", "enqueueUniquePeriodicWork(",
                   "cancelUniqueWork(", "extends Worker",
                   "public SahlNotifyWorker("):
        assert needle in work, needle


check("جسور Java: CameraX/Media3/Room/WorkManager حقيقية", _bridge_java)


# ---------- زرع الجسور / خطأ من غير تبعية ----------
def _fake_resolved(pairs):
    return types.SimpleNamespace(artifacts=[
        types.SimpleNamespace(group=g, artifact=a, runtime=True)
        for g, a in pairs])


def _install():
    with tempfile.TemporaryDirectory() as tmp:
        java, _n, _p = transpile(SRC, "com.example.x")
        all_pairs = [req for bridge in B.BRIDGES
                     for req in bridge["required"]]
        installed = B.install_bridges(java, _fake_resolved(all_pairs), tmp)
        eq(installed, ["camerax", "media3", "room", "workmanager"])
        deps_dir = os.path.join(tmp, "com", "sahl", "deps")
        eq(sorted(os.listdir(deps_dir)),
           ["SahlCameraX.java", "SahlMedia3.java",
            "SahlNotifyWorker.java", "SahlRoom.java", "SahlWork.java"])
        # جسر مش مستخدم مش بيتزرع حتى لو تبعيته مربوطة
        with tempfile.TemporaryDirectory() as tmp2:
            eq(B.install_bridges("class X {}", _fake_resolved(all_pairs),
                                 tmp2), [])
            assert not os.path.exists(os.path.join(tmp2, "com"))


check("install_bridges: بيزرع المستخدم بس لما تبعياته مربوطة", _install)


def _missing_dep_errors():
    # كل جسر لوحده من غير تبعيته = خطأ عربي بالإحداثيات المثبّتة
    cases = [
        ('تطبيق "x" { متغير ك = كاميرا_احترافية() }',
         "كاميرا_احترافية", "androidx.camera:camera-view:"),
        ('تطبيق "x" { متغير م = مشغل_احترافي("https://e.com/v.mp4") }',
         "مشغل_احترافي", "androidx.media3:media3-ui:"),
        ('تطبيق "x" { متغير ق = قاعدة_روم("x") }',
         "قاعدة_روم", "androidx.room:room-runtime:"),
        ('تطبيق "x" { عمل_وورك("w", 5, "t", "b") }',
         "عمل_وورك", "androidx.work:work-runtime:"),
    ]
    for src, builtin, coord in cases:
        java, _n, _p = transpile(src, "com.example.x")
        try:
            B.install_bridges(java, None, tempfile.mkdtemp())
        except SahlError as e:
            assert builtin in str(e), e
            assert coord in str(e), e
            assert "--fetch" in str(e), e
        else:
            raise AssertionError(f"{builtin} عدى من غير تبعية!")
    # تبعية ناقصة جزئياً (كاميرا من غير camera-view) بتتسمى لوحدها
    java, _n, _p = transpile(cases[0][0], "com.example.x")
    partial = _fake_resolved([("androidx.camera", "camera-core"),
                              ("androidx.camera", "camera-camera2"),
                              ("androidx.camera", "camera-lifecycle")])
    try:
        B.install_bridges(java, partial, tempfile.mkdtemp())
    except SahlError as e:
        assert "camera-view" in str(e), e
        assert "camera-core:" not in str(e), e
    else:
        raise AssertionError("كاميرا عدت من غير camera-view!")


check("من غير تبعية = خطأ عربي بالإحداثيات (والناقص بس بيتسمى)",
      _missing_dep_errors)


def _build_missing_dep():
    javac, _kt, _sdk = P.find_toolchain()
    if not os.path.exists(javac):
        raise AssertionError("toolchain مش موجود — الفحص ده محتاجه")
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "src"))
        json.dump({"name": "x", "package": "com.example.x",
                   "entry": "src/main.sahl"},
                  open(os.path.join(tmp, "sahl.json"), "w"))
        with open(os.path.join(tmp, "src", "main.sahl"), "w",
                  encoding="utf-8") as f:
            f.write('تطبيق "x" { متغير ك = كاميرا_احترافية() }\n')
        try:
            P.build_apk(tmp, os.path.join(tmp, "x.apk"))
        except SahlError as e:
            assert "كاميرا_احترافية" in str(e), e
            assert "camera-view" in str(e), e
        else:
            raise AssertionError("البناء عدى من غير تبعية CameraX!")


check("build_apk من غير تبعية CameraX = خطأ عربي قبل javac",
      _build_missing_dep)


# ---------- برهان حقيقي (لو الـAPK موجود محلياً) ----------
if os.path.isfile(PROOF_APK):
    def _proof_apk():
        with zipfile.ZipFile(PROOF_APK) as z:
            names = z.namelist()
            dex_names = [n for n in names
                         if n.startswith("classes") and n.endswith(".dex")]
            assert dex_names, names
            dex = b"".join(z.read(n) for n in dex_names)
        for needle in (b"Lcom/sahl/deps/SahlCameraX;",
                       b"Lcom/sahl/deps/SahlMedia3;",
                       b"Lcom/sahl/deps/SahlRoom;",
                       b"Lcom/sahl/deps/SahlWork;",
                       b"Lcom/sahl/deps/SahlNotifyWorker;",
                       b"Landroidx/camera/view/PreviewView;",
                       b"Landroidx/media3/exoplayer/ExoPlayer;",
                       b"Landroidx/media3/ui/PlayerView;",
                       b"Landroidx/room/RoomDatabase;",
                       b"Landroidx/work/WorkManager;"):
            assert needle in dex, needle
        size_mb = os.path.getsize(PROOF_APK) / 1048576
        print(f"    AndroidXProof.apk: {size_mb:.2f}MB، "
              f"{len(dex_names)} dex")

    check("برهان حقيقي: AndroidXProof.apk فيه الجسور الأربعة في dex",
          _proof_apk)
else:
    skip("برهان AndroidXProof.apk",
         "مش موجود محلياً — ابنِ examples/androidx-proof الأول")


print(f"\n{passed} نجح، {failed} فشل، {skipped} اتخطى")
sys.exit(1 if failed else 0)
