#!/usr/bin/env python3
import io, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter
root = os.path.join(os.path.dirname(__file__), "..", "examples", "programs10")
files = sorted(f for f in os.listdir(root) if f.endswith(".sahl"))
assert len(files) == 30, files
for name in files:
    out = io.StringIO()
    Interpreter(out=out).run(open(os.path.join(root, name), encoding="utf-8").read())
    assert out.getvalue().strip(), name
    print("✓", name)
print("30/30 programs10 passed")
