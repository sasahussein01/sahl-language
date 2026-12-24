"""اختبارات موجة 21 — ألعاب/وسائط/ثلاثي: مشهد/جسيمات/كاميرا/
بلاطات/فيزياء أعمق/موجات صوت/مرشحات صورة/فيديو/OpenGL."""
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from sahl_lang.codegen import transpile
from sahl_lang.errors import SahlError
from sahl_lang.interpreter import Interpreter
from sahl_lang.wave21_media import (burst_particles, easing,
                                    make_entity, make_scene,
                                    step_particles, step_scene)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_sahl(source):
    out = io.StringIO()
    Interpreter(out=out).run(source)
    return out.getvalue()


class SceneTest(unittest.TestCase):
    def test_scene_physics_and_find(self):
        out = run_sahl("""
متغير مشهد = مشهد_لعبة(360, 420)
اضف_كيان(مشهد, كيان_لعبة("بطل", 40, 30, 44, 44, {"شكل": "نجمة"}))
اضف_كيان(مشهد, كيان_لعبة("أرض", 0, 384, 360, 36, {"ثابت": صح}))
خطوة_مشهد(مشهد, 1, 8)
اطبع(ابحث_كيان(مشهد, "بطل")["ص"])
اطبع(طول(كيانات_مشهد(مشهد)))
اطبع(احذف_كيان(مشهد, "بطل"))
اطبع(ابحث_كيان(مشهد, "بطل"))
""")
        lines = out.strip().splitlines()
        self.assertEqual(lines[1:], ["2", "صح", "فاضي"])
        self.assertLessEqual(float(lines[0]), 384 - 44 + 0.01)

    def test_duplicate_entity_rejected(self):
        scene = make_scene(360, 420)
        from sahl_lang.wave21_media import make_wave21_builtins
        builtins = make_wave21_builtins(io.StringIO(), [])
        builtins["اضف_كيان"]([scene, make_entity("أ")], 1)
        with self.assertRaises(SahlError):
            builtins["اضف_كيان"]([scene, make_entity("أ")], 1)

    def test_scene_step_python_api(self):
        scene = make_scene(360, 420)
        scene["كيانات"].append(make_entity("كرة", 10, 10, 30, 30))
        hits = step_scene(scene, 0.5, 4)
        self.assertIsInstance(hits, int)
        self.assertEqual(scene["وقت"], 0.5)


class ParticlesTilemapTest(unittest.TestCase):
    def test_particles_deterministic_and_die(self):
        a = burst_particles(100, 100, 10)
        b = burst_particles(100, 100, 10)
        self.assertEqual(a, b)
        step_particles(a, 5)
        self.assertEqual(a, [])

    def test_tilemap(self):
        out = run_sahl("""
متغير خريطة = خريطة_بلاطات(["####", "#..#", "####"], 32)
اطبع(بلاطة_عند(خريطة, 5, 5))
اطبع(هل_بلاطة_صلبة(خريطة, 5, 5))
اطبع(هل_بلاطة_صلبة(خريطة, 40, 40))
اطبع(بلاطة_عند(خريطة, 999, 5))
اطبع(اطار_حركة(0.5, 6, 4))
اطبع(اطار_حركة(9, 6, 4, غلط))
""")
        self.assertEqual(out.strip().splitlines(),
                         ["#", "صح", "غلط", "", "3", "3"])

    def test_draw_outside_frame_rejected(self):
        with self.assertRaises(SahlError):
            run_sahl('رسم_قوس(10, 10, 5, 0, 90)')
        with self.assertRaises(SahlError):
            run_sahl('عين_كاميرا(0, 0)')

    def test_multi_touch_simulation(self):
        out = run_sahl("""
متغير لوحة = لوحة_لعبة(300)
متغير عدد = 0
عند_لمس_متعدد(لوحة, دالة(نقاط, نوع) { عدد = طول(نقاط) })
محاكاة_لمس_متعدد(لوحة, [{"س": 1, "ص": 2}, {"س": 3, "ص": 4}])
اطبع(عدد)
""")
        self.assertEqual(out.strip(), "2")


