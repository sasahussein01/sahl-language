#!/usr/bin/env python3
# اختبارات محرك ألعاب 2D في سهل (wave6): لوحة_لعبة SurfaceView +
# حلقة 60fps + رسم فوري جوه عند_رسم + عند_لمس + تصادم + صوت +
# إيقاف/استئناف دورة حياة، مفسر رمزي بنفس الدلالات، ومثال
# examples/game2 (صياد النجوم 2) شجرة كاملة وAPK حقيقي.
# شغلها: python3 tests/test_game_engine.py
import io
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.builtins import make_builtins  # noqa: E402
from sahl_lang.codegen import BUILTINS, GAME_ARITY, transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.project import build_apk, doctor, find_toolchain  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
EXAMPLE = os.path.join(ROOT, "examples", "game2")
RUNTIME = os.path.join(ROOT, "runtime", "com", "sahl", "runtime",
                       "SahlGame.java")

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


def run(src):
    out = io.StringIO()
    Interpreter(out=out).run(src)
    return out.getvalue()


def run_err(src, needle=""):
    try:
        run(src)
    except SahlError as e:
        assert needle in str(e), f"رسالة الخطأ مش فيها «{needle}»: {e}"
        return str(e)
    raise AssertionError(f"كان لازم يرمي SahlError: {src!r}")


SRC = """
تطبيق "لعبة" {
    متغير س = 100
    متغير لوحة = لوحة_لعبة(440, "#0E1B16")
    حمل_صورة_لعبة(لوحة, "images/star.png")
    عند_لمس(لوحة, دالة(لمس_س، لمس_ص، نوع_اللمس) { س = لمس_س })
    عند_رسم(لوحة, دالة(فرق، وقت) {
        س = س + 60 * فرق
        رسم_خلفية("#0E1B16")
        رسم_دائرة(س, 200, 24, "ذهبي")
        رسم_حلقة(س, 200, 30, "#8FC7B0", 3)
        رسم_مستطيل(س - 30, 400, 60, 14, "#256B57", 7)
        رسم_خط(0, 420, 360, 420, "أبيض", 2)
        رسم_نص("النقاط: 0", 16, 32, 18, "أبيض")
        رسم_نجمة(300, 80, 16, "ذهبي", وقت)
        رسم_مثلث(40, 80, 14, "أخضر")
        رسم_شكل("نجمة", 80, 80, 12, "ذهبي")
        رسم_صورة("images/star.png", 20, 60, 40, 40)
    })
    زر "إيقاف" { اوقف_لعبة(لوحة) }
    زر "تشغيل" { شغل_لعبة(لوحة) }
    اطبع(عرض_لوحة(لوحة))
    اطبع(ارتفاع_لوحة(لوحة))
    اطبع(معدل_اطارات(لوحة))
    اطبع(تصادم_دائرتين(0, 0, 10, 15, 0, 10))
    اطبع(تصادم_مستطيلين(0, 0, 10, 10, 5, 5, 10, 10))
    اطبع(نقطة_داخل_مستطيل(5, 5, 0, 0, 10, 10))
    اطبع(نقطة_داخل_دائرة(3, 4, 0, 0, 5))
    اطبع(مسافة_بين(0, 0, 3, 4))
    صوت_لعبة(880, 120)
}
"""


# ---------- كودجين: ربط + دورة حياة ----------
def _codegen():
    java, _name, _perms = transpile(SRC, "com.example.game")
    for needle in (
            "import com.sahl.runtime.SahlGame;",
            "SahlGame.gameCanvas(root, 440L, \"#0E1B16\")",
            "SahlGame.loadSprite(",
            "SahlGame.onTouch(",
            "SahlGame.onDraw(",
            "SahlGame.drawBackground(",
            "SahlGame.drawCircle(",
            "SahlGame.drawRing(",
            "SahlGame.drawRect(",
            "SahlGame.drawLine(",
            "SahlGame.drawText(",
            "SahlGame.drawStar(",
            "SahlGame.drawTriangle(",
            "SahlGame.drawShape(",
            "SahlGame.drawImage(",
            "SahlGame.pause(",
            "SahlGame.resume(",
            "SahlGame.width(",
            "SahlGame.height(",
            "SahlGame.fps(",
            "SahlGame.circlesCollide(",
            "SahlGame.rectsCollide(",
            "SahlGame.pointInRect(",
            "SahlGame.pointInCircle(",
            "SahlGame.distance(",
            "SahlGame.beep(",
            # دورة حياة النشاط المولّد
            "protected void onPause()",
            "SahlGame.pauseAll();",
            "protected void onResume()",
            "SahlGame.resumeAll();",
            "protected void onDestroy()",
            "SahlGame.closeAll();",
    ):
        assert needle in java, needle
    assert "لوحة_لعبة" in BUILTINS and "game_canvas" in BUILTINS


check("كودجين: لوحة/رسم/لمس/تصادم/صوت + onPause/onResume/onDestroy",
      _codegen)


