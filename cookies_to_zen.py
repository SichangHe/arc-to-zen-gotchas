#!/usr/bin/env python3
"""Decrypt Arc cookies and write them into a Zen/Firefox cookies.sqlite.

usage: cookies_to_zen.py ARC_COOKIES ZEN_COOKIES_SQLITE [--container N]
Needs `cryptography`. Reads the "Arc Safe Storage" Keychain password (macOS prompts).
"""
import argparse, hashlib, shutil, sqlite3, subprocess, time
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

EPOCH_DELTA_US = 11644473600 * 1_000_000


def key():
    pw = subprocess.check_output(["security", "find-generic-password", "-w", "-s", "Arc Safe Storage"]).strip()
    return hashlib.pbkdf2_hmac("sha1", pw, b"saltysalt", 1003, 16)


def decrypt(k, blob, host, db_version):
    if not blob.startswith(b"v10"):
        return blob.decode()
    d = Cipher(algorithms.AES(k), modes.CBC(b" " * 16)).decryptor()
    p = d.update(blob[3:]) + d.finalize()
    p = p[: -p[-1]]  # PKCS7
    if db_version >= 24:  # value is prefixed by SHA-256(host)
        assert p[:32] == hashlib.sha256(host.encode()).digest()
        p = p[32:]
    return p.decode()


def to_unix_us(t):
    return max(t - EPOCH_DELTA_US, 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arc_cookies")
    ap.add_argument("zen_cookies")
    ap.add_argument("--container", type=int, default=0, help="userContextId (0 = no container)")
    a = ap.parse_args()

    shutil.copy2(a.zen_cookies, a.zen_cookies + f".bak-{int(time.time())}")
    src = sqlite3.connect(f"file:{a.arc_cookies}?immutable=1", uri=True)
    ver = int(src.execute("SELECT value FROM meta WHERE key='version'").fetchone()[0])
    dst = sqlite3.connect(a.zen_cookies)
    oa = f"^userContextId={a.container}" if a.container else ""
    k, n, bad = key(), 0, 0
    rows = src.execute(
        "SELECT host_key, name, value, encrypted_value, path, expires_utc, is_secure, is_httponly,"
        " last_access_utc, creation_utc, samesite FROM cookies"
    )
    for host, name, value, enc, path, exp, sec, http, last, created, samesite in rows:
        try:
            v = value or decrypt(k, enc, host, ver)
        except Exception:
            bad += 1
            continue
        # Firefox units: expiry ms, lastAccessed/creationTime us
        dst.execute(
            "INSERT OR REPLACE INTO moz_cookies(originAttributes, name, value, host, path, expiry, lastAccessed,"
            " creationTime, isSecure, isHttpOnly, sameSite, rawSameSite, schemeMap)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (oa, name, v, host, path, to_unix_us(exp) // 1000, to_unix_us(last), to_unix_us(created),
             sec, http, max(samesite, 0), max(samesite, 0), 2 if sec else 1),
        )
        n += 1
    dst.commit()
    print(f"inserted {n} cookies, {bad} undecryptable")


if __name__ == "__main__":
    main()