class PhysicsTest(unittest.TestCase):
    def test_pure_physics(self):
        out = run_sahl("""
اطبع(تصادم_دائرة_مستطيل(50, 50, 10, 55, 40, 30, 30))
اطبع(تصادم_دائرة_مستطيل(0, 0, 5, 55, 40, 30, 30))
اطبع(انعكاس_سرعة(100, 50, 0, -1, 0.5))
اطبع(حرك_نحو(0, 0, 30, 40, 100, 0.1))
اطبع(حرك_نحو(0, 0, 3, 4, 100, 1))
اطبع(زاوية_نحو(0, 0, 0, 10))
اطبع(دوران_نحو(350, 10, 5))
اطبع(منحنى_حركة("خروج", 0.5))
اطبع(منحنى_حركة("دخول_خروج", 1))
اطبع(منحنى_حركة("ارتداد", 1))
""")
        self.assertEqual(out.strip().splitlines(), [
            "صح", "غلط", "[100، -25]", "[6، 8، غلط]",
            "[3، 4، صح]", "90", "355", "0.875", "1", "1"])

    def test_raycast_and_spring(self):
        out = run_sahl("""
متغير أ = جسم_فيزيائي(100, 40, 40, 40)
متغير شعاع = شعاع_فيزياء(0, 60, 1, 0, [أ])
اطبع(شعاع["اصاب"])
اطبع(شعاع["مسافة"])
اطبع(شعاع_فيزياء(0, 5, 1, 0, [أ])["اصاب"])
متغير ب = جسم_فيزيائي(200, 40, 40, 40)
اطبع(نابض_فيزياء(أ, ب, 50, 10, 0.016) > 0)
اطبع(أ["سرعة_س"] > 0)
""")
        self.assertEqual(out.strip().splitlines(),
                         ["صح", "100", "غلط", "صح", "صح"])

    def test_easing_python(self):
        self.assertEqual(easing("خطي", 0.25), 0.25)
        self.assertAlmostEqual(easing("مرن", 1), 1)
        with self.assertRaises(SahlError):
            easing("غريب", 0.5)


class AudioTest(unittest.TestCase):
    def test_wave_sample_and_tone(self):
        out = run_sahl("""
اطبع(عينة_موجة("مربعة", 0.25))
اطبع(عينة_موجة("منشار", 0.75))
اطبع(نغمة_موجة(440, 200, "مثلثة", 0.5, -1)["موجة"])
اطبع(لحن_لعبة([[440, 100], [0, 50], [660, 100]])["مدة_كلية"])
اطبع(صوت_انفجار(500)["موجة"])
""")
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "1")
        self.assertEqual(lines[1], "0.5")
        self.assertIn("triangle", lines)
        self.assertIn("250", lines)
        self.assertIn("noise", lines)

    def test_bad_wave_semantic(self):
        with self.assertRaises(SahlError):
            run_sahl('نغمة_موجة(440, 200, "غريبة")')
        from sahl_lang.lexer import tokenize
        from sahl_lang.parser import Parser
        from sahl_lang.semantic import analyze
        stmts = Parser(tokenize(
            'متغير س = منحنى_حركة("غريب", 0.5)')).parse()
        errors = analyze(stmts)
        self.assertTrue(any("منحنى" in str(e) for e in errors))