def _codegen_errors():
    for src, needle in (
            ('تطبيق "x" { متغير ل = لوحة_لعبة(1, "أ", 3) }', "لوحة_لعبة"),
            ('تطبيق "x" { رسم_دائرة(1, 2) }', "رسم_دائرة"),
            ('تطبيق "x" { تصادم_دائرتين(1, 2, 3) }', "تصادم_دائرتين"),
            ('تطبيق "x" { متغير ل = لوحة_لعبة() عند_رسم(ل, "نص") }',
             "عند_رسم"),
            ('تطبيق "x" { متغير ل = لوحة_لعبة() عند_لمس(ل, 5) }',
             "عند_لمس"),
    ):
        try:
            transpile(src, "com.example.x")
        except SahlError as e:
            assert needle in str(e), (src, e)
        else:
            raise AssertionError(f"كان لازم يفشل: {src}")


check("كودجين: أخطاء عدد قيم/دالة رد برسائل عربية", _codegen_errors)


# ---------- runtime Java: SurfaceView وحلقة وصوت ----------
def _runtime_source():
    src = open(RUNTIME, encoding="utf-8").read()
    for needle in (
            "extends SurfaceView",
            "SurfaceHolder.Callback",
            "1_000_000_000L / 60L",          # هدف 60fps
            "lockCanvas()",
            "unlockCanvasAndPost",
            "surfaceCreated",
            "surfaceDestroyed",
            "onWindowVisibilityChanged",
            "onDetachedFromWindow",
            "pauseAll()",
            "resumeAll()",
            "closeAll()",
            "onTouchEvent",
            "requestDisallowInterceptTouchEvent",
            "AudioTrack",                     # صفارة مولدة حقيقية
            "USAGE_GAME",
            "drawCircle",
            "drawRoundRect",
            "drawText",
            "drawBitmap",                     # سبرايت من assets
            "getAssets().open",
            "circlesCollide",
            "rectsCollide",
            "userPaused",                     # إيقاف المستخدم ≠ دورة الحياة
            "lifecyclePaused",
    ):
        assert needle in src, needle


check("runtime: SurfaceView + حلقة 60fps + لمس + AudioTrack + دورة حياة",
      _runtime_source)


# ---------- مفسر رمزي ----------
def _interpreter():
    out = run("""
متغير س = 100
متغير لوحة = لوحة_لعبة(440, "#0E1B16")
عند_لمس(لوحة, دالة(لمس_س، لمس_ص) { س = لمس_س })
عند_رسم(لوحة, دالة(فرق) {
    س = س + 60 * فرق
    رسم_خلفية("#0E1B16")
    رسم_دائرة(س, 200, 24, "ذهبي")
    رسم_مستطيل(س - 30, 400, 60, 14, "#256B57", 7)
    رسم_نص("النقاط: 0", 16, 32, 18, "أبيض")
    رسم_نجمة(300, 80, 16, "ذهبي")
    رسم_صورة("images/star.png", 20, 60, 40, 40)
})
اطبع(س)
اطبع(عرض_لوحة(لوحة))
اطبع(ارتفاع_لوحة(لوحة))
اطبع(معدل_اطارات(لوحة))
اطبع(هل_لعبة_شغالة(لوحة))
محاكاة_لمس(لوحة, 55, 66)
اطبع(س)
خطوة_لعبة(لوحة, 0.5)
اطبع(س)
اوقف_لعبة(لوحة)
اطبع(هل_لعبة_شغالة(لوحة))
اطبع(هل_لعبة_موقوفة(لوحة))
شغل_لعبة(لوحة)
اطبع(هل_لعبة_شغالة(لوحة))
صوت_لعبة(880, 120)
اقفل_لعبة(لوحة)
اطبع(هل_لعبة_شغالة(لوحة))
""")
    lines = [ln.strip() for ln in out.strip().splitlines() if ln.strip()]
    eq(lines[:10], ["101", "360", "440", "60", "صح",
                    "55", "85", "غلط", "صح", "صح"])
    assert any("صوت لعبة" in ln and "880" in ln for ln in lines), lines
    eq(lines[-1], "غلط")


check("مفسر: إطار رمزي + خطوة + محاكاة لمس + إيقاف/تشغيل/قفل + صوت",
      _interpreter)


def _interpreter_collision():
    out = run("""
اطبع(تصادم_دائرتين(0, 0, 10, 20, 0, 10))
اطبع(تصادم_دائرتين(0, 0, 10, 21, 0, 10))
اطبع(تصادم_مستطيلين(0, 0, 10, 10, 10, 0, 10, 10))
اطبع(تصادم_مستطيلين(0, 0, 10, 10, 9, 0, 10, 10))
اطبع(نقطة_داخل_مستطيل(10, 10, 0, 0, 10, 10))
اطبع(نقطة_داخل_دائرة(6, 8, 0, 0, 9))
اطبع(مسافة_بين(0, 0, 6, 8))
""")
    eq([ln.strip() for ln in out.strip().splitlines()],
       ["صح", "غلط", "غلط", "صح", "صح", "غلط", "10"])


check("مفسر: تصادم دوائر/مستطيلات/نقطة ومسافة (نفس حدود Java)",
      _interpreter_collision)


