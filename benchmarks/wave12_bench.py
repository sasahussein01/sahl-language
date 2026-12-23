#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياسات موجة 1.2: مفسر سهل × Python × Java المولّدة × Kotlin لو متاح.

    python3 benchmarks/wave12_bench.py              # كامل
    python3 benchmarks/wave12_bench.py --quick      # أحجام صغيرة
    python3 benchmarks/wave12_bench.py --quick --json
    python3 benchmarks/wave12_bench.py --quick --out /tmp/bench.json
    python3 benchmarks/wave12_bench.py --quick --no-java

بصراحة:
- نفس الخوارزمية والمدخل في الكل، والنتائج (checksum) لازم تتطابق
  وإلا الشغل بيتميز غير صالح وكود الخروج 1.
- مفسر سهل وPython: توقيت داخل العملية، إحماء + وسيط.
- Java المولّدة: نفس مصدر سهل بيتحول بـ transpile وبيترجم بـ javac
  مع runtime/ وandroid.jar وبيتنادى بالانعكاس على JVM سطح مكتب
  (HotSpot) — وكيل لمسار الكود المترجم في APK، مش رقم هاتف ART.
- Kotlin: كود يدوي مكافئ بس لو kotlinc موجود فعلاً؛ لو مش موجود
  بيتقال غير متاح ومفيش رقم مخترع. سهل بيولّد Java مش Kotlin.
- السكربت ده مبيكتبش benchmarks/results.json (ده بتاع run.py)؛
  الكتابة بس بـ --out صريح.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                ".."))
from sahl_lang.wave12_tools import format_arabic, run_benchmarks


def main(argv=None):
    ap = argparse.ArgumentParser(description="قياسات أداء سهل 1.2")
    ap.add_argument("--quick", action="store_true", help="أحجام صغيرة")
    ap.add_argument("--reps", type=int, default=None,
                    help="عدد مرات القياس (الوسيط بيتحسب منها)")
    ap.add_argument("--json", action="store_true", help="مخرج JSON")
    ap.add_argument("--out", default=None, help="اكتب JSON في المسار ده")
    ap.add_argument("--no-java", action="store_true",
                    help="تخطي Java المولّدة")
    ap.add_argument("--no-kotlin", action="store_true",
                    help="تخطي Kotlin حتى لو kotlinc موجود")
    args = ap.parse_args(argv)
    report = run_benchmarks(quick=args.quick, reps=args.reps,
                            include_java=not args.no_java,
                            include_kotlin=not args.no_kotlin)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"اتكتب {args.out}", file=sys.stderr)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_arabic(report))
    return 0 if report["all_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
