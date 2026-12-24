#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رفع جماعي آمن لشجرة سهل كلها إلى GitHub (موجة BH).

المشكلة: الشجرة المحلية ~14.9 ألف ملف، والريموت كان فيه جزء صغير بس.
الرفع ملف-ملف (Contents API أو blob لكل ملف) = آلاف الطلبات وبيخبط
حدود المعدل الثانوية. الحل هنا Git Data API بذكاء:

1. مقارنة محلية/ريموت ببصمة git blob (sha1) — نرفع الجديد/المتغير بس.
2. الملفات النصية بتروح inline جوه POST /git/trees على دفعات
   (content بدل sha) — طلب واحد لمئات الملفات.
3. الباينري (صور/خطوط) بيترفع blob مرة واحدة لكل محتوى فريد
   (تكرار الخطوط والصور بين الأمثلة كبير) ويتشار إليه بـ sha.
4. استبعاد صارم: .toolchain/build/dist/__pycache__ و*.apk/*.aab/
   *.zip/*.idsig ومفاتيح/أسرار. مسح أنماط أسرار قبل أي رفع.
5. مفيش حذف لملفات الريموت، ومفيش force push أبداً: لو main اتحرك
   أثناء الرفع بنوقف قبل الـ commit ونعيد المقارنة.
6. 429 أو 403 بسبب المعدل = وقوف فوري (hard stop) من غير إعادة.

الاستخدام:
    python3 tools/github_bulk_upload.py --dry-run
    python3 tools/github_bulk_upload.py --probe
    python3 tools/github_bulk_upload.py --message "Sahl full tree upload"
    python3 tools/github_bulk_upload.py --only docs/wave-bh-github.md --message "..."

الحالة (blobs اترفعت) بتتسجل في /tmp/sahl-bh-upload-state.json
عشان إعادة التشغيل ما تكررش رفع الباينري. مفيش أسرار بتتطبع:
التوثيق surrogate من custom.github على api.github.com بس.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import stat
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = "/repos/sasahussein01/sahl-language"
BRANCH = "main"
STATE = "/tmp/sahl-bh-upload-state.json"
SKIP_DIRS = {".toolchain", "build", "dist", "__pycache__",
             ".sahl", ".sahl-cache", ".git"}
EXCL_EXT = {".apk", ".aab", ".idsig", ".zip", ".class", ".dex",
            ".so", ".jar", ".keystore", ".jks", ".pem", ".key",
            ".pyc", ".o", ".a"}
SECRET_PAT = re.compile(
    rb"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    rb"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    rb"|xox[baprs]-[A-Za-z0-9-]{10,})")
MAX_BATCH_ENTRIES = 700
MAX_BATCH_BYTES = 2_500_000
PACE_SECONDS = 0.8


class RateStop(Exception):
    pass


def api(method, path, body=None):
    data = (json.dumps(body, ensure_ascii=False).encode("utf-8")
            if body is not None else None)
    req = urllib.request.Request("https://api.github.com" + path,
                                 data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data:
        req.add_header("Content-Type", "application/json")
    add_surrogate_to_request(req, "custom.github",
                             allowed_hosts=["api.github.com"])
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return resp.status, resp.headers, read_json_response(resp)
    except urllib.error.HTTPError as exc:
        text = exc.read().decode(errors="replace")[:600]
        remaining = exc.headers.get("X-RateLimit-Remaining")
        if exc.code == 429 or (exc.code == 403 and (
                remaining == "0" or "rate limit" in text.lower()
                or "secondary" in text.lower())):
            raise RateStop(f"{method} {path} -> {exc.code} rate: {text}")
        raise SystemExit(f"{method} {path} -> {exc.code}: {text}")


def git_blob_sha(data):
    return hashlib.sha1(
        b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def scan_local(only=None):
    """{path: (sha, size, is_binary, mode)} للشجرة الآمنة."""
    local = {}
    paths = []
    if only:
        paths = list(only)
    else:
        for dirpath, dirs, filenames in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in filenames:
                paths.append(os.path.relpath(
                    os.path.join(dirpath, fn), ROOT))
    for rel in sorted(paths):
        full = os.path.join(ROOT, rel)
        if not os.path.isfile(full):
            continue
        if os.path.splitext(rel)[1].lower() in EXCL_EXT:
            continue
        base = os.path.basename(rel)
        if base == ".env" or base.startswith(".env."):
            continue
        data = open(full, "rb").read()
        if SECRET_PAT.search(data):
            raise SystemExit(f"نمط سر محتمل في {rel} — وقوف قبل الرفع")
        is_binary = b"\x00" in data[:8192]
        if not is_binary:
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                is_binary = True
        mode = ("100755" if os.stat(full).st_mode & stat.S_IXUSR
                else "100644")
        # المحتوى بيتحفظ في الذاكرة: اللقطة ثابتة حتى لو موجات
        # تانية بتكتب في الشجرة أثناء الرفع (تعديلاتها للرفعة الجاية)
        local[rel] = (git_blob_sha(data), len(data), is_binary, mode, data)
    return local


def remote_state():
    _, _, ref = api("GET", f"{REPO}/git/refs/heads/{BRANCH}")
    main_sha = ref["object"]["sha"]
    _, _, commit = api("GET", f"{REPO}/git/commits/{main_sha}")
    tree_sha = commit["tree"]["sha"]
    _, headers, tree = api(
        "GET", f"{REPO}/git/trees/{tree_sha}?recursive=1")
    if tree.get("truncated"):
        raise SystemExit("شجرة الريموت مقصوصة (truncated) — وقوف")
    blobs = {e["path"]: e["sha"] for e in tree["tree"]
             if e["type"] == "blob"}
    return main_sha, tree_sha, blobs, headers.get("X-RateLimit-Remaining")


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"uploaded_blobs": {}}


def save_state(state):
    json.dump(state, open(STATE, "w"))


def make_batches(todo, local):
    batches, current, current_bytes = [], [], 0
    for rel in todo:
        size = local[rel][1]
        if current and (len(current) >= MAX_BATCH_ENTRIES
                        or current_bytes + size > MAX_BATCH_BYTES):
            batches.append(current)
            current, current_bytes = [], 0
        current.append(rel)
        current_bytes += size
    if current:
        batches.append(current)
    return batches


def probe():
    """Tree تجريبي غير مربوط بـ commit: يثبت inline content والباينري."""
    main_sha, tree_sha, blobs, remaining = remote_state()
    print(f"main={main_sha[:7]} remote_blobs={len(blobs)} "
          f"rate_remaining={remaining}")
    sample = "docs/wave-bh-github.md"
    if not os.path.exists(os.path.join(ROOT, sample)):
        sample = "LICENSE"
    data = open(os.path.join(ROOT, sample), "rb").read()
    _, _, tree = api("POST", REPO + "/git/trees", {
        "base_tree": tree_sha,
        "tree": [{"path": "docs/.bh-probe.txt", "mode": "100644",
                  "type": "blob",
                  "content": data.decode("utf-8")}]})
    print(f"probe tree={tree['sha'][:7]} expected_blob="
          f"{git_blob_sha(data)[:7]} (unreferenced, main untouched)")


def upload(message, only=None, dry_run=False):
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    local = scan_local(only)
    main_sha, tree_sha, remote, remaining = remote_state()
    todo = sorted(p for p, (sha, *_r) in local.items()
                  if remote.get(p) != sha)
    new = [p for p in todo if p not in remote]
    changed = [p for p in todo if p in remote]
    binary = [p for p in todo if local[p][2]]
    unique_binary = {local[p][0] for p in binary}
    print(f"snapshot={started} local_safe={len(local)} "
          f"remote_blobs={len(remote)} todo={len(todo)} "
          f"new={len(new)} changed={len(changed)} "
          f"todo_bytes={sum(local[p][1] for p in todo)} "
          f"binary_files={len(binary)} unique_binary={len(unique_binary)} "
          f"rate_remaining={remaining}")
    if dry_run or not todo:
        print("dry-run/no-op: مفيش رفع")
        return {"todo": len(todo), "commit": None}
    state = load_state()
    # 1) blobs الباينري الفريدة بس
    blob_posts = 0
    by_sha = {}
    for rel in binary:
        by_sha.setdefault(local[rel][0], rel)
    for sha, rel in sorted(by_sha.items()):
        if sha in state["uploaded_blobs"]:
            continue
        data = local[rel][4]
        _, _, blob = api("POST", REPO + "/git/blobs", {
            "content": base64.b64encode(data).decode(),
            "encoding": "base64"})
        if blob["sha"] != sha:
            raise SystemExit(f"blob sha mismatch {rel}")
        state["uploaded_blobs"][sha] = rel
        save_state(state)
        blob_posts += 1
        time.sleep(PACE_SECONDS)
    print(f"binary blob posts={blob_posts} "
          f"(cached={len(by_sha) - blob_posts})")
    # 2) دفعات trees: نص inline + باينري بـ sha، متسلسلة على base
    batches = make_batches(todo, local)
    base = tree_sha
    for index, batch in enumerate(batches, 1):
        entries = []
        for rel in batch:
            sha, _size, is_binary, mode, data = local[rel]
            if is_binary:
                entries.append({"path": rel, "mode": mode,
                                "type": "blob", "sha": sha})
            else:
                entries.append({"path": rel, "mode": mode,
                                "type": "blob",
                                "content": data.decode("utf-8")})
        _, headers, tree = api("POST", REPO + "/git/trees",
                               {"base_tree": base, "tree": entries})
        base = tree["sha"]
        print(f"batch {index}/{len(batches)} files={len(batch)} "
              f"tree={base[:7]} "
              f"rate_remaining={headers.get('X-RateLimit-Remaining')}")
        time.sleep(PACE_SECONDS)
    # 3) لو main اتحرك: وقوف من غير commit (الأشجار اليتيمة غير ضارة)
    _, _, ref = api("GET", f"{REPO}/git/refs/heads/{BRANCH}")
    if ref["object"]["sha"] != main_sha:
        raise SystemExit(
            f"main اتحرك {main_sha[:7]} -> "
            f"{ref['object']['sha'][:7]} أثناء الرفع — مفيش commit، "
            "شغل الأداة تاني للمقارنة الجديدة")
    _, _, commit = api("POST", REPO + "/git/commits", {
        "message": message, "tree": base, "parents": [main_sha]})
    api("PATCH", f"{REPO}/git/refs/heads/{BRANCH}",
        {"sha": commit["sha"], "force": False})
    print(f"commit={commit['sha']} parent={main_sha[:7]} "
          f"files={len(todo)} batches={len(batches)}")
    # 4) تحقق: شجرة الريموت الجديدة تطابق بصمات اللقطة
    _, _, tree = api("GET", f"{REPO}/git/trees/{base}?recursive=1")
    remote_after = {e["path"]: e["sha"] for e in tree["tree"]
                    if e["type"] == "blob"}
    mismatch = [p for p in todo if remote_after.get(p) != local[p][0]]
    print(f"verify remote_blobs_after={len(remote_after)} "
          f"mismatch={len(mismatch)}")
    if mismatch:
        raise SystemExit(f"عدم تطابق بعد الرفع: {mismatch[:10]}")
    return {"todo": len(todo), "new": len(new), "changed": len(changed),
            "commit": commit["sha"], "parent": main_sha,
            "batches": len(batches), "blob_posts": blob_posts,
            "remote_after": len(remote_after), "snapshot": started}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--message", default="Sahl full tree upload (wave BH)")
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args(argv)
    try:
        if args.probe:
            probe()
        else:
            result = upload(args.message, only=args.only,
                            dry_run=args.dry_run)
            print(json.dumps(result, ensure_ascii=False))
    except RateStop as exc:
        print(f"RATE HARD STOP: {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
