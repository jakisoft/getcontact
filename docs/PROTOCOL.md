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

## 3. Key exchange (fully reversed)

The handshake is a small Diffie-Hellman in `java.math.BigInteger`:

```
M  = 900719898347        (modulus, constant)
G  = 7                   (generator, constant)
a                        (client private exponent, generated once per install,
                          persisted in the app datastore, ~8 digits)
A  = G^a mod M           (peerKey, sent in /register)
B                        (serverKey, returned by /register)
S  = B^a mod M           (shared secret, same value as A^b on the server)
sharedKey = hex(SHA-256(decimal_string(S)))
```

Verified end to end over pure HTTP: `register(oldToken, peerKey)` ->
derive `sharedKey` -> `init-basic` 201 -> `init-intro` 201 ->
`subscription` 200. The same `a` keeps working for every future refresh, so
a device is needed only once, to capture `a`.

- Re-registering with `oldToken` returns a new token and a new `serverKey`;
  the old token dies immediately (single session). `oldToken` may be empty -
  the server then creates a fresh anonymous session.
- `peerKey` is not bound to anything: the server accepts a newly generated
  `A` on every register, so the private exponent never has to come from the
  app. `{}` bootstraps a complete working session (verified: subscription 200).
- `peerKey` must be `G^a mod M` for the client's real `a`, otherwise the
  client and server derive different shared secrets and init returns 403.

## 4. Session capture

`tools/sessioncapture.js` hooks the app's encryption component (found in the
`InMemoryDexClassLoader`) and prints:

```
[SESSION-TOKEN]   <token>
[SESSION-KEY]     <64 hex>
[SESSION-PRIVATE] <a>
```

`tools/refresh.sh` runs the capture and writes `session.json`:

```json
{"token": "...", "final_key": "...", "device_id": "...", "private": 12345678}
```

`src/gtcrefresh.py --session session.json` then renews the session forever
without the device.

## 5. Tooling notes

- Frida 17.31.1 (client and server). Older 16.x has a broken Java bridge on this
  build (`TypeError: not a function at find (/frida/bridges/java.js:1)`).
- The app's encryption classes are loaded from an in-memory dex via
  `InMemoryDexClassLoader`, so `Java.use()` only works through that loader
  (`Java.ClassFactory.get(loader).use(name)`).
- API body cipher is AES-ECB; other AES/CBC traffic in the process is
  datastore/Tink and ad SDKs and is not relevant.

<details>
<summary><b>Bahasa Indonesia</b> - klik untuk buka</summary>

## Bahasa Indonesia

Target: `app.source.getcontact` 8.19.0 (arm64-v8a), Android 14 (API 34), device redroid x86_64,
server `pbssrv-centralevents.com`, prefix API `/v2.8/`.

### 1. Transport

- HTTPS, hanya POST, envelope JSON.
- Body request: `{"data": base64(AES-ECB-PKCS7(plaintext_json, sharedKey))}`
- Body response: envelope sama, didekripsi dengan `sharedKey` yang sama.
- Header yang penting:

```
x-req-timestamp : epoch ms
x-req-signature : base64(HMAC-SHA256(HMAC_KEY, "{ts}-{raw_json}"))
x-token         : token sesi
x-path          : [v2.8, <endpoint>]
x-encrypted     : 1 (0 untuk /register, yang plaintext)
x-client-device-id : 16 karakter hex
x-app-version   : 8.19.0
x-os            : android 14
x-country-code  : US
```

`HMAC_KEY` (64 byte) adalah konstanta hardcoded di app
(`3b3e6e34...432a34`); sama di setiap install.

### 2. Endpoint (yang teramati)

| Endpoint | Body (plaintext) | Catatan |
|---|---|---|
| `register` | `{carrierCountryCode, carrierName, carrierNetworkCode, countryCode, deepLink, deviceName, deviceType, email, notificationToken, oldToken, peerKey, timeZone, token}` | plaintext (`x-encrypted: 0`), membalikin `token`, `serverKey`, `uId` |
| `init-basic` | `{carrierCountryCode, carrierName, carrierNetworkCode, countryCode, deviceName, notificationToken, timeZone, token}` | membalikin echo token, endpoint chat, `uId`, `nativeblocks` |
| `init-intro` | `{source: "init", token}` | |
| `init-check-update` | `{token}` | |
| `init-detail` | `{cct, carrier..., dualSim, hasRouting, jws, notificationToken, timeZone, token}` | |
| `subscription`, `search`, `number-detail`, `profile`, `spam-list`, ... | `{token}` / `{countryCode, phoneNumber, source, token}` | |

### 3. Key exchange (sudah kebongkar semua)

Handshake-nya Diffie-Hellman kecil di `java.math.BigInteger`:

```
M  = 900719898347        (modulus, konstanta)
G  = 7                   (generator, konstanta)
a                        (private exponent client, digenerate per install,
                          disimpan di datastore app, ~8 digit)
A  = G^a mod M           (peerKey, dikirim di /register)
B                        (serverKey, dibalikin /register)
S  = B^a mod M           (shared secret, sama dengan A^b di server)
sharedKey = hex(SHA-256(decimal_string(S)))
```

Terverifikasi end to end lewat HTTP murni: `register(oldToken, peerKey)` ->
turunkan `sharedKey` -> `init-basic` 201 -> `init-intro` 201 ->
`subscription` 200. `a` yang sama terus bekerja untuk setiap refresh
berikutnya.

- Register ulang dengan `oldToken` membalikin token baru dan `serverKey` baru;
  token lama langsung mati (satu sesi). `oldToken` boleh kosong - server lalu
  membuat sesi anonim baru.
- `peerKey` tidak terikat apa pun: server menerima `A` yang baru digenerate
  di setiap register, jadi private exponent tidak pernah harus berasal dari
  app. `{}` bisa bootstrap sesi lengkap yang jalan (terverifikasi: subscription 200).
- `peerKey` harus `G^a mod M` untuk `a` asli milik client, kalau tidak client
  dan server menurunkan shared secret berbeda dan init membalikin 403.

### 4. Capture sesi

`tools/sessioncapture.js` menghook komponen enkripsi app (yang ada di
`InMemoryDexClassLoader`) dan mencetak:

```
[SESSION-TOKEN]   <token>
[SESSION-KEY]     <64 hex>
[SESSION-PRIVATE] <a>
```

`tools/refresh.sh` menjalankan capture dan menulis `session.json`:

```json
{"token": "...", "final_key": "...", "device_id": "...", "private": 12345678}
```

`src/gtcrefresh.py --session session.json` lalu memperbarui sesi selamanya
tanpa device.

### 5. Catatan tooling

- Frida 17.31.1 (client dan server). 16.x yang lebih lama punya Java bridge rusak
  di build ini (`TypeError: not a function at find (/frida/bridges/java.js:1)`).
- Class enkripsi app dimuat dari dex in-memory lewat `InMemoryDexClassLoader`,
  jadi `Java.use()` hanya jalan lewat loader itu
  (`Java.ClassFactory.get(loader).use(name)`).
- Cipher body API adalah AES-ECB; trafik AES/CBC lain di proses itu adalah
  datastore/Tink dan SDK iklan, tidak relevan.

</details>
