#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""سهل (Sahl) — غلاف توافق: التنفيذ الحقيقي في حزمة sahl_lang/.

    python3 sahl.py examples/calculator.sahl
    python3 sahl.py -e 'اطبع "أهلا يا بطل"'
    python3 sahl.py            # REPL
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sahl_lang import VERSION, KEYWORDS, Interpreter, Parser, SahlError, Token, tokenize  # noqa: E402,F401
from sahl_lang.builtins import to_text, truthy  # noqa: E402,F401
from sahl_lang.interpreter import interpreter_main as main  # noqa: E402
from sahl_lang.interpreter import (  # noqa: E402,F401
    BoundMethod, Env, SahlClass, SahlFunction, SahlInstance, SahlThrow)

if __name__ == "__main__":
    sys.exit(main(sys.argv))
