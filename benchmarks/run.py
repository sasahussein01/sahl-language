#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياسات أداء سهل: المفسر مقابل Python مقابل Java المولّد (javac).

    python3 benchmarks/run.py            # القياس الكامل + results.json
    python3 benchmarks/run.py --quick    # أحجام صغيرة للتحقق السريع

الطريقة بصراحة:
- نفس الخوارزمية ونفس المدخل في الثلاثة، والنتيجة (checksum) لازم
  تتطابق وإلا القياس بيقف بخطأ.
- مفسر سهل وPython: توقيت داخل نفس العملية (من غير زمن بدء العملية)،
  إحماء مرة + وسيط 5 مرات.
- Java المولّد: نفس مصدر سهل بيتحول بـ transpile لـ MainActivity.java
  الحقيقي، بيترجم بـ javac مع runtime/ وandroid.jar، وبيتنادى على
  الدوال المولّدة نفسها بالانعكاس على JVM سطح مكتب (HotSpot) بعد
  إحماء. ده وكيل (proxy) لمسار الكود المترجم، مش أرقام جهاز أندرويد:
  ART على الهاتف مختلف، والمحاكي هنا من غير KVM فأرقامه مش ممثلة.
- بدء التشغيل: وكيل بس — زمن بدء عملية فارغة/أهلا + أحجام APK وdex.
"""
import io
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

QUICK = "--quick" in sys.argv
REPS = 3 if QUICK else 5

SAHL_SRC = """
دالة فيب(ن) {
    لو ن < 2 { رجع ن }
    رجع فيب(ن - 1) + فيب(ن - 2)
}
دالة حلقة(ن) {
    متغير مجموع = 0
    كرر ع من 1 الى ن {
        مجموع = (مجموع + ع * ع) % 1000003
    }
    رجع مجموع
}
دالة فرز(ن) {
    متغير ق = []
    متغير بذرة = 12345
    كرر ع من 1 الى ن {
        بذرة = (بذرة * 48271) % 2147483647
        ضيف(ق، بذرة % 100000)
    }
    متغير مرتبة_ق = ق.مرتبة()
    رجع مرتبة_ق[0] + مرتبة_ق[ن // 2] + مرتبة_ق[ن - 1]
}
دالة نصوص(ن) {
    متغير س = ""
    كرر ع من 1 الى ن {
        س = س + "سهل"
    }
    رجع طول(س)
}
"""

WORKLOADS = [
    # (key, arabic label, sahl fn, size, python fn)
    ("fib", "فيبوناتشي تكراري", "فيب", 20 if QUICK else 25, None),
    ("loop", "حلقة حسابية", "حلقة", 100_000 if QUICK else 1_000_000, None),
    ("sort", "توليد وفرز قائمة", "فرز", 2_000 if QUICK else 20_000, None),
    ("string", "بناء نص بالتجميع", "نصوص", 2_000 if QUICK else 20_000, None),
]


def py_fib(n):
    return n if n < 2 else py_fib(n - 1) + py_fib(n - 2)


def py_loop(n):
    total = 0
    for i in range(1, n + 1):
        total = (total + i * i) % 1000003
    return total


def py_sort(n):
    seed, lst = 12345, []
    for _ in range(n):
        seed = (seed * 48271) % 2147483647
        lst.append(seed % 100000)
    lst = sorted(lst)
    return lst[0] + lst[n // 2] + lst[n - 1]


def py_string(n):
    s = ""
    for _ in range(n):
        s = s + "سهل"
    return len(s)


PY_FNS = {"fib": py_fib, "loop": py_loop, "sort": py_sort, "string": py_string}


def median_ms(fn, reps=REPS):
    fn()  # إحماء
    times, result = [], None
    for _ in range(reps):
        t0 = time.perf_counter()
        result = fn()
        times.append((time.perf_counter() - t0) * 1000)
    return statistics.median(times), result, times


def bench_sahl(fn_name, size):
    from sahl import Interpreter
    code = SAHL_SRC + f"\nاطبع {fn_name}({size})\n"

    def run():
        out = io.StringIO()
        Interpreter(out=out).run(code)
        return int(float(out.getvalue().strip()))

    return median_ms(run)


def bench_java(sizes):
    """يرجع {key: (median_ms, result)} أو None لو الأدوات مش موجودة."""
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    java = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
    android_jar = os.path.join(
        ROOT, ".toolchain", "android-sdk", "platforms", "android-34",
        "android.jar")
    if not all(os.path.exists(p) for p in (javac, java, android_jar)):
        print("تنبيه: JDK/android.jar مش موجودين — تخطي Java المولّد")
        return None
    from transpiler import transpile
    app_src = SAHL_SRC + '\nتطبيق "قياس" {\n    عنوان نص(فيب(5))\n}\n'
    java_src, _name, _perms = transpile(app_src)
    methods = {}
    for _key, _label, fn_name, _size, _ in WORKLOADS:
        m = re.search(r"private Object (v_\w+)\(Object \w+\) \{ // "
                      + re.escape(fn_name) + r"(?: \(سطر \d+\))?\n", java_src)
        if not m:
            raise RuntimeError(f"الدالة المولّدة {fn_name} مش موجودة في Java")
        methods[fn_name] = m.group(1)
    harness = """
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class Harness {
  public static void main(String[] a) throws Exception {
    Field f = Unsafe.class.getDeclaredField("theUnsafe");
    f.setAccessible(true);
    Unsafe u = (Unsafe) f.get(null);
    Class<?> c = Class.forName("com.mostafa.sahlapp.MainActivity");
    Object inst = u.allocateInstance(c);
    Method m = c.getDeclaredMethod(a[0], Object.class);
    m.setAccessible(true);
    long arg = Long.parseLong(a[1]);
    int reps = Integer.parseInt(a[2]);
    Object r = null;
    for (int i = 0; i < 2; i++) r = m.invoke(inst, arg);
    for (int i = 0; i < reps; i++) {
      long t0 = System.nanoTime();
      r = m.invoke(inst, arg);
      long t1 = System.nanoTime();
      System.out.println(((t1 - t0) / 1e6) + " " + r);
    }
  }
}
"""
    runtime = []
    for dirpath, _dirs, files in os.walk(os.path.join(ROOT, "runtime")):
        runtime += [os.path.join(dirpath, f) for f in files
                    if f.endswith(".java")]
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        pkg = os.path.join(tmp, "com", "mostafa", "sahlapp")
        os.makedirs(pkg)
        with open(os.path.join(pkg, "MainActivity.java"), "w",
                  encoding="utf-8") as fh:
            fh.write(java_src)
        with open(os.path.join(tmp, "Harness.java"), "w",
                  encoding="utf-8") as fh:
            fh.write(harness)
        classes = os.path.join(tmp, "classes")
        os.makedirs(classes)
        proc = subprocess.run(
            [javac, "-encoding", "UTF-8", "-cp", android_jar, "-d", classes]
            + runtime + [os.path.join(pkg, "MainActivity.java"),
                         os.path.join(tmp, "Harness.java")],
            capture_output=True, text=True, timeout=600)
        if proc.returncode != 0:
            raise RuntimeError("javac فشل:\n" + proc.stderr[:3000])
        for key, _label, fn_name, size, _ in WORKLOADS:
            proc = subprocess.run(
                [java, "-cp", classes + os.pathsep + android_jar,
                 "Harness", methods[fn_name], str(size), str(REPS + 2)],
                capture_output=True, text=True, timeout=600)
            if proc.returncode != 0:
                raise RuntimeError(f"تشغيل Java {key} فشل:\n{proc.stderr[:2000]}")
            times, result = [], None
            for line in proc.stdout.strip().splitlines():
                ms, res = line.split()
                times.append(float(ms))
                result = int(float(res))
            out[key] = (statistics.median(times), result, times)
    return out


def compiler_bench():
    """زمن تحويل 300 دالة (دلالي + توليد Java) — موجة 19."""
    from transpiler import transpile
    src = "\n".join(
        f"دالة ف{i}(أ، ب) {{ متغير س = أ * ب + {i} لو س > 10 {{ س -= 1 }} رجع س }}"
        for i in range(300)) + '\nتطبيق "س" { عنوان نص(ف0(1،2)) }\n'
    ms, java, _times = median_ms(lambda: transpile(src)[0])
    return {"transpile_300_fns_ms": ms, "java_chars": len(java)}


def startup_proxy():
    def wall(cmd, reps=5):
        times = []
        for _ in range(reps):
            t0 = time.perf_counter()
            subprocess.run(cmd, capture_output=True, timeout=120)
            times.append((time.perf_counter() - t0) * 1000)
        return statistics.median(times)

    data = {
        "python_empty_ms": wall([sys.executable, "-c", "pass"]),
        "sahl_hello_ms": wall([sys.executable,
                               os.path.join(ROOT, "sahl.py"),
                               "-e", 'اطبع "أهلا"']),
    }
    java = os.path.join(ROOT, ".toolchain", "jdk", "bin", "java")
    javac = os.path.join(ROOT, ".toolchain", "jdk", "bin", "javac")
    if os.path.exists(java) and os.path.exists(javac):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "Hello.java")
            with open(src, "w") as fh:
                fh.write('public class Hello { public static void '
                         'main(String[] a) { System.out.println("hi"); } }')
            subprocess.run([javac, "-d", tmp, src], capture_output=True,
                           timeout=300)
            data["java_hello_ms"] = wall([java, "-cp", tmp, "Hello"])
    apks = {}
    dist = os.path.join(ROOT, "dist")
    for name in ("Showcase.apk", "Showcase-release.apk", "SahlBrowser.apk",
                 "Yawmy.apk", "Noor.apk"):
        path = os.path.join(dist, name)
        if os.path.isfile(path):
            dex = None
            with zipfile.ZipFile(path) as z:
                for info in z.infolist():
                    if info.filename.endswith(".dex"):
                        dex = (dex or 0) + info.file_size
            apks[name] = {"apk_bytes": os.path.getsize(path),
                          "dex_bytes": dex}
    data["apks"] = apks
    return data


def main():
    print(f"البيئة: {platform.platform()} | Python {platform.python_version()}"
          f" | معالجات {os.cpu_count()} | حمل {os.getloadavg()}")
    sizes = {k: s for k, _l, _f, s, _ in WORKLOADS}
    java_results = bench_java(sizes)
    rows = []
    for key, label, fn_name, size, _ in WORKLOADS:
        sahl_ms, sahl_res, _ = bench_sahl(fn_name, size)
        py_ms, py_res, _ = median_ms(lambda: PY_FNS[key](size))
        row = {"key": key, "label": label, "size": size,
               "sahl_interp_ms": sahl_ms, "python_ms": py_ms,
               "result": sahl_res}
        if sahl_res != py_res:
            raise RuntimeError(f"{key}: نتيجة سهل {sahl_res} != Python {py_res}")
        if java_results:
            j_ms, j_res, _ = java_results[key]
            if j_res != sahl_res:
                raise RuntimeError(f"{key}: نتيجة Java {j_res} != سهل {sahl_res}")
            row["java_generated_ms"] = j_ms
        rows.append(row)
        print(f"{label} ({size}): مفسر سهل {sahl_ms:.1f}ms | "
              f"Python {py_ms:.1f}ms"
              + (f" | Java مولّد {row['java_generated_ms']:.2f}ms"
                 if java_results else "")
              + f" | نتيجة {sahl_res}")
    startup = startup_proxy()
    print("وكيل بدء التشغيل:", json.dumps(startup, ensure_ascii=False))
    compiler = compiler_bench()
    print("المترجم:", json.dumps(compiler, ensure_ascii=False))
    results = {
        "date": time.strftime("%Y-%m-%d %H:%M %Z"),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "cpus": os.cpu_count(),
        "loadavg": os.getloadavg(),
        "quick": QUICK,
        "reps_median_of": REPS,
        "workloads": rows,
        "startup_proxy": startup,
        "compiler": compiler,
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)
    print(f"اتكتب {out_path}")


if __name__ == "__main__":
    main()
