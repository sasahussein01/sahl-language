#!/usr/bin/env python3
"""اختبارات موجة BL — مراجعة فاز/تفاضلي/أمان تانية:
هروب أصول sahl.json بره المشروع وتسريب symlink، AAR تالف/متعارض
كان كراش إنجليزي، كاش بأنواع غلط بيوقع status/prune، عدد قيم
المدمجات الأساسية في المترجم (طول() كان Java مكسور)، واسم مجلد
بتنصيص بيكسر كود fix_tree المولد + فاز محلل ثابت.
شغلها: python3 tests/test_wave_bl_review.py"""
import json
import os
import random
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sahl_lang.cache import CACHE_FILE, BuildCache  # noqa: E402
from sahl_lang.codegen import transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402
from sahl_lang.project import (  # noqa: E402
    _extract_aar, _project_assets, fix_tree, generate_app_icon,
    load_config)


def _project(td, **cfg):
    proj = os.path.join(td, "proj")
    os.makedirs(proj, exist_ok=True)
    base = {"name": "x", "package": "com.x.y", "entry": "src/main.sahl"}
    base.update(cfg)
    with open(os.path.join(proj, "sahl.json"), "w", encoding="utf-8") as f:
        json.dump(base, f)
    return proj


class AssetsConfinementTest(unittest.TestCase):
    def test_assets_escape_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "secret.txt"), "w") as f:
                f.write("SECRET")
            for assets in ("..", "../..", td):
                proj = _project(td, assets=assets)
                with self.assertRaises(SahlError, msg=assets):
                    _project_assets(proj, load_config(proj))

    def test_symlink_asset_not_leaked(self):
        with tempfile.TemporaryDirectory() as td:
            secret = os.path.join(td, "secret.txt")
            with open(secret, "w") as f:
                f.write("SECRET")
            proj = _project(td)
            os.makedirs(os.path.join(proj, "assets", "images"))
            with open(os.path.join(proj, "assets", "images", "ok.png"),
                      "wb") as f:
                f.write(b"img")
            os.symlink(secret, os.path.join(proj, "assets", "leak.txt"))
            os.symlink(td, os.path.join(proj, "assets", "dirlink"))
            arcs = [arc for _full, arc in
                    _project_assets(proj, load_config(proj))]
            self.assertEqual(arcs, ["assets/images/ok.png"])

    def test_icon_bad_gradient_and_escape(self):
        with tempfile.TemporaryDirectory() as td:
            proj = _project(td, icon={"gradient": 123})
            cfg = load_config(proj)
            ref = generate_app_icon(proj, cfg, os.path.join(td, "res"))
            self.assertIn(ref, (None, "@mipmap/ic_launcher"))


class AarRobustnessTest(unittest.TestCase):
    def test_bad_zip_arabic_error_no_partial(self):
        with tempfile.TemporaryDirectory() as td:
            bad = os.path.join(td, "bad.aar")
            with open(bad, "wb") as f:
                f.write(b"not a zip")
            dest = os.path.join(td, "out")
            with self.assertRaises(SahlError):
                _extract_aar(bad, dest)
            self.assertFalse(os.path.exists(dest))

    def test_file_dir_conflict_arabic_error(self):
        with tempfile.TemporaryDirectory() as td:
            aar = os.path.join(td, "c.aar")
            with zipfile.ZipFile(aar, "w") as z:
                z.writestr("a", "x")
                z.writestr("a/b", "y")
            with self.assertRaises(SahlError):
                _extract_aar(aar, os.path.join(td, "out"))

    def test_dest_symlink_not_rmtree_crash(self):
        with tempfile.TemporaryDirectory() as td:
            aar = os.path.join(td, "ok.aar")
            with zipfile.ZipFile(aar, "w") as z:
                z.writestr("classes.jar", b"jar")
            real = os.path.join(td, "real")
            os.makedirs(real)
            dest = os.path.join(td, "out")
            os.symlink(real, dest)
            parts = _extract_aar(aar, dest)
            self.assertTrue(parts["jars"])


class CacheRobustnessTest(unittest.TestCase):
    def test_wrong_types_no_crash(self):
        with tempfile.TemporaryDirectory() as td:
            cdir = os.path.join(td, "cache")
            os.makedirs(cdir)
            with open(os.path.join(cdir, CACHE_FILE), "w") as f:
                json.dump({"version": "x", "steps": {
                    "build": "oops",
                    "run": {"recorded_at": "soon", "outputs": "x",
                            "sources": [1], "output_entries": "y"}}}, f)
            bc = BuildCache(td, cache_dir=cdir)
            self.assertFalse(bc.plan("build")["fresh"])
            self.assertEqual(bc.status()["steps"][0]["step"], "run")
            self.assertEqual(bc.prune(max_age_days=1), [])


class BuiltinArityCodegenTest(unittest.TestCase):
    def test_wrong_arity_arabic_not_broken_java(self):
        for src in ("اطبع طول()", "اطبع طول(1, 2)", "اطبع جذر()",
                    "اطبع قوة(2)", 'اطبع استبدل("أ", "ب")',
                    "اطبع رتب([1], [2])"):
            with self.assertRaises(SahlError, msg=src) as ctx:
                transpile(src)
            self.assertIn("بتاخد", str(ctx.exception), src)

    def test_right_arity_still_compiles(self):
        java, _app, _perms = transpile(
            'اطبع طول("أب")\nاطبع قوة(2, 3)\nاطبع قسم("أ,ب")')
        self.assertIn("SahlRT.len", java)


class FixTreeQuoteTest(unittest.TestCase):
    def test_quote_in_dir_name_generated_code_parses(self):
        with tempfile.TemporaryDirectory() as td:
            weird = os.path.join(td, 'a"b')
            os.makedirs(weird)
            fix_tree(weird)
            with open(os.path.join(weird, "src", "main.sahl"),
                      encoding="utf-8") as f:
                Parser(tokenize(f.read())).parse()  # مايوقعش


class ParserFuzzTest(unittest.TestCase):
    def test_token_soup_no_python_crash(self):
        rng = random.Random(42)
        alphabet = ('اطبع متغير دالة لو كرر صح غلط {}()[]<>=+-*/%"\''
                    '#0123456789.,:;!?|&^~\\\n\tأبس')
        for _ in range(600):
            src = "".join(rng.choice(alphabet)
                          for _ in range(rng.randint(0, 80)))
            try:
                Parser(tokenize(src)).parse()
            except SahlError:
                pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
