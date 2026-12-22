#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""محول سهل -> Java: غلاف توافق، التنفيذ في sahl_lang.codegen."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sahl_lang.codegen import (  # noqa: E402,F401
    BUILTINS, PERMISSION_MAP, Codegen, java_ident, java_string, transpile)

if __name__ == "__main__":
    print("استخدم: python3 sahlc.py build <ملف أو مشروع> -o app.apk")
