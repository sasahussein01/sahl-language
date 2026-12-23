#!/usr/bin/env python3
"""بناء dist موحّد لكل تطبيقات الإثبات من كود اليوم (موجة 9).

    python3 tools/build_dist_examples.py [--only Noor,SahlMusic]

بيبني 17 APK في dist/: 16 مثال سهل (نفس قائمة
tools/build_release_examples.py) + SahlStudio (مصدره Java يدوي في
studio-src/، بيتبني بنفس خط build_apk: runtime الحالي + تحصين
المانيفست + توقيع debug). التوقيع بمفتاح debug القياسي
(build/sahl-debug.keystore) زي أي بناء تطويري؛ نسخ release
الموقعة بـR8 في dist/release/ من tools/build_release_examples.py
بمفتاح اختبار التدقيق الواحد الموثق هناك.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from build_release_examples import EXAMPLES  # noqa: E402
from sahl_lang.project import build_apk  # noqa: E402

STUDIO = ("SahlStudio", "studio-src/")


def build_studio(out):
    """SahlStudio: MainActivity Java يدوية فوق runtime سهل الحالي."""
    activity = os.path.join(
        ROOT, "studio-src", "com", "mostafa", "sahlstudio",
        "MainActivity.java")
    with open(activity, encoding="utf-8") as f:
        source = f.read()
    return build_apk(
        os.path.join(ROOT, "examples", "pro_app.sahl"), out,
        package="com.mostafa.sahlstudio",
        extra_java_dirs=[os.path.join(ROOT, "studio-src")],
        activity_source=source, app_name_override="استوديو سهل",
        permissions_extra=["انترنت"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="بناء dist لكل أمثلة الإثبات")
    ap.add_argument("--only", default="",
                    help="أسماء مفصولة بفواصل (افتراضي: الكل)")
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "dist"))
    args = ap.parse_args(argv)
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    os.makedirs(args.out_dir, exist_ok=True)
    built, failures = [], []
    for name, source in EXAMPLES + [STUDIO]:
        if only and name not in only:
            continue
        out = os.path.join(args.out_dir, f"{name}.apk")
        print(f"=== {name} ({source}) ===", flush=True)
        try:
            if name == STUDIO[0]:
                build_studio(out)
            else:
                build_apk(os.path.join(ROOT, source), out)
            built.append({"name": name, "source": source,
                          "bytes": os.path.getsize(out)})
        except Exception as e:  # noqa: BLE001 - تقرير صريح لكل فشل
            failures.append((name, str(e)))
            print(f"فشل {name}: {e}", file=sys.stderr)
    print(json.dumps({"built": built, "failures": failures},
                     ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
