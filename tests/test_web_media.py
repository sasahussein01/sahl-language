"""اختبارات متصفح/ميديا/doctor/قوالب (0.7)."""
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sahl_lang.codegen import transpile
from sahl_lang.interpreter import Interpreter
from sahl_lang.project import doctor
from sahl_lang.scaffolder import TEMPLATES, create_project

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


class WebMediaTest(unittest.TestCase):
    def test_browser_interpreter(self):
        out = run('''
متغير م = متصفح("https://example.com")
اطبع رابط_الحالي(م)
تبويب_جديد(م, "https://example.org")
اطبع عدد_التبويبات(م)
ضيف_مفضلة(م, "مثال", "https://example.com")
اطبع طول(المفضلة(م))
اضافة_متصفح(م, "قراءة", "document.body.style.fontSize='18px'")
اطبع اضافات_المتصفح(م)
''')
        self.assertIn("https://example.com", out)
        self.assertIn("2", out)
        self.assertIn("قراءة", out)

    def test_browser_codegen_and_internet_permission(self):
        java, _name, perms = transpile('''
تطبيق "متصفحي" {
    صفحة "التصفح" ايقونة "language" {
        متغير م = متصفح("https://example.com")
        زر "مفضلة" ايقونة "favorite" {
            ضيف_مفضلة(م, عنوان_الصفحة(م), رابط_الحالي(م))
        }
    }
}
''')
        self.assertIn("SahlWeb.browser", java)
        self.assertIn("SahlWeb.addBookmark", java)
        self.assertIn("android.permission.INTERNET", perms)

    def test_media_codegen(self):
        java, _name, perms = transpile('''
تطبيق "وسائط" {
    بطاقة {
        متغير ف = فيديو("https://example.com/v.mp4")
        متغير رسم = رسم_بياني("أعمدة", [1, 2, 3])
        زر "كاميرا" ايقونة "photo" { افتح_كاميرا() }
        زر "خريطة" ايقونة "place" { افتح_خرائط(30.0, 31.0, "القاهرة") }
    }
}
''')
        self.assertIn("SahlMedia.video", java)
        self.assertIn("SahlMedia.chart", java)
        self.assertIn("SahlMedia.openCamera", java)
        self.assertIn("android.permission.INTERNET", perms)

    def test_media_interpreter(self):
        out = run('''
متغير رسم = رسم_بياني("خط", [1, 2, 3])
اطبع بطارية()
متغير خ = خريطة(30.04, 31.23, 12)
اطبع "تمام"
''')
        self.assertIn("تمام", out)

    def test_templates_full_tree_and_doctor(self):
        self.assertIn("browser", TEMPLATES)
        self.assertIn("chat", TEMPLATES)
        self.assertIn("media", TEMPLATES)
        with tempfile.TemporaryDirectory() as tmp:
            for template in ("browser", "chat", "media", "app"):
                dest = create_project("proj-" + template, template=template,
                                      parent=tmp)
                problems, _w, stats = doctor(dest)
                self.assertEqual(problems, [], f"{template}: {problems}")
                self.assertGreaterEqual(stats["sahl_files"], 5)
                self.assertTrue(os.path.isfile(os.path.join(dest, "AGENTS.md")))

    def test_doctor_rejects_single_file_and_handwritten_java(self):
        with tempfile.TemporaryDirectory() as tmp:
            problems, _w, _s = doctor(os.path.join(tmp, "nope"))
            self.assertTrue(problems)
            dest = create_project("projx", template="app", parent=tmp)
            with open(os.path.join(dest, "src", "Hack.java"), "w") as f:
                f.write("class Hack {}")
            problems, _w, _s = doctor(dest)
            self.assertTrue(any("Hack.java" in p for p in problems))

    def test_browser_example_doctor(self):
        problems, _w, stats = doctor(os.path.join(ROOT, "examples", "browser"))
        self.assertEqual(problems, [])
        self.assertEqual(stats["pages"], 3)


if __name__ == "__main__":
    unittest.main()
