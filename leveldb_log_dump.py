#!/usr/bin/env python3
"""Dump key/value puts from a LevelDB .log file (e.g. Chromium "Local Extension Settings/<id>/*.log") as JSON.

usage: leveldb_log_dump.py LOGFILE > out.json
Small stores live only in the .log; larger ones also have .ldb tables this does not read.
"""
import json, struct, sys

BLOCK = 32 * 1024
FULL, FIRST, MIDDLE, LAST = 1, 2, 3, 4


def records(data):
    buf, pos = b"", 0
    while pos + 7 <= len(data):
        left = BLOCK - pos % BLOCK
        if left < 7:  # trailer padding
            pos += left
            continue
        _crc, length, typ = struct.unpack_from("<IHB", data, pos)
        frag = data[pos + 7 : pos + 7 + length]
        pos += 7 + length
        if typ == FULL:
            yield frag
        elif typ == FIRST:
            buf = frag
        elif typ == MIDDLE:
            buf += frag
        elif typ == LAST:
            yield buf + frag
        elif typ == 0:
            break


def varint(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        if c < 0x80:
            return r, i
        s += 7


def batch(b):
    i, count = 12, struct.unpack_from("<I", b, 8)[0]  # seq(8) + count(4)
    for _ in range(count):
        tag = b[i]
        i += 1
        n, i = varint(b, i)
        key = b[i : i + n]
        i += n
        if tag == 1:
            n, i = varint(b, i)
            yield key, b[i : i + n]
            i += n
        else:
            yield key, None


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    out = {}
    for rec in records(open(sys.argv[1], "rb").read()):
        for k, v in batch(rec):
            k = k.decode("utf-8", "replace")
            if v is None:
                out.pop(k, None)
                continue
            v = v.decode("utf-8", "replace")
            try:
                v = json.loads(v)
            except ValueError:
                pass
            out[k] = v
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
