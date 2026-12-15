# GetContact API - reverse engineering notes

Target: `app.source.getcontact` 8.19.0 (arm64-v8a), Android 14 (API 34), x86_64 redroid device,
server `pbssrv-centralevents.com`, API prefix `/v2.8/`.

## 1. Transport

- HTTPS, POST only, JSON envelopes.
- Request body: `{"data": base64(AES-ECB-PKCS7(plaintext_json, sharedKey))}`
- Response body: same envelope, decrypted with the same `sharedKey`.
- Headers that matter:

```
x-req-timestamp : epoch ms
x-req-signature : base64(HMAC-SHA256(HMAC_KEY, "{ts}-{raw_json}"))
x-token         : session token
x-path          : [v2.8, <endpoint>]
x-encrypted     : 1 (0 for /register, which is plaintext)
x-client-device-id : 16 hex chars
x-app-version   : 8.19.0
x-os            : android 14
x-country-code  : US
```

`HMAC_KEY` (64 bytes) is a hardcoded constant in the app
(`3b3e6e34...432a34`); it is the same on every install.

## 2. Endpoints (observed)

| Endpoint | Body (plaintext) | Notes |
|---|---|---|
| `register` | `{carrierCountryCode, carrierName, carrierNetworkCode, countryCode, deepLink, deviceName, deviceType, email, notificationToken, oldToken, peerKey, timeZone, token}` | plaintext (`x-encrypted: 0`), returns `token`, `serverKey`, `uId` |
| `init-basic` | `{carrierCountryCode, carrierName, carrierNetworkCode, countryCode, deviceName, notificationToken, timeZone, token}` | returns token echo, chat endpoint, `uId`, `nativeblocks` |
| `init-intro` | `{source: "init", token}` | |
| `init-check-update` | `{token}` | |
| `init-detail` | `{cct, carrier..., dualSim, hasRouting, jws, notificationToken, timeZone, token}` | |
| `subscription`, `search`, `number-detail`, `profile`, `spam-list`, ... | `{token}` / `{countryCode, phoneNumber, source, token}` | |

## 3. Key exchange

- `/register` sends `peerKey` (client) and receives `serverKey` (server), both
  decimal strings.
- The app stores an `EncryptionKeys(publicKey, privateKey, sharedKey)` triple.
  `sharedKey` is the 32-byte AES key, hex encoded.
- The derivation lives in an obfuscated VM (`native` methods on a class loaded
  from an in-memory dex). It has not been reproduced offline yet.
- Observed triples (one install):

```
serverKey=102972522988 privateKey=18521506 sharedKey=ea5b890a...
serverKey=900719898347 (next register)    sharedKey=f2950838...
```

- Re-registering with `oldToken` returns a new token and a new `serverKey`;
  the previously captured `sharedKey` stops working (init returns 403).
- The `sharedKey` survives app restarts but rotates when the server key
  rotates, so a captured session is valid until the app registers again.

## 4. Session capture

`tools/session_capture.js` hooks the app's encryption component (found in the
`InMemoryDexClassLoader`) and prints:

```
[SESSION-TOKEN] <token>
[SESSION-KEY]   <64 hex>
```

`tools/refresh.sh` runs the capture and writes `session.json`:

```json
{"token": "...", "final_key": "..."}
```

## 5. Tooling notes

- Frida 17.31.1 (client and server). Older 16.x has a broken Java bridge on this
  build (`TypeError: not a function at find (/frida/bridges/java.js:1)`).
- The app's encryption classes are loaded from an in-memory dex via
  `InMemoryDexClassLoader`, so `Java.use()` only works through that loader
  (`Java.ClassFactory.get(loader).use(name)`).
- API body cipher is AES-ECB; other AES/CBC traffic in the process is
  datastore/Tink and ad SDKs and is not relevant.
