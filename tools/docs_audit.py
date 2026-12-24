#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق دقة التوثيق ضد الكود (موجة 24).

بيفحص:
- روابط ماركداون النسبية موجودة فعلاً.
- مسارات `examples/...` و`docs/...` إلخ المذكورة بين علامات كود موجودة.
- أوامر `sahlc.py <cmd>` المذكورة في التوثيق موجودة في CLI فعلاً.
- كل قالب في scaffolder.TEMPLATES موثق في AGENTS.md ودليل القوالب.
- كتل ```sahl في دليل التعلم بتشتغل بالمفسر (إلا بـ--quick).

شغل: python3 tools/docs_audit.py [--quick]
بيرجع 0 لو سليم، 1 لو فيه مشاكل (بيطبعها).
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

DOC_FILES = (sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
             + [os.path.join(ROOT, f) for f in
                ("README.md", "AGENTS.md", "SPEC.md", "CHANGELOG.md")]
             + sorted(glob.glob(os.path.join(
                 ROOT, "examples", "programs*", "README.md"))))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check_links(problems):
    for path in DOC_FILES:
        for m in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", read(path)):
            url = m.group(1).split("#")[0].strip()
            if not url or url.startswith(("http", "mailto:", "#")):
                continue
            target = os.path.normpath(os.path.join(os.path.dirname(path), url))
            if not os.path.exists(target):
                problems.append(f"{os.path.relpath(path, ROOT)}: رابط مكسور {url}")


def check_paths(problems):
    pat = re.compile(
        r"`((?:examples|docs|templates|tests|tools|sahl_lang|stdlib|"
        r"design|integrations|editors|benchmarks)/[^`\s]+)`")
    for path in DOC_FILES:
        for m in pat.finditer(read(path)):
            rel = m.group(1).rstrip(".,:;،)").split("#")[0]
            if any(c in rel for c in "<>*{}|"):
                continue
            if not os.path.exists(os.path.join(ROOT, rel)):
                problems.append(
                    f"{os.path.relpath(path, ROOT)}: مسار مش موجود {rel}")


def check_cli_commands(problems):
    cli = read(os.path.join(ROOT, "sahl_lang", "cli.py"))
    agent_cli = read(os.path.join(ROOT, "sahl_lang", "agent_tools.py"))
    known = set(re.findall(r'add_parser\(\s*"([a-z][a-z-]*)"',
                           cli + agent_cli))
    # أوامر فرعية بتتولد بحلقة (health/audit/... في قائمة)
    for m in re.finditer(r'for _name, _help in \[(.*?)\]:', cli, re.S):
        known |= set(re.findall(r'\("([a-z][a-z-]*)",', m.group(1)))
    for path in DOC_FILES:
        for m in re.finditer(r"sahlc\.py ([a-z][a-z-]*)", read(path)):
            if m.group(1) not in known:
                msg = (f"{os.path.relpath(path, ROOT)}: أمر CLI مش موجود "
                       f"sahlc.py {m.group(1)}")
                if msg not in problems:
                    problems.append(msg)


def check_templates_documented(problems):
    from sahl_lang.scaffolder import TEMPLATES
    agents = read(os.path.join(ROOT, "AGENTS.md"))
    guide_path = os.path.join(ROOT, "docs", "templates-examples-wave24.md")
    guide = read(guide_path) if os.path.exists(guide_path) else ""
    for template in TEMPLATES:
        if f"`{template}`" not in agents:
            problems.append(f"AGENTS.md: القالب {template} مش موثق")
        if f"`{template}`" not in guide:
            problems.append(
                f"docs/templates-examples-wave24.md: القالب {template} مش موثق")


def check_learn_code_blocks(problems):
    path = os.path.join(ROOT, "docs", "learn-in-30-minutes.md")
    blocks = re.findall(r"```sahl\n(.*?)```", read(path), re.S)
    env = dict(os.environ, SAHL_FILES_DIR="/tmp/sahl-docs-audit")
    for i, block in enumerate(blocks):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".sahl", delete=False, encoding="utf-8",
                dir="/tmp") as tmp:
            tmp.write(block)
            tmp_path = tmp.name
        try:
            result = subprocess.run(
                [sys.executable, os.path.join(ROOT, "sahl.py"), tmp_path],
                capture_output=True, text=True, timeout=20, env=env)
            if result.returncode != 0:
                tail = (result.stdout + result.stderr).strip().splitlines()
                problems.append(
                    f"learn-in-30-minutes.md كتلة {i}: "
                    f"{tail[-1] if tail else 'فشل'}")
        except subprocess.TimeoutExpired:
            problems.append(f"learn-in-30-minutes.md كتلة {i}: مهلة")
        finally:
            os.unlink(tmp_path)
    return len(blocks)


def main(argv):
    problems = []
    check_links(problems)
    check_paths(problems)
    check_cli_commands(problems)
    check_templates_documented(problems)
    blocks = 0
    if "--quick" not in argv:
        blocks = check_learn_code_blocks(problems)
    if problems:
        print(f"تدقيق التوثيق: {len(problems)} مشكلة")
        for problem in problems:
            print(" -", problem)
        return 1
    print(f"تدقيق التوثيق سليم: {len(DOC_FILES)} ملف، روابط ومسارات "
          f"وأوامر CLI وقوالب متطابقة مع الكود"
          + (f"، و{blocks} كتلة كود في دليل التعلم اشتغلت" if blocks else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
