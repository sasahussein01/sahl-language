#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق روابط التوثيق (موجة H) — روابط ماركداون نسبية مكسورة.

بيفحص روابط [نص](هدف) في docs/*.md: الهدف النسبي لازم يشاور
على ملف موجود فعلاً (نسبي لمجلد الوثيقة). الروابط الخارجية
(http/https/mailto) والمراسي (#...) بتتعدى. بيبلغ كل رابط
مكسور باسمه ووثيقته، من غير ما يصلح أو يحذف حاجة.

الاستخدام:
    python3 tools/docs_link_audit.py [--json] [--check]
--check بيرجع 1 لو فيه أي رابط نسبي مكسور.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def build_report(root=ROOT):
    docs_dir = os.path.join(root, "docs")
    broken = []
    checked = 0
    external = 0
    documents = 0
    if os.path.isdir(docs_dir):
        for fn in sorted(os.listdir(docs_dir)):
            if not fn.endswith(".md"):
                continue
            documents += 1
            text = open(os.path.join(docs_dir, fn),
                        encoding="utf-8").read()
            for match in LINK_RE.finditer(text):
                target = match.group(1).strip()
                if target.startswith(("http://", "https://",
                                       "mailto:", "#")):
                    external += 1
                    continue
                path_part = target.split("#")[0]
                if not path_part:
                    continue
                checked += 1
                resolved = os.path.normpath(
                    os.path.join(docs_dir, path_part))
                if not os.path.exists(resolved):
                    broken.append({"document": fn, "target": target})
    return {
        "documents": documents,
        "relative_links_checked": checked,
        "external_links_skipped": external,
        "broken": broken,
        "broken_count": len(broken),
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"وثائق: {report['documents']} — روابط نسبية اتفحصت: "
              f"{report['relative_links_checked']} — خارجية اتعدت: "
              f"{report['external_links_skipped']} — مكسورة: "
              f"{report['broken_count']}")
        for row in report["broken"]:
            print(f"  {row['document']}: {row['target']}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
