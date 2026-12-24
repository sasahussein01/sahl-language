#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# أداة موجة F: تدقيق جودة ملف CSV محلي (قراءة بس، مفيش شبكة).
# بيحسب: صفوف/أعمدة، قيم مفقودة لكل عمود ونسبتها، صفوف مكررة،
# أعمدة رقمية (أدنى/أعلى/متوسط)، ودرجة جودة مرجحة زي
# درجة_جودة_بيانات_كلية_تحليل في stdlib/تحليل_بيانات.sahl
# (اكتمال 0.4 + عدم تكرار 0.4 + اتساق أنواع 0.2 — اتساق هنا
# نسبة الخلايا الرقمية في الأعمدة الرقمية الغالبة).
# الاستخدام: python3 tools/data_quality_audit.py data.csv [--json]
# حد صريح: تدقيق وصفي لملف واحد، مش تنظيف ولا تعديل ولا حكم
# على صحة المحتوى نفسه.
import csv
import json
import sys


def audit(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        return {"file": path, "rows": 0, "columns": 0,
                "quality_score": 0, "error": "الملف فاضي"}
    header, data = rows[0], rows[1:]
    cols = len(header)
    total_cells = len(data) * cols
    missing_per_col = {}
    numeric = {}
    consistent_cells = 0
    for i, name in enumerate(header):
        values = [(r[i] if i < len(r) else "") for r in data]
        missing = sum(1 for v in values if v.strip() == "")
        missing_per_col[name] = {
            "missing": missing,
            "missing_percent": round(missing / len(data) * 100, 2)
            if data else 0,
        }
        nums = []
        for v in values:
            try:
                nums.append(float(v))
            except ValueError:
                pass
        # عمود رقمي غالب: أكتر من نص الخلايا غير الفارغة أرقام
        non_empty = len(data) - missing
        if non_empty and len(nums) > non_empty / 2:
            numeric[name] = {
                "count": len(nums),
                "min": min(nums),
                "max": max(nums),
                "mean": round(sum(nums) / len(nums), 4),
            }
            consistent_cells += len(nums)
        else:
            consistent_cells += non_empty
    seen = set()
    duplicates = 0
    for r in data:
        key = tuple(r)
        if key in seen:
            duplicates += 1
        seen.add(key)
    missing_total = sum(v["missing"] for v in missing_per_col.values())
    completeness = (100 - missing_total / total_cells * 100
                    if total_cells else 0)
    uniqueness = (100 - duplicates / len(data) * 100 if data else 0)
    consistency = (consistent_cells / (total_cells - missing_total) * 100
                   if total_cells - missing_total else 0)
    score = round(completeness * 0.4 + uniqueness * 0.4
                  + consistency * 0.2, 2)
    return {
        "file": path,
        "rows": len(data),
        "columns": cols,
        "header": header,
        "missing_per_column": missing_per_col,
        "missing_percent": round(missing_total / total_cells * 100, 2)
        if total_cells else 0,
        "duplicate_rows": duplicates,
        "duplicate_percent": round(duplicates / len(data) * 100, 2)
        if data else 0,
        "numeric_columns": numeric,
        "completeness_percent": round(completeness, 2),
        "uniqueness_percent": round(uniqueness, 2),
        "consistency_percent": round(consistency, 2),
        "quality_score": score,
    }


def main(argv):
    args = [a for a in argv[1:] if a != "--json"]
    if len(args) != 1:
        print("الاستخدام: python3 tools/data_quality_audit.py "
              "data.csv [--json]", file=sys.stderr)
        return 2
    try:
        report = audit(args[0])
    except OSError as e:
        print(f"مش قادر أقرا الملف: {e}", file=sys.stderr)
        return 1
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"الملف: {report['file']}")
        print(f"صفوف: {report['rows']} — أعمدة: {report['columns']}")
        print(f"قيم مفقودة: {report['missing_percent']}% — "
              f"صفوف مكررة: {report['duplicate_rows']} "
              f"({report['duplicate_percent']}%)")
        for name, info in report["missing_per_column"].items():
            print(f"  {name}: مفقود {info['missing']} "
                  f"({info['missing_percent']}%)")
        for name, info in report["numeric_columns"].items():
            print(f"  رقمي {name}: أدنى {info['min']} — "
                  f"أعلى {info['max']} — متوسط {info['mean']}")
        print(f"درجة الجودة: {report['quality_score']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