def _interpreter_errors():
    run_err("رسم_دائرة(10, 10, 5)", "عند_رسم")
    run_err("رسم_نص(\"أ\", 1, 2)", "عند_رسم")
    run_err("متغير ل = لوحة_لعبة() اوقف_لعبة(\"مش لوحة\")", "لوحة_لعبة")
    run_err("تصادم_دائرتين(1, 2, 3)", "تصادم_دائرتين")
    run_err("صوت_لعبة(1, 2, 3)", "صوت_لعبة")


check("مفسر: رسم بره عند_رسم ولوحة غلط وعدد قيم — أخطاء عربية",
      _interpreter_errors)


def _parity_names():
    interp = make_builtins(io.StringIO(), None, None)
    for name in list(GAME_ARITY) + ["لوحة_لعبة", "game_canvas"]:
        assert name in interp, f"{name} مش في المفسر"
    # كل اسم عربي له مقابل إنجليزي بنفس ربط Java
    for ar, en in (("عند_رسم", "on_game_draw"),
                   ("عند_لمس", "on_game_touch"),
                   ("رسم_دائرة", "draw_circle"),
                   ("رسم_صورة", "draw_sprite"),
                   ("صوت_لعبة", "game_beep")):
        eq(GAME_ARITY[ar], GAME_ARITY[en])


check("تكافؤ: كل دوال المحرك في المفسر والكودجين (عربي+إنجليزي)",
      _parity_names)


# ---------- مثال game2: شجرة كاملة قابلة للعب ----------
def _example_tree():
    for rel in ("sahl.json", "README.md", "AGENTS.md",
                "src/main.sahl", "src/state.sahl",
                "src/screens/home.sahl", "src/screens/settings.sahl",
                "src/components/board.sahl",
                "src/components/header.sahl",
                "src/services/engine.sahl",
                "src/services/storage.sahl",
                "src/models/item.sahl", "src/themes/theme.sahl",
                "assets/images/star.png", "tests/smoke.sahl",
                "config/app.json", "design/tokens.json",
                "docs/architecture.md"):
        assert os.path.isfile(os.path.join(EXAMPLE, rel)), rel
    problems, _warnings, stats = doctor(EXAMPLE)
    eq(problems, [])
    assert stats["sahl_files"] >= 10, stats
    board = open(os.path.join(EXAMPLE, "src/components/board.sahl"),
                 encoding="utf-8").read()
    for needle in ("لوحة_لعبة(", "عند_رسم(", "عند_لمس(", "رسم_دائرة(",
                   "رسم_مستطيل(", "رسم_نص(", "رسم_صورة(",
                   "حمل_صورة_لعبة("):
        assert needle in board, needle
    engine = open(os.path.join(EXAMPLE, "src/services/engine.sahl"),
                  encoding="utf-8").read()
    for needle in ("تصادم_مستطيلين(", "صوت_لعبة(", "ابدأ_جولة",
                   "حيوات_صياد", "مستوى_صياد"):
        assert needle in engine, needle
    # مفيش Java/Kotlin مكتوب يدوياً في مصدر المثال
    for dirpath, dirs, files in os.walk(EXAMPLE):
        dirs[:] = [d for d in dirs if d != "build"]
        for fn in files:
            assert not fn.endswith((".java", ".kt")), fn


check("مثال game2: شجرة كاملة + doctor سليم + API المحرك مستخدمة",
      _example_tree)


def _example_interpreter():
    out = io.StringIO()
    Interpreter(out=out).run_file(EXAMPLE)
    text = out.getvalue()
    assert "صياد النجوم 2" in text, text


check("مثال game2: بيشتغل بالمفسر (رمزي)", _example_interpreter)


# ---------- بناء APK حقيقي + فحص dex وأصول ----------
def _apk_proof():
    javac, _keytool, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34",
                               "android.jar")
    if not (os.path.exists(javac) and os.path.exists(android_jar)):
        print("    (تخطي: مفيش toolchain أندرويد هنا)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        apk = os.path.join(tmp, "StarCatcher2.apk")
        out_apk, size, _name = build_apk(EXAMPLE, apk)
        assert os.path.isfile(out_apk) and size > 0
        with zipfile.ZipFile(out_apk) as z:
            names = z.namelist()
            dex = b"".join(z.read(n) for n in names
                           if n.startswith("classes")
                           and n.endswith(".dex"))
        assert "assets/images/star.png" in names, names
        for needle in (b"SahlGame", b"gameCanvas", b"onDraw",
                       b"onTouch", b"drawCircle", b"drawRect",
                       b"drawText", b"drawImage", b"drawStar",
                       b"circlesCollide", b"rectsCollide", b"beep",
                       b"pauseAll", b"resumeAll", b"closeAll",
                       b"SurfaceView", b"AudioTrack",
                       "صياد النجوم 2".encode("utf-8")):
            assert needle in dex, needle


check("APK: بناء game2 حقيقي + SahlGame في dex + سبرايت في assets",
      _apk_proof)


print(f"\n{passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
