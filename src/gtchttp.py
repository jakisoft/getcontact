#!/usr/bin/env python3
"""GetContact v2.8 HTTP client - no app, no frida, pure HTTP.

Protocol (verified against a live capture of app 8.19.0):
  body_req  = {"data": base64(AES-ECB-PKCS7(raw_json, final_key))}
  x-req-signature = base64(HMAC-SHA256(HMAC_KEY, f"{ts}-{raw_json}"))
  body_resp = {"data": base64(...)}  -> same AES decrypt

final_key is per account (32 hex chars). HMAC_KEY ships inside the app and is
the same constant used by every public v2.8 client.
"""
import argparse
import base64
import hashlib
import hmac
import json
import secrets
import sys
import time
import urllib.error
import urllib.request

HMAC_KEY = "3b3e6e34684c583c65402a6256642a60386f2b4f26654e2e6b797c4e3b2a603d4467542d564232676640406858294b3c372b502b3e215d76692124545b432a34"
BASE = "https://pbssrv-centralevents.com"
API_VER = "v2.8"
APP_VERSION = "8.19.0"
UA = "Dalvik/2.1.0 (Linux; U; Android 14; redroid14_x86_64 Build/UD2A.240505.001.W1)"


def pad(b):
    n = 16 - len(b) % 16
    return b + bytes([n]) * n


def unpad(b):
    return b[: -b[-1]] if b else b


def aes_ecb(data: bytes, key_hex: str, encrypt: bool) -> bytes:
    key = bytes.fromhex(key_hex)
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        c = Cipher(algorithms.AES(key), modes.ECB())
        op = c.encryptor() if encrypt else c.decryptor()
        return op.update(data) + op.finalize()
    except ImportError:
        from Crypto.Cipher import AES
        c = AES.new(key, AES.MODE_ECB)
        return c.encrypt(data) if encrypt else c.decrypt(data)


def encrypt_body(raw: str, final_key: str) -> str:
    return base64.b64encode(aes_ecb(pad(raw.encode()), final_key, True)).decode()


def decrypt_body(b64: str, final_key: str) -> str:
    b64 += "=" * (-len(b64) % 4)
    return unpad(aes_ecb(base64.b64decode(b64), final_key, False)).decode()


def sign(ts: str, raw: str, hmac_key: str = HMAC_KEY) -> str:
    mac = hmac.new(bytes.fromhex(hmac_key), f"{ts}-{raw}".encode(), hashlib.sha256)
    return base64.b64encode(mac.digest()).decode()


def call(endpoint, payload, token, final_key=None, device_id=None,
         country="US", encrypted=True, hmac_key=HMAC_KEY, timeout=25):
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    ts = str(int(time.time() * 1000))
    headers = {
        "user-agent": UA,
        "content-type": "application/json; charset=utf-8",
        "x-os": "android 14",
        "x-mobile-service": "GMS",
        "x-store": "PLAYSTORE",
        "x-app-version": APP_VERSION,
        "x-client-device-id": device_id or secrets.token_hex(8),
        "x-lang": "en_US",
        "x-req-timestamp": ts,
        "x-req-signature": sign(ts, raw, hmac_key),
        "x-encrypted": "1" if encrypted else "0",
        "x-country-code": country,
        "x-path": f"[{API_VER}, {endpoint}]",
        "accept-encoding": "gzip",
    }
    if token:
        headers["x-token"] = token
    if encrypted:
        if not final_key:
            encrypted = False
        else:
            body = json.dumps({"data": encrypt_body(raw, final_key)}).encode()
    if not encrypted:
        body = raw.encode()
    req = urllib.request.Request(f"{BASE}/{API_VER}/{endpoint}", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, text = r.status, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read().decode(errors="replace")
    out = {"status": status, "raw": text}
    try:
        parsed = json.loads(text)
    except ValueError:
        return out
    if isinstance(parsed, dict) and "data" in parsed and final_key:
        try:
            out["json"] = json.loads(decrypt_body(parsed["data"], final_key))
        except Exception as e:
            out["decrypt_error"] = str(e)
    else:
        out["json"] = parsed
    return out


def cmd_search(a):
    payload = {"countryCode": a.cc, "phoneNumber": a.phone, "source": a.source, "token": a.token}
    print(json.dumps(call("search", payload, a.token, a.final_key, a.device_id, a.country), indent=2))


def cmd_detail(a):
    payload = {"countryCode": a.cc, "phoneNumber": a.phone, "source": a.source, "token": a.token}
    print(json.dumps(call("number-detail", payload, a.token, a.final_key, a.device_id, a.country), indent=2))


def cmd_subscription(a):
    print(json.dumps(call("subscription", {"token": a.token}, a.token, a.final_key, a.device_id, a.country), indent=2))


def cmd_sign(a):
    ts = a.ts or str(int(time.time() * 1000))
    print(json.dumps({"ts": ts, "signature": sign(ts, a.raw, a.hmac_key)}, indent=2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--session", default="")
    p.add_argument("--token", default="")
    p.add_argument("--final-key", default="")
    p.add_argument("--device-id", default="")
    p.add_argument("--country", default="US")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("phone")
    s.add_argument("--cc", default="1")
    s.add_argument("--source", default="search")
    s.set_defaults(fn=cmd_search)
    d = sub.add_parser("detail")
    d.add_argument("phone")
    d.add_argument("--cc", default="1")
    d.add_argument("--source", default="newsfeed")
    d.set_defaults(fn=cmd_detail)
    u = sub.add_parser("subscription")
    u.set_defaults(fn=cmd_subscription)
    g = sub.add_parser("sign")
    g.add_argument("raw")
    g.add_argument("--ts", default="")
    g.add_argument("--hmac-key", default=HMAC_KEY)
    g.set_defaults(fn=cmd_sign)
    a = p.parse_args()
    if a.session:
        sess = json.load(open(a.session))
        a.token = a.token or sess.get("token", "")
        a.final_key = a.final_key or sess.get("final_key", "")
        a.device_id = a.device_id or sess.get("device_id", "")
    a.fn(a)


if __name__ == "__main__":
    main()
