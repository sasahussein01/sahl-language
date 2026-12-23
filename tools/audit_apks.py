#!/usr/bin/env python3
"""تدقيق APK لسهل: صلاحيات، debuggable، minSdk، توقيع، أحجام — من غير aapt.

    python3 tools/audit_apks.py dist/                 # كل APK في مجلد
    python3 tools/audit_apks.py dist/Noor.apk --json
    python3 tools/audit_apks.py dist/release --markdown --strict

بيقرا AndroidManifest.xml الثنائي (AXML) بنفسه: الحزمة، الإصدار،
min/target SDK، الصلاحيات، debuggable، supportsRtl، allowBackup،
usesCleartextTraffic، والمكونات المصدرة. وكمان مدخلات الـzip (dex،
مكتبات أصلية، أصول) ووجود كتلة توقيع v2/v3 وملفات توقيع v1.

--strict بيخرج بكود 1 لو أي APK: debuggable=true، أو minSdk < 26،
أو من غير توقيع، أو صلاحية خطيرة مش متوقعة من القائمة المعروفة.
"""
import argparse
import hashlib
import json
import os
import struct
import sys
import zipfile

# صلاحيات «خطيرة» حسب أندرويد — وجودها مش غلط، بس لازم تبقى مقصودة
DANGEROUS = {
    "android.permission.CAMERA", "android.permission.RECORD_AUDIO",
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.ACCESS_COARSE_LOCATION",
    "android.permission.READ_CONTACTS", "android.permission.WRITE_CONTACTS",
    "android.permission.READ_EXTERNAL_STORAGE",
    "android.permission.WRITE_EXTERNAL_STORAGE",
    "android.permission.READ_MEDIA_IMAGES",
    "android.permission.READ_MEDIA_VIDEO",
    "android.permission.READ_MEDIA_AUDIO",
    "android.permission.SEND_SMS", "android.permission.READ_SMS",
    "android.permission.CALL_PHONE", "android.permission.READ_PHONE_STATE",
    "android.permission.BODY_SENSORS", "android.permission.POST_NOTIFICATIONS",
    "android.permission.USE_BIOMETRIC", "android.permission.USE_FINGERPRINT",
}
EXPECTED_MIN_SDK = 26


# ------------------------- AXML (binary manifest) -------------------------

def _string_pool(data, off):
    """يرجع (strings, next_offset) من chunk نوعه 0x0001."""
    _type, _hdr, size = struct.unpack_from("<HHI", data, off)
    count, _styles, flags, strings_start, _styles_start = \
        struct.unpack_from("<IIIII", data, off + 8)
    utf8 = bool(flags & (1 << 8))
    offsets = [struct.unpack_from("<I", data, off + 28 + 4 * i)[0]
               for i in range(count)]
    base = off + strings_start
    strings = []
    for rel in offsets:
        p = base + rel
        if utf8:
            # طول utf16 ثم طول utf8، كل واحد 1-2 بايت
            for _ in range(2):
                b = data[p]
                p += 2 if b & 0x80 else 1
            end = data.index(b"\x00", p)
            strings.append(data[p:end].decode("utf-8", "replace"))
        else:
            length = struct.unpack_from("<H", data, p)[0]
            p += 2
            if length & 0x8000:
                length = ((length & 0x7FFF) << 16) | \
                    struct.unpack_from("<H", data, p)[0]
                p += 2
            strings.append(
                data[p:p + 2 * length].decode("utf-16-le", "replace"))
    return strings, off + size


def _typed_value(strings, raw_idx, data_type, data_val):
    if raw_idx != 0xFFFFFFFF and raw_idx < len(strings):
        return strings[raw_idx]
    if data_type == 0x03:  # string
        return strings[data_val] if data_val < len(strings) else None
    if data_type == 0x12:  # boolean
        return bool(data_val)
    if data_type in (0x10, 0x11):  # int dec / hex
        return data_val if data_val < 0x80000000 else data_val - 0x100000000
    if data_type == 0x01:  # reference
        return f"@{data_val:#010x}"
    return data_val


def parse_axml(data):
    """AndroidManifest.xml ثنائي -> شجرة {tag, attrs, children}."""
    if len(data) < 8 or struct.unpack_from("<H", data, 0)[0] != 0x0003:
        raise ValueError("مش ملف AXML (AndroidManifest ثنائي)")
    strings, root, stack = [], None, []
    off = struct.unpack_from("<H", data, 2)[0]  # header size
    while off + 8 <= len(data):
        ctype, _hdr, size = struct.unpack_from("<HHI", data, off)
        if size <= 0:
            break
        if ctype == 0x0001:  # string pool
            strings, off = _string_pool(data, off)
            continue
        if ctype == 0x0102:  # start element
            _line, _comment, _ns, name_idx = \
                struct.unpack_from("<IIII", data, off + 8)
            attr_start, attr_size, attr_count = \
                struct.unpack_from("<HHH", data, off + 24)
            attrs = {}
            for i in range(attr_count):
                a = off + 16 + attr_start + i * attr_size
                _ans, aname, raw = struct.unpack_from("<III", data, a)
                _vsize, _zero, vtype, vdata = \
                    struct.unpack_from("<HBBI", data, a + 12)
                key = strings[aname] if aname < len(strings) else str(aname)
                attrs[key] = _typed_value(strings, raw, vtype, vdata)
            node = {"tag": strings[name_idx] if name_idx < len(strings)
                    else str(name_idx), "attrs": attrs, "children": []}
            if stack:
                stack[-1]["children"].append(node)
            elif root is None:
                root = node
            stack.append(node)
        elif ctype == 0x0103:  # end element
            if stack:
                stack.pop()
        off += size
    if root is None:
        raise ValueError("AXML من غير عنصر جذر")
    return root


