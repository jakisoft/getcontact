# getcontact

A pure-HTTP client for the GetContact mobile API, reverse engineered from the
Android app (`app.source.getcontact` 8.19.0). No app, no emulator, no Frida is
needed to run queries once a session is captured.

## Status

| Capability | State |
|---|---|
| Encrypted API calls (search, number-detail, subscription, ...) | working |
| Request signing (HMAC-SHA256) | working |
| Session capture from a running app (Frida) | working |
| Token refresh via `/register` with `oldToken` | server accepts, but rotates the session key |
| Fully device-less token refresh | in progress - needs the `sharedKey` derivation |

## How the protocol works

Every request to `https://pbssrv-centralevents.com/v2.8/<endpoint>` carries:

- `x-req-timestamp` - epoch milliseconds
- `x-req-signature` - `base64(HMAC-SHA256(HMAC_KEY, "{ts}-{raw_json}"))`
- `x-token` - the session token
- `x-path` - `[v2.8, <endpoint>]`
- plus device headers (`x-client-device-id`, `x-app-version`, `x-os`, ...)

The body is `{"data": base64(AES-ECB-PKCS7(raw_json, sharedKey))}`. Responses use
the same envelope and are decrypted with the same key.

`HMAC_KEY` is a constant shipped inside the app. `sharedKey` is negotiated per
session: the client exchanges a `peerKey` with the server during `/register`
and the server answers with `serverKey`; the 32-byte AES key is derived from
those two values inside an obfuscated native VM.

## Quick start

```bash
# 1. capture a live session (device with the app running, root + frida-server)
./tools/refresh.sh            # writes session.json

# 2. query over plain HTTP
python3 src/gtc_http.py --session session.json subscription
python3 src/gtc_http.py --session session.json search 628123456789 --cc 62
python3 src/gtc_http.py --session session.json detail 628123456789 --cc 62
```

You can also pass credentials explicitly:

```bash
python3 src/gtc_http.py --token <token> --final-key <64-hex> --device-id <16-hex> subscription
```

## Project layout

```
src/gtc_http.py           HTTP client (AES-ECB body, HMAC signing, CLI)
tools/session_capture.js  Frida script: captures token + sharedKey from the app
tools/refresh.sh          Runs the capture and writes session.json
tools/hook.js             Frida script: traces crypto primitives for research
docs/PROTOCOL.md          Reverse-engineering notes
```

## Requirements

- Python 3.9+ with `cryptography` (or `pycryptodome`)
- For session capture only: a rooted Android device with the app installed,
  `frida-server` matching your host `frida` version, and `adb`

## Roadmap

- [ ] Derive `sharedKey` offline from `serverKey` + local private key
- [ ] Device-less token refresh (`/register` with `oldToken` + re-init)
- [ ] Batch phone-number lookups with rate limiting
- [ ] Session file encryption at rest

## Legal

Use only with accounts and data you are authorized to access. This project is
not affiliated with GetContact.
