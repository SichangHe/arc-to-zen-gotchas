#!/usr/bin/env python3
"""Find userscripts (// ==UserScript== headers) anywhere in a JSON dump and zip them as .user.js for Violentmonkey.

usage: export_userscripts.py DUMP.json OUT.zip
Make DUMP.json with leveldb_log_dump.py on the "User JavaScript and CSS" extension's settings folder.
"""
import json, re, sys, zipfile


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def main():
    if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    seen, n = set(), 0
    with zipfile.ZipFile(sys.argv[2], "w") as z:
        for s in strings(json.load(open(sys.argv[1]))):
            if "==UserScript==" not in s or s in seen:
                continue
            seen.add(s)
            m = re.search(r"@name\s+(.+)", s)
            name = re.sub(r"[^\w.-]+", "_", m.group(1).strip() if m else f"script{n}")
            z.writestr(f"{name}.user.js", s)
            n += 1
    print(f"wrote {n} userscripts")


if __name__ == "__main__":
    main()
