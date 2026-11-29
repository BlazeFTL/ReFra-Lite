import os
import re
import sys

ROOT = os.environ.get("REPO_ROOT") or os.getcwd()
_errors = []


def _p(rel):
    return os.path.join(ROOT, rel)


def read(rel):
    with open(_p(rel), encoding="utf-8", newline="") as f:
        return f.read()


def write(rel, text):
    os.makedirs(os.path.dirname(_p(rel)), exist_ok=True)
    with open(_p(rel), "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _fail(rel, msg):
    _errors.append(f"{rel}: {msg}")
    print(f"FAIL {rel}: {msg}", file=sys.stderr)


def rep(rel, old, new, count=1):
    try:
        s = read(rel)
    except FileNotFoundError:
        return _fail(rel, "file not found")
    n = s.count(old)
    if n == 0:
        return _fail(rel, f"anchor not found (already patched?): {old[:90]!r}")
    if n != count:
        return _fail(rel, f"anchor matched {n}x, expected {count}: {old[:90]!r}")
    write(rel, s.replace(old, new))
    print(f"ok   {rel}")


def sub(rel, pattern, repl, count=1, flags=re.M | re.S):
    try:
        s = read(rel)
    except FileNotFoundError:
        return _fail(rel, "file not found")
    out, n = re.subn(pattern, repl, s, flags=flags)
    if n == 0:
        return _fail(rel, f"pattern not found (already patched?): {pattern[:90]!r}")
    if n != count:
        return _fail(rel, f"pattern matched {n}x, expected {count}: {pattern[:90]!r}")
    write(rel, out)
    print(f"ok   {rel}")


def new_file(rel, text):
    write(rel, text)
    print(f"new  {rel}")


def add_import(rel, line):
    try:
        s = read(rel)
    except FileNotFoundError:
        return _fail(rel, "file not found")
    if re.search(r"^" + re.escape(line) + r"\s*$", s, flags=re.M):
        return
    m = re.search(r"^import .*$", s, flags=re.M)
    if not m:
        return _fail(rel, "no import block")
    write(rel, s[: m.start()] + line + "\n" + s[m.start():])
    print(f"imp  {rel}: {line}")


def done():
    if _errors:
        print(f"\n{len(_errors)} patch step(s) failed. Upstream changed; update the anchors above.", file=sys.stderr)
        sys.exit(1)
