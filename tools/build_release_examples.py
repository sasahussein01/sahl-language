#!/usr/bin/env python3
"""بناء release (R8 + توقيع مفتاح اختبار) لكل أمثلة dist + جدول أحجام.

    SAHL_KEYSTORE_PASSWORD=<redacted> \\
        python3 tools/build_release_examples.py [--only Noor,Showcase]

المفتاح مفتاح اختبار تدقيق واحد لكل نسخ release
(build/sahl-audit-test.keystore، alias: sahl-audit-test،
كلمة سره الموثقة علناً: sahl-audit-test — مش سر ومش مفتاح نشر أبداً؛
النشر الحقيقي بمفتاح المالك الخاص وكلمته من البيئة بس).
بيتولد أول مرة وبيتعاد استخدامه عشان كل release بتوقيع واحد.
المخرجات: dist/release/<Name>-release.apk + تقرير JSON جنب كل APK،
وجدول docs/release-sizes.md (حجم dist الحالي مقابل release وdex قبل/بعد R8).

SahlStudio مش في القائمة: مصدره Java يدوي في studio-src/ مش مشروع سهل،
فمبيتبنيش بـsahlc release — بيتدقق بس بـtools/audit_apks.py.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from audit_apks import audit_apk  # noqa: E402
from sahl_lang.release import build_release  # noqa: E402

# اسم dist -> مصدر المثال
EXAMPLES = [
    ("Masroufaty", "examples/expenses.sahl"),
    ("Noor", "examples/ai-chat"),
    ("SahlBank", "examples/bank"),
    ("SahlBrowser", "examples/browser"),
    ("SahlDevStudio", "examples/dev-studio"),
    ("SahlFiles", "examples/files"),
    ("SahlGame", "examples/game"),
    ("SahlGame2", "examples/game2"),
    ("SahlMaps", "examples/maps-app"),
    ("SahlMusic", "examples/music"),
    ("SahlNotesPro", "examples/notes-pro"),
    ("SahlPro", "examples/pro_app.sahl"),
    ("SahlStore", "examples/store"),
    ("SahlWeather", "examples/weather-app"),
    ("Showcase", "examples/showcase"),
    ("Yawmy", "examples/large-app"),
]


def kb(n):
    return f"{n / 1024:.0f} KB" if n is not None else "—"


def write_sizes_doc(rows, sizes_doc, keystore="build/sahl-audit-test.keystore"):
        lines = [
            "# أحجام إصدارات سهل — Release sizes",
            "",
            "اتولد بـ`tools/build_release_examples.py`: بناء release لكل "
            "مثال في `dist/` بـR8 وتوقيع مفتاح اختبار للتدقيق "
            "(`" + keystore + "` — مش مفتاح نشر). المخرجات في "
            "`dist/release/<Name>-release.apk` وتقرير JSON جنب كل واحد. "
            "التدقيق بـ`tools/audit_apks.py` (من غير aapt).",
            "",
            "| التطبيق | المصدر | dist الحالي | release (R8) | التوفير | "
            "dex قبل R8 | dex بعد R8 | الحزمة | إصدار | صلاحيات |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for r in rows:
            saving = ""
            if r["dist_bytes"]:
                pct = 100 * (1 - r["release_bytes"] / r["dist_bytes"])
                saving = f"{pct:.0f}٪"
            lines.append(
                f"| {r['name']} | `{r['source']}` | {kb(r['dist_bytes'])} | "
                f"{kb(r['release_bytes'])} | {saving} | "
                f"{kb(r['dex_before'])} | {kb(r['dex_after'])} | "
                f"{r['package']} | {r['version']} | {r['permissions']} |")
        total_dist = sum(r["dist_bytes"] or 0 for r in rows)
        total_rel = sum(r["release_bytes"] for r in rows)
        lines += [
            "",
            f"المجموع: dist ‏{kb(total_dist)} -> release ‏{kb(total_rel)} "
            f"(تغير {100 * (total_rel / total_dist - 1):+.0f}٪؛ البناءان "
            "من نفس كود 1.0.0 في إعادة بناء موحدة موجة 9). كل release: "
            f"minSdk {rows[0]['min_sdk']}، targetSdk {rows[0]['target_sdk']}، "
            "debuggable=false، موقّع ومتحقق منه بـapksigner، "
            "ومشاكل تدقيق: " +
            ("لا شيء" if not any(r["problems"] for r in rows)
             else "; ".join(f"{r['name']}: {r['problems']}" for r in rows
                            if r["problems"])) + ".",
            "",
            "ملحوظات صريحة:",
            "",
            "- `SahlStudio.apk` مش في الجدول: مصدره Java يدوي "
            "(`studio-src/`) مش مشروع سهل، فمبيتبنيش بـ`sahlc release`؛ "
            "اتدقق بس (انظر `docs/release-audit.md`).",
            "- الأمثلة المفردة (`expenses.sahl` و`pro_app.sahl`) بتاخد "
            "الحزمة الافتراضية `com.mostafa.sahlapp` في البناءين، فمينفعش "
            "يتثبتوا مع بعض على جهاز واحد؛ المشاريع بـ`sahl.json` ليها "
            "حزمها الخاصة.",
            "- dist وrelease اتبنوا في إعادة بناء موحدة واحدة من نفس "
            "كود 1.0.0 (بعد إصلاح موسيقى سهل): dist بأداة "
            "`tools/build_dist_examples.py` وتوقيع debug، وrelease هنا "
            "بـR8 وتوقيع مفتاح اختبار التدقيق الواحد.",
            "- مفتاح اختبار التدقيق الواحد لكل release: "
            "`build/sahl-audit-test.keystore`، alias `sahl-audit-test`، "
            "كلمة سره موثقة علناً (`sahl-audit-test`) لأنها مش سر — "
            "للتدقيق المحلي بس ومش للنشر أبداً؛ النشر الحقيقي بمفتاح "
            "المالك الخاص (`sahlc.py release --keystore ...` وكلمته "
            "من البيئة بس).",
            "",
        ]
        with open(sizes_doc, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description="release-build أمثلة dist")
    ap.add_argument("--only", default="",
                    help="أسماء مفصولة بفواصل (افتراضي: الكل)")
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "dist", "release"))
    ap.add_argument("--keystore",
                    default=os.path.join(ROOT, "build", "sahl-audit-test.keystore"))
    ap.add_argument("--sizes-doc",
                    default=os.path.join(ROOT, "docs", "release-sizes.md"))
    ap.add_argument("--sizes-only", action="store_true",
                    help="جدول الأحجام من تقارير dist/release الموجودة بس")
    args = ap.parse_args(argv)
    if args.sizes_only:
        rows = []
        for name, source in EXAMPLES:
            rep_path = os.path.join(
                args.out_dir, f"{name}-release-release-report.json")
            apk = os.path.join(args.out_dir, f"{name}-release.apk")
            if not (os.path.isfile(rep_path) and os.path.isfile(apk)):
                print(f"ناقص تقرير/APK: {name}", file=sys.stderr)
                continue
            report = json.load(open(rep_path, encoding="utf-8"))
            dist_apk = os.path.join(ROOT, "dist", f"{name}.apk")
            audit = audit_apk(apk)
            rows.append({
                "name": name, "source": source,
                "dist_bytes": os.path.getsize(dist_apk)
                if os.path.isfile(dist_apk) else None,
                "release_bytes": os.path.getsize(apk),
                "dex_before": report["minify"]["dex_bytes_before"],
                "dex_after": report["minify"]["dex_bytes_after"],
                "package": report["package"],
                "version": f"{report['version_name']} "
                           f"({report['version_code']})",
                "permissions": len(audit["permissions"]),
                "min_sdk": audit["min_sdk"],
                "target_sdk": audit["target_sdk"],
                "problems": audit["problems"],
            })
        write_sizes_doc(rows, args.sizes_doc, os.path.relpath(args.keystore, ROOT))
        print(f"جدول الأحجام: {args.sizes_doc} ({len(rows)} تطبيق)")
        return 0 if len(rows) == len(EXAMPLES) else 1
    if not os.environ.get("SAHL_KEYSTORE_PASSWORD"):
        print("حط SAHL_KEYSTORE_PASSWORD في البيئة (مفتاح اختبار للتدقيق)",
              file=sys.stderr)
        return 2
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(os.path.dirname(args.keystore), exist_ok=True)
    rows, failures = [], []
    for name, source in EXAMPLES:
        if only and name not in only:
            continue
        out = os.path.join(args.out_dir, f"{name}-release.apk")
        print(f"=== {name} ({source}) ===", flush=True)
        try:
            report = build_release(
                os.path.join(ROOT, source), out,
                keystore=args.keystore, alias="sahl-audit-test",
                dname="CN=Sahl Audit Test, O=Mostafa, C=EG")
        except Exception as e:  # noqa: BLE001 - تقرير صريح لكل فشل
            failures.append((name, str(e)))
            print(f"فشل {name}: {e}", file=sys.stderr)
            continue
        dist_apk = os.path.join(ROOT, "dist", f"{name}.apk")
        audit = audit_apk(out)
        rows.append({
            "name": name, "source": source,
            "dist_bytes": os.path.getsize(dist_apk)
            if os.path.isfile(dist_apk) else None,
            "release_bytes": report["apk_size_bytes"],
            "dex_before": report["minify"]["dex_bytes_before"],
            "dex_after": report["minify"]["dex_bytes_after"],
            "minify_tool": report["minify"]["tool"],
            "package": report["package"],
            "version": f"{report['version_name']} ({report['version_code']})",
            "permissions": len(audit["permissions"]),
            "debuggable": audit["debuggable"],
            "min_sdk": audit["min_sdk"], "target_sdk": audit["target_sdk"],
            "problems": audit["problems"],
        })
    if rows and not only:
        write_sizes_doc(rows, args.sizes_doc, os.path.relpath(args.keystore, ROOT))
        print(f"جدول الأحجام: {args.sizes_doc}")
    print(json.dumps({"built": [r["name"] for r in rows],
                      "failures": failures}, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
