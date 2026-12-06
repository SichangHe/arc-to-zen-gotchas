#!/usr/bin/env python3
"""Copy Arc (Chromium) history into a Zen/Firefox places.sqlite.

usage: history_to_places.py ARC_HISTORY PLACES_SQLITE [--container N]
Browser must be closed. Run on a copy of places.sqlite first.
"""
import argparse, shutil, sqlite3, time
from urllib.parse import urlsplit

G = 0x9E3779B9
EPOCH_DELTA_US = 11644473600 * 1_000_000  # 1601 -> 1970


def hs(b):
    h = 0
    for c in b:
        h = ((((h << 5) | (h >> 27)) & 0xFFFFFFFF) ^ c) * G & 0xFFFFFFFF
    return h


def url_hash(url):
    b = url.encode()
    i = b.find(b":")
    prefix = hs(b[:i]) & 0xFFFF if i >= 0 else 0
    return (prefix << 32) + hs(b[:1500])


def origin_parts(url):
    u = urlsplit(url)
    return u.scheme + "://", u.netloc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arc_history")
    ap.add_argument("places")
    ap.add_argument("--container", type=int, default=0, help="userContextId for these visits")
    a = ap.parse_args()

    shutil.copy2(a.places, a.places + f".bak-{int(time.time())}")
    src = sqlite3.connect(f"file:{a.arc_history}?immutable=1", uri=True)
    dst = sqlite3.connect(a.places)
    dst.execute("PRAGMA foreign_keys=OFF")

    origin_ids, place_ids = {}, {}

    def origin_id(prefix, host):
        k = (prefix, host)
        if k not in origin_ids:
            dst.execute("INSERT OR IGNORE INTO moz_origins(prefix, host, frecency) VALUES (?,?,-1)", k)
            origin_ids[k] = dst.execute("SELECT id FROM moz_origins WHERE prefix=? AND host=?", k).fetchone()[0]
        return origin_ids[k]

    def place_id(url, title):
        if url in place_ids:
            return place_ids[url]
        row = dst.execute("SELECT id FROM moz_places WHERE url_hash=? AND url=?", (url_hash(url), url)).fetchone()
        if row:
            pid = row[0]
        else:
            prefix, host = origin_parts(url)
            rev_host = host.split(":")[0][::-1] + "."
            pid = dst.execute(
                "INSERT INTO moz_places(url, title, rev_host, url_hash, frecency, recalc_frecency, origin_id, guid)"
                " VALUES (?,?,?,?,-1,1,?, substr(hex(randomblob(9)),1,12))",
                (url, title, rev_host, url_hash(url), origin_id(prefix, host)),
            ).lastrowid
        place_ids[url] = pid
        return pid

    n = 0
    q = "SELECT u.url, u.title, v.visit_time FROM visits v JOIN urls u ON u.id=v.url"
    for url, title, t in src.execute(q):
        if not url.startswith(("http://", "https://")):
            continue
        pid = place_id(url, title)
        dst.execute(
            "INSERT INTO moz_historyvisits(place_id, visit_date, visit_type, from_visit, source, userContextId)"
            " VALUES (?,?,1,0,0,?)",
            (pid, t - EPOCH_DELTA_US, a.container),
        )
        n += 1
    dst.execute(
        "UPDATE moz_places SET visit_count=(SELECT count(*) FROM moz_historyvisits h WHERE h.place_id=moz_places.id),"
        " last_visit_date=(SELECT max(visit_date) FROM moz_historyvisits h WHERE h.place_id=moz_places.id)"
    )
    dst.commit()
    print(f"inserted {n} visits")


if __name__ == "__main__":
    main()
