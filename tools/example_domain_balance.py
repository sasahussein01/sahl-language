#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""توازن مجالات برامج الأمثلة (موجة H) — مين واخد حقه ومين لأ.

بيصنف برامج examples/programs* حسب كلمة المجال في اسم الملف
(الجزء اللي بعد الرقم)، وبيحسب لكل مجال: العدد، المجلدات اللي
ظهر فيها، ونسبته من الإجمالي. المجالات اللي ظهرت مرة واحدة
بس بتتبلغ كمجالات نحيفة — عشان التوسعة الجاية تبقى متوازنة
مش حشو في مجال واحد.

الاستخدام:
    python3 tools/example_domain_balance.py [--json] [--min N]
--min N: بيرجع 1 لو أي مجال ظهر أقل من N مرة (افتراضياً بلاغ بس).
"""
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROGRAM_DIR_RE = re.compile(r"^programs\d*$")
DOMAIN_RE = re.compile(r"^\d+-([a-z]+)-")


def build_report(root=ROOT):
    examples = os.path.join(root, "examples")
    domains = defaultdict(lambda: {"count": 0, "dirs": set()})
    unclassified = []
    total = 0
    if os.path.isdir(examples):
        for entry in sorted(os.listdir(examples)):
            if not PROGRAM_DIR_RE.match(entry):
                continue
            folder = os.path.join(examples, entry)
            for fn in sorted(os.listdir(folder)):
                if not fn.endswith(".sahl"):
                    continue
                total += 1
                match = DOMAIN_RE.match(fn)
                if match:
                    row = domains[match.group(1)]
                    row["count"] += 1
                    row["dirs"].add(entry)
                else:
                    unclassified.append(f"{entry}/{fn}")
    rows = []
    for name, row in domains.items():
        rows.append({
            "domain": name,
            "count": row["count"],
            "dirs": sorted(row["dirs"]),
            "share_percent": round(row["count"] * 100 / total, 1)
            if total else 0,
        })
    rows.sort(key=lambda r: (-r["count"], r["domain"]))
    return {
        "total_programs": total,
        "domains": rows,
        "domain_count": len(rows),
        "thin_domains": [r["domain"] for r in rows if r["count"] == 1],
        "unclassified": unclassified,
        "unclassified_count": len(unclassified),
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    minimum = 0
    if "--min" in argv:
        idx = argv.index("--min")
        if idx + 1 >= len(argv):
            print("--min محتاج رقم")
            return 2
        minimum = int(argv[idx + 1])
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"برامج: {report['total_programs']} — مجالات مصنفة: "
              f"{report['domain_count']} — غير مصنفة: "
              f"{report['unclassified_count']}")
        for row in report["domains"][:15]:
            print(f"  {row['domain']}: {row['count']} "
                  f"({row['share_percent']}%) في "
                  f"{', '.join(row['dirs'])}")
        if report["thin_domains"]:
            print("  مجالات نحيفة (مرة واحدة): "
                  + ", ".join(report["thin_domains"]))
    if minimum and any(r["count"] < minimum
                       for r in report["domains"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
