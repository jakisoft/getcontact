#!/usr/bin/env python3
"""Full device-less GetContact session refresh.

Flow (all pure HTTP once `private` is known):
  register(oldToken, peerKey = G^a mod M) -> { token, serverKey }
  shared    = serverKey^a mod M
  sharedKey = sha256(str(shared)).hexdigest()
  init-basic / init-intro with the new token + sharedKey

Nothing has to be captured from the device: the client picks its own private
exponent `a`, so an empty session file bootstraps a fresh one from scratch.
A captured app session can be adopted instead by filling in its token/key.

Usage:
  python3 gtcrefresh.py --session session.json
  python3 gtcrefresh.py --session session.json --check subscription
"""
import argparse
import hashlib
import json
import secrets
import sys

from gtchttp import call

MODULUS = 900719898347
GENERATOR = 7


def derive_key(server_key, private):
    shared = pow(int(server_key), private, MODULUS)
    return hashlib.sha256(str(shared).encode()).hexdigest()


def refresh(session, check=None):
    private = session.get("private")
    if not private:
        private = secrets.randbelow(10**8) + 10**7
    device_id = session.get("device_id") or secrets.token_hex(8)
    peer_key = pow(GENERATOR, private, MODULUS)

    payload = {
        "carrierCountryCode": "", "carrierName": "unknown", "carrierNetworkCode": "",
        "countryCode": "US", "deepLink": None, "deviceName": "redroid14_x86_64",
        "deviceType": "Android", "email": None, "notificationToken": "",
        "oldToken": session.get("token", ""), "peerKey": str(peer_key),
        "timeZone": "GMT", "token": "",
    }
    out = call("register", payload, "", final_key=None, device_id=device_id,
               country="US", encrypted=False)
    result = (out.get("json") or {}).get("result") or {}
    token, server_key = result.get("token"), result.get("serverKey")
    if out["status"] not in (200, 201) or not token or not server_key:
        raise SystemExit(f"register failed: http {out['status']} {result}")

    key = derive_key(server_key, private)
    init_basic = call("init-basic", {
        "carrierCountryCode": "", "carrierName": "unknown", "carrierNetworkCode": "",
        "countryCode": "US", "deviceName": "redroid14_x86_64", "notificationToken": "",
        "timeZone": "GMT", "token": token,
    }, token, key, device_id)
    if init_basic["status"] not in (200, 201):
        raise SystemExit(f"init-basic failed: http {init_basic['status']}")
    call("init-intro", {"source": "init", "token": token}, token, key, device_id)

    session.update({"token": token, "final_key": key, "private": private,
                    "device_id": device_id, "public": str(peer_key),
                    "server_key": str(server_key)})
    if check:
        res = call(check, {"token": token}, token, key, device_id)
        code = ((res.get("json") or {}).get("meta") or {}).get("httpStatusCode")
        print(f"{check}: http {res['status']} code {code}", file=sys.stderr)
    return session


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--check", default=None, help="endpoint to verify after refresh, e.g. subscription")
    args = ap.parse_args()
    with open(args.session) as f:
        session = json.load(f)
    session = refresh(session, args.check)
    with open(args.session, "w") as f:
        json.dump(session, f, indent=2)
    print(json.dumps({k: session[k] for k in ("token", "final_key", "device_id")}, indent=2))


if __name__ == "__main__":
    main()