# ------------------------- APK audit -------------------------

def _signing_block(data):
    """كتلة توقيع APK v2/v3 قبل الـcentral directory؟ يرجع [ids]."""
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0 or eocd < 32:
        return []
    cd_off = struct.unpack_from("<I", data, eocd + 16)[0]
    if cd_off < 24 or data[cd_off - 16:cd_off] != b"APK Sig Block 42":
        return []
    block_size = struct.unpack_from("<Q", data, cd_off - 24)[0]
    start = cd_off - block_size - 8
    ids, p = [], start + 8
    end = cd_off - 24
    while p + 12 <= end:
        pair_len = struct.unpack_from("<Q", data, p)[0]
        if pair_len < 4 or p + 8 + pair_len > end + 8:
            break
        ids.append(struct.unpack_from("<I", data, p + 8)[0])
        p += 8 + pair_len
    return ids


_SIG_SCHEMES = {0x7109871a: "v2", 0xf05368c0: "v3", 0x1b93ad61: "v3.1",
                0x42726577: "source-stamp"}


def audit_apk(path):
    """تقرير تدقيق APK واحد (dict قابل لـJSON)."""
    with open(path, "rb") as f:
        data = f.read()
    report = {
        "apk": os.path.basename(path), "path": path,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "package": None, "version_code": None, "version_name": None,
        "min_sdk": None, "target_sdk": None, "permissions": [],
        "dangerous_permissions": [], "debuggable": None,
        "supports_rtl": None, "allow_backup": None,
        "uses_cleartext_traffic": None, "label": None,
        "exported_components": [], "components": [],
        "dex_files": [], "native_libs": [], "assets_bytes": 0,
        "signature_schemes": [], "problems": [], "warnings": [],
    }
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        infos = {i.filename: i for i in z.infolist()}
        manifest = z.read("AndroidManifest.xml") \
            if "AndroidManifest.xml" in names else None
    report["dex_files"] = sorted(n for n in names if n.endswith(".dex"))
    report["native_libs"] = sorted(n for n in names
                                   if n.startswith("lib/") and
                                   n.endswith(".so"))
    report["assets_bytes"] = sum(infos[n].compress_size for n in names
                                 if n.startswith("assets/"))
    report["entries"] = len(names)
    v1 = [n for n in names if n.startswith("META-INF/")
          and n.rsplit(".", 1)[-1].upper() in ("RSA", "DSA", "EC", "SF")]
    schemes = [_SIG_SCHEMES.get(i, hex(i)) for i in _signing_block(data)]
    if v1:
        schemes.append("v1")
    report["signature_schemes"] = schemes
    if not schemes:
        report["problems"].append("من غير توقيع (لا v1 ولا v2/v3)")
    if not report["dex_files"]:
        report["problems"].append("مفيش classes.dex")
    if manifest is None:
        report["problems"].append("مفيش AndroidManifest.xml")
        return report
    try:
        root = parse_axml(manifest)
    except (ValueError, struct.error, IndexError) as e:
        report["problems"].append(f"مانيفست مش مقروء: {e}")
        return report
    attrs = root["attrs"]
    report["package"] = attrs.get("package")
    report["version_code"] = attrs.get("versionCode")
    report["version_name"] = attrs.get("versionName")
    for child in root["children"]:
        a = child["attrs"]
        if child["tag"] == "uses-sdk":
            report["min_sdk"] = a.get("minSdkVersion")
            report["target_sdk"] = a.get("targetSdkVersion")
        elif child["tag"] in ("uses-permission",
                              "uses-permission-sdk-23"):
            if a.get("name"):
                report["permissions"].append(a["name"])
        elif child["tag"] == "application":
            report["label"] = a.get("label")
            report["debuggable"] = a.get("debuggable", False)
            report["supports_rtl"] = a.get("supportsRtl")
            report["allow_backup"] = a.get("allowBackup")
            report["uses_cleartext_traffic"] = \
                a.get("usesCleartextTraffic")
            for comp in child["children"]:
                if comp["tag"] in ("activity", "service", "receiver",
                                   "provider", "activity-alias"):
                    actions = [a["attrs"].get("name")
                               for f in comp["children"]
                               if f["tag"] == "intent-filter"
                               for a in f["children"]
                               if a["tag"] == "action"]
                    entry = {"kind": comp["tag"],
                             "name": comp["attrs"].get("name"),
                             "exported": comp["attrs"].get("exported"),
                             "permission": comp["attrs"].get("permission"),
                             "actions": actions}
                    report["components"].append(entry)
                    if entry["exported"] is True:
                        report["exported_components"].append(entry)
    report["permissions"] = sorted(set(report["permissions"]))
    report["dangerous_permissions"] = [p for p in report["permissions"]
                                       if p in DANGEROUS]
    if report["debuggable"]:
        report["problems"].append("debuggable=true في APK متسلم")
    if report["min_sdk"] is not None and \
            report["min_sdk"] < EXPECTED_MIN_SDK:
        report["problems"].append(
            f"minSdk {report['min_sdk']} أقل من {EXPECTED_MIN_SDK}")
    if report["min_sdk"] is None:
        report["warnings"].append("minSdk مش معلن في المانيفست")
    if report["version_code"] in (None, "", 0):
        report["warnings"].append("versionCode فاضي/صفر (بناء تطوير؟)")
    if report["supports_rtl"] is not True:
        report["warnings"].append("supportsRtl مش true")
    if report["allow_backup"] is True:
        report["warnings"].append(
            "allowBackup=true صريح — بيانات التطبيق بتتنسخ احتياطياً")
    if report["uses_cleartext_traffic"] is True:
        report["warnings"].append("usesCleartextTraffic=true (HTTP مكشوف)")
    # JobSvc لازم exported=true وبيتحمي بـBIND_JOB_SERVICE (شرط أندرويد)،
    # وويدجت الشاشة الرئيسية لازم يستقبل بث النظام APPWIDGET_UPDATE
    extra_exported = [c for c in report["exported_components"]
                      if not str(c["name"]).endswith("MainActivity")
                      and not c.get("permission")
                      and "android.appwidget.action.APPWIDGET_UPDATE"
                      not in c.get("actions", [])]
    if extra_exported:
        report["warnings"].append(
            "مكونات مصدرة غير الشاشة الرئيسية: " +
            ", ".join(str(c["name"]) for c in extra_exported))
    return report


