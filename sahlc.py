#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sahlc — مترجم لغة سهل: غلاف توافق، التنفيذ في sahl_lang.cli/project.

    python3 sahlc.py new myapp --template expenses
    python3 sahlc.py run|check|preview|tree|build|export <ملف أو مشروع>
البناء: سهل -> Java -> javac -> d8 -> aapt2 -> zipalign -> apksigner
(محتاج JDK 17 + Android SDK أو مجلد .toolchain جنب الملف).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sahl_lang.cli import main  # noqa: E402
from sahl_lang.project import (  # noqa: E402,F401
    ICON_XML, WORKFLOW_YML, build_apk, export_project, find_toolchain,
    load_config, manifest_xml)

if __name__ == "__main__":
    sys.exit(main())