class ImageTest(unittest.TestCase):
    def _make_png(self, path):
        # PNG 4x2: نصف أحمر نصف أزرق عبر Pillow لو موجودة،
        # وإلا عبر مرشح على صورة مولدة بكتابة BMP بسيطة
        try:
            from PIL import Image
            img = Image.new("RGBA", (4, 2))
            for x in range(4):
                for y in range(2):
                    img.putpixel((x, y),
                                 (255, 0, 0, 255) if x < 2
                                 else (0, 0, 255, 255))
            img.save(path)
            return True
        except ImportError:
            return False

    def test_filters_flip_colors(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.environ["SAHL_FILES_DIR"] = tmp
            os.chdir(tmp)
            try:
                if not self._make_png("in.png"):
                    self.skipTest("Pillow مش موجودة")
                out = run_sahl("""
اطبع(مرشح_صورة("in.png", "gray.png", "رمادي")["ناجح"])
اطبع(مرشح_صورة("in.png", "inv.png", "عكس")["مرشح"])
اطبع(مرشح_صورة("in.png", "blur.png", "ضبابية", 1)["عرض"])
اطبع(اقلب_صورة("in.png", "flip.png", "افقي")["ناجح"])
اطبع(لون_مهيمن_صورة("in.png"))
اطبع(متوسط_لون_صورة("in.png"))
""")
                lines = out.strip().splitlines()
                self.assertEqual(lines[:4],
                                 ["صح", "invert", "4", "صح"])
                self.assertIn(lines[4], ("#FF0000", "#0000FF"))
                self.assertEqual(lines[5], "#7F007F")
                for name in ("gray.png", "inv.png", "blur.png",
                             "flip.png"):
                    self.assertTrue(os.path.getsize(name) > 0)
            finally:
                os.environ.pop("SAHL_FILES_DIR", None)
                os.chdir(cwd)

    def test_video_info_interpreter_honest(self):
        out = run_sahl("""
اطبع(معلومات_فيديو("clip.mp4")["ناجح"])
اطبع(معلومات_فيديو("clip.mp4")["سبب"])
اطبع(صورة_من_فيديو("clip.mp4", 1, "f.jpg")["ناجح"])
اطبع(معلومات_صوت("a.mp3")["ناجح"])
""")
        self.assertEqual(out.strip().splitlines(),
                         ["غلط", "مفسر", "غلط", "غلط"])


class ThreeDTest(unittest.TestCase):
    def test_projection_mesh_lighting(self):
        out = run_sahl("""
اطبع(اسقاط_ثلاثي(1, 1, 0, 100, 180, 240))
متغير شبكة = شبكة_ثلاثي([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]])
اطبع(طول(شبكة["رؤوس"]))
اطبع(اضاءة_وجه([0, 0, 1], [0, 0, 1]))
اطبع(اضاءة_وجه([0, 0, 1], [0, 0, -1]))
متغير عرض = عرض_ثلاثي_حقيقي(300)
سرعة_ثلاثي_حقيقي(عرض, 90)
اطبع(حالة_ثلاثي_حقيقي(عرض)["سرعة"])
""")
        self.assertEqual(out.strip().splitlines(),
                         ["[280، 140، 1]", "3", "1", "0.25", "90"])

    def test_mesh_bad_index(self):
        with self.assertRaises(SahlError):
            run_sahl("شبكة_ثلاثي([[0,0,0],[1,0,0],[0,1,0]], [[0,1,9]])")


class CodegenTest(unittest.TestCase):
    def test_codegen_maps_wave21(self):
        java, _, _ = transpile("""
تطبيق "لعبة" {
    صفحة "اللعب" {
        متغير مشهد = مشهد_لعبة(360, 420)
        متغير لوحة = لوحة_لعبة(420)
        عند_رسم(لوحة, دالة(فرق، وقت) {
            خطوة_مشهد(مشهد, فرق, 2)
            رسم_مشهد(مشهد)
            رسم_قوس(10, 10, 5, 0, 90)
        })
        متغير عرض = عرض_ثلاثي_حقيقي(300, "#256B57")
        نغمة_موجة(440, 200, "جيبية")
        متغير معلومات = معلومات_فيديو("clip.mp4")
    }
}
""")
        for needle in ("SahlWave21.makeScene", "SahlWave21.stepScene",
                       "SahlWave21.drawScene", "SahlWave21.drawArc",
                       "SahlWave21.glView", "SahlWave21.waveTone",
                       "SahlWave21.videoInfo",
                       "import com.sahl.runtime.SahlWave21",
                       "SahlWave21.pauseAll", "SahlWave21.resumeAll"):
            self.assertIn(needle, java)

    def test_showcase_project_and_apk(self):
        main = os.path.join(ROOT, "examples", "wave21-showcase",
                            "src", "main.sahl")
        self.assertTrue(os.path.exists(main))
        with open(main, encoding="utf-8") as f:
            src = f.read()
        for needle in ("مشهد_لعبة", "جسيمات_انفجار", "خريطة_بلاطات",
                       "رسم_سبرايت_مقطوع", "عند_لمس_متعدد",
                       "عرض_ثلاثي_حقيقي", "لحن_لعبة"):
            self.assertIn(needle, src)
        apk = os.path.join(ROOT, "dist", "SahlWave21.apk")
        if os.path.exists(apk):
            self.assertGreater(os.path.getsize(apk), 100_000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
