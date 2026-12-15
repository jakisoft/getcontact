# getcontact

A pure-HTTP client for the GetContact mobile API, reverse engineered from the
Android app (`app.source.getcontact` 8.19.0). Every request - including the
first registration - runs from plain Python: no app, no emulator, no Frida.

## Status

| Capability | State |
|---|---|
| Encrypted API calls (search, number-detail, subscription, ...) | working |
| Request signing (HMAC-SHA256) | working |
| Session capture from a running app (Frida) | working |
| Token refresh via `/register` with `oldToken` | working |
| Fully device-less bootstrap (fresh session from nothing) | working - `src/gtcrefresh.py` |
| Fully device-less token refresh | working - `src/gtcrefresh.py` |

Tested against the live service: `register` -> key derivation -> `init-basic`
201 -> `init-intro` 201 -> `subscription` 200, repeated across multiple
refreshes with the same captured private exponent.

## Requirements

- Python 3.9+ with `cryptography` (or `pycryptodome`):

  ```bash
  pip install cryptography
  ```

- Only for the one-time session capture: a rooted Android device or emulator
  with the GetContact app installed, `frida-server` matching your host `frida`
  version, and `adb`.

## Optional: capture an existing app session

Bootstrap already works without any device. Capturing is only useful if you
want to adopt the session the app itself created. The app self-registers on
first launch - no account or login is involved. The capture grabs three
values from the running process: the session `token`, the derived `sharedKey`,
and the client's private exponent `private`.

```bash
# frida-server on the device (matching the frida version on your host)
adb push frida-server-<version>-android-<arch> /data/local/tmp/frida-server
adb shell "su -c 'chmod 755 /data/local/tmp/frida-server'"
adb shell "su -c '/data/local/tmp/frida-server &'"
adb forward tcp:27042 tcp:27042

# capture (set ADB_SERIAL if several devices are attached)
ADB_SERIAL=<serial> ./tools/refresh.sh      # writes session.json
```

`session.json` looks like:

```json
{
 "token": "dmggi...",
 "final_key": "<64 hex>",
 "device_id": "<16 hex>",
 "private": 12345678
}
```

If the app already holds a valid session and never re-registers, the capture
cannot see the handshake: clear the app data once
(`adb shell su -c "pm clear app.source.getcontact"`) so it registers again on
the next launch, or copy the `private` value from an earlier capture.

## Usage

Query endpoints over pure HTTP:

```bash
# bootstrap a brand-new session from an empty file - no device at all
echo '{}' > session.json
python3 src/gtcrefresh.py --session session.json --check subscription

# query
python3 src/gtchttp.py --session session.json subscription
python3 src/gtchttp.py --session session.json search 628123456789 --cc 62
python3 src/gtchttp.py --session session.json detail 628123456789 --cc 62
```

Renew the session at any time (rewrites `session.json`, keeps `private`):

```bash
python3 src/gtcrefresh.py --session session.json --check subscription
```

Credentials can also be passed explicitly:

```bash
python3 src/gtchttp.py --token <token> --final-key <64-hex> --device-id <16-hex> subscription
```

## How it works

Every request to `https://pbssrv-centralevents.com/v2.8/<endpoint>` carries:

- `x-req-timestamp` - epoch milliseconds
- `x-req-signature` - `base64(HMAC-SHA256(HMAC_KEY, "{ts}-{raw_json}"))`
- `x-token` - the session token
- `x-path` - `[v2.8, <endpoint>]`
- plus device headers (`x-client-device-id`, `x-app-version`, `x-os`, ...)

The body is `{"data": base64(AES-ECB-PKCS7(raw_json, sharedKey))}`; responses
use the same envelope and key. `HMAC_KEY` is a constant shipped inside the app.

`sharedKey` is negotiated with a small Diffie-Hellman (`BigInteger`):

```
M = 900719898347   G = 7
A = G^a mod M              # peerKey, sent in /register
B                          # serverKey, returned by /register
S = B^a mod M              # shared secret
sharedKey = hex(SHA-256(decimal_string(S)))
```

`A` is chosen entirely by the client, so any private exponent works - the
server accepts a fresh `A` on re-register, and `oldToken` is optional (an
empty one creates a new anonymous session). The client re-derives `sharedKey`
locally and finishes `init-basic` / `init-intro` without the device.

## Project layout

```
src/gtchttp.py           HTTP client (AES-ECB body, HMAC signing, CLI)
src/gtcrefresh.py        Device-less session refresh (register + re-init)
tools/sessioncapture.js  Frida script: captures token, sharedKey, private exponent
tools/refresh.sh         Runs the capture and writes session.json
tools/hook.js            Frida script: traces crypto primitives for research
docs/PROTOCOL.md         Reverse-engineering notes
```

## Roadmap

- [ ] Batch phone-number lookups with rate limiting
- [ ] Session file encryption at rest
- [ ] GitHub Actions lint / smoke tests

## Legal

Use only with accounts and data you are authorized to access. This project is
not affiliated with GetContact.

<details>
<summary><b>Bahasa Indonesia</b> - klik untuk buka</summary>

## Bahasa Indonesia

Klien HTTP murni untuk API GetContact, hasil reverse engineering dari app Android
(`app.source.getcontact` 8.19.0). Semua request - termasuk registrasi pertama -
jalan dari Python biasa: tanpa app, tanpa emulator, tanpa Frida.