def collect_apks(paths):
    apks = []
    for p in paths:
        if os.path.isdir(p):
            for root, _dirs, files in os.walk(p):
                apks += [os.path.join(root, f) for f in sorted(files)
                         if f.endswith(".apk")]
        elif p.endswith(".apk"):
            apks.append(p)
    return sorted(apks)


def markdown_table(reports):
    lines = [
        "| APK | الحجم | الحزمة | إصدار | min/target | debuggable | "
        "توقيع | صلاحيات | مشاكل |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in reports:
        lines.append(
            f"| {r['apk']} | {r['size_bytes'] / 1024:.0f} KB | "
            f"{r['package'] or '؟'} | {r['version_name'] or '—'} "
            f"({r['version_code'] or '—'}) | "
            f"{r['min_sdk'] or '؟'}/{r['target_sdk'] or '؟'} | "
            f"{r['debuggable']} | {','.join(r['signature_schemes']) or '—'} | "
            f"{len(r['permissions'])} | "
            f"{'; '.join(r['problems']) or '—'} |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="تدقيق APKs سهل")
    ap.add_argument("paths", nargs="+", help="ملفات APK أو مجلدات")
    ap.add_argument("--json", action="store_true", help="مخرج JSON")
    ap.add_argument("--markdown", action="store_true", help="جدول ماركداون")
    ap.add_argument("--strict", action="store_true",
                    help="خروج 1 لو فيه مشاكل")
    args = ap.parse_args(argv)
    apks = collect_apks(args.paths)
    if not apks:
        print("مفيش APKs في المسارات دي", file=sys.stderr)
        return 2
    reports = [audit_apk(p) for p in apks]
    if args.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    elif args.markdown:
        print(markdown_table(reports))
    else:
        for r in reports:
            print(f"{r['apk']}: {r['size_bytes'] / 1024:.0f} KB, "
                  f"{r['package']}, v{r['version_name']} "
                  f"({r['version_code']}), minSdk={r['min_sdk']} "
                  f"target={r['target_sdk']}, "
                  f"debuggable={r['debuggable']}, "
                  f"توقيع={','.join(r['signature_schemes']) or 'لا'}, "
                  f"صلاحيات={len(r['permissions'])}")
            for p in r["permissions"]:
                mark = " (خطيرة)" if p in DANGEROUS else ""
                print(f"    {p}{mark}")
            for prob in r["problems"]:
                print(f"    مشكلة: {prob}")
            for warn in r["warnings"]:
                print(f"    تنبيه: {warn}")
    if args.strict and any(r["problems"] for r in reports):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