### Status

| Kemampuan | Kondisi |
|---|---|
| Panggilan API terenkripsi (search, number-detail, subscription, ...) | jalan |
| Signing request (HMAC-SHA256) | jalan |
| Capture sesi dari app yang sedang berjalan (Frida) | jalan |
| Refresh token lewat `/register` dengan `oldToken` | jalan |
| Bootstrap penuh tanpa device (sesi baru dari nol) | jalan - `src/gtcrefresh.py` |
| Refresh token tanpa device | jalan - `src/gtcrefresh.py` |

Sudah dites ke layanan aslinya: `register` -> derivasi key -> `init-basic`
201 -> `init-intro` 201 -> `subscription` 200, berulang di beberapa refresh
dengan private exponent yang sama.

### Kebutuhan

- Python 3.9+ dengan `cryptography` (atau `pycryptodome`):

  ```bash
  pip install cryptography
  ```

- Hanya untuk capture sesi app (opsional): Android rooted atau emulator dengan
  app GetContact terpasang, `frida-server` yang versinya sama dengan `frida` di
  host, dan `adb`.

### Pakai

```bash
# bootstrap sesi baru dari file kosong - tanpa device sama sekali
echo '{}' > session.json
python3 src/gtcrefresh.py --session session.json --check subscription

# query
python3 src/gtchttp.py --session session.json subscription
python3 src/gtchttp.py --session session.json search 628123456789 --cc 62
python3 src/gtchttp.py --session session.json detail 628123456789 --cc 62
```

Perbarui sesi kapan saja (menulis ulang `session.json`, `private` tetap dipertahankan):

```bash
python3 src/gtcrefresh.py --session session.json --check subscription
```

Kredensial juga bisa dikasih eksplisit:

```bash
python3 src/gtchttp.py --token <token> --final-key <64-hex> --device-id <16-hex> subscription
```

### Opsional: capture sesi app yang sudah ada

Bootstrap sudah jalan tanpa device. Capture cuma berguna kalau mau "mengadopsi"
sesi yang dibuat app. App registrasi sendiri saat pertama dibuka - tanpa akun
atau login. Capture mengambil tiga nilai dari proses yang berjalan: `token`
sesi, `sharedKey` hasil derivasi, dan `private` (private exponent client).

```bash
# frida-server di device (versi harus sama dengan frida di host)
adb push frida-server-<version>-android-<arch> /data/local/tmp/frida-server
adb shell "su -c 'chmod 755 /data/local/tmp/frida-server'"
adb shell "su -c '/data/local/tmp/frida-server &'"
adb forward tcp:27042 tcp:27042

# capture (set ADB_SERIAL kalau device-nya lebih dari satu)
ADB_SERIAL=<serial> ./tools/refresh.sh      # menulis session.json
```

Kalau app sudah punya sesi valid dan tidak registrasi ulang, capture tidak akan
melihat handshake-nya: hapus data app sekali
(`adb shell su -c "pm clear app.source.getcontact"`) supaya registrasi lagi saat
dibuka berikutnya, atau salin nilai `private` dari capture sebelumnya.

### Cara kerjanya

Setiap request ke `https://pbssrv-centralevents.com/v2.8/<endpoint>` membawa:

- `x-req-timestamp` - epoch milidetik
- `x-req-signature` - `base64(HMAC-SHA256(HMAC_KEY, "{ts}-{raw_json}"))`
- `x-token` - token sesi
- `x-path` - `[v2.8, <endpoint>]`
- plus header device (`x-client-device-id`, `x-app-version`, `x-os`, ...)

Body-nya `{"data": base64(AES-ECB-PKCS7(raw_json, sharedKey))}`; response pakai
envelope dan key yang sama. `HMAC_KEY` adalah konstanta yang ada di dalam app.

`sharedKey` dinegosiasikan dengan Diffie-Hellman kecil (`BigInteger`):

```
M = 900719898347   G = 7
A = G^a mod M              # peerKey, dikirim di /register
B                          # serverKey, dibalikin /register
S = B^a mod M              # shared secret
sharedKey = hex(SHA-256(decimal_string(S)))
```

`A` sepenuhnya dipilih client, jadi private exponent apa pun bisa dipakai -
server menerima `A` baru saat register ulang, dan `oldToken` opsional (yang
kosong membuat sesi anonim baru). Client menurunkan ulang `sharedKey` secara
lokal dan menyelesaikan `init-basic` / `init-intro` tanpa device.

### Struktur project

```
src/gtchttp.py           HTTP client (body AES-ECB, signing HMAC, CLI)
src/gtcrefresh.py        Refresh sesi tanpa device (register + init ulang)
tools/sessioncapture.js  Script Frida: capture token, sharedKey, private exponent
tools/refresh.sh         Menjalankan capture dan menulis session.json
tools/hook.js            Script Frida: trace primitif crypto untuk riset
docs/PROTOCOL.md         Catatan reverse engineering
```

### Roadmap

- [ ] Batch lookup nomor dengan rate limiting
- [ ] Enkripsi file sesi saat disimpan
- [ ] Lint / smoke test di GitHub Actions

### Legal

Pakai hanya untuk akun dan data yang memang berhak kamu akses. Project ini
tidak berafiliasi dengan GetContact.

</details>
