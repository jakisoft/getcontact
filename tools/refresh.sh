#!/bin/bash
set -e

APP="${APP:-app.source.getcontact}"
ADB_SERIAL="${ADB_SERIAL:-}"
FRIDA="${FRIDA:-frida}"
FRIDA_HOST="${FRIDA_HOST:-127.0.0.1:27042}"
SESSION_OUT="${SESSION_OUT:-session.json}"
DEVICE_ID="${DEVICE_ID:-}"
CAPTURE_OUT="${CAPTURE_OUT:-capture.out}"
DIR="$(cd "$(dirname "$0")" && pwd)"

ADB="adb"
[ -n "$ADB_SERIAL" ] && ADB="adb -s $ADB_SERIAL"

$ADB shell "am force-stop $APP"

unset PYTHONPATH
timeout 120 "$FRIDA" -H "$FRIDA_HOST" -f "$APP" --runtime=qjs \
  -l "$DIR/sessioncapture.js" -q -t 90 > "$CAPTURE_OUT" 2>&1 || true

python3 - "$CAPTURE_OUT" "$SESSION_OUT" "$DEVICE_ID" <<'EOF'
import json, os, re, secrets, sys

text = open(sys.argv[1], errors="replace").read()
out, device_id = sys.argv[2], sys.argv[3]
tokens = re.findall(r"\[SESSION-TOKEN\] (\S+)", text)
keys = re.findall(r"\[SESSION-KEY\] ([0-9a-f]{64})", text)
privs = re.findall(r"\[SESSION-PRIVATE\] (\d+)", text)

sess = {}
if os.path.exists(out):
    sess = json.load(open(out))
if tokens:
    sess["token"] = tokens[-1]
if keys:
    sess["final_key"] = keys[-1]
if privs:
    sess["private"] = int(privs[-1])
if device_id:
    sess["device_id"] = device_id
sess.setdefault("device_id", secrets.token_hex(8))

missing = [k for k in ("token", "final_key", "private") if k not in sess]
if missing:
    print("capture incomplete, missing: %s (see %s)" % (", ".join(missing), sys.argv[1]))
    raise SystemExit(1)

json.dump(sess, open(out, "w"), indent=1)
print("saved %s: token=%s... key=%s... private=%s" %
      (out, sess["token"][:12], sess["final_key"][:12], sess["private"]))
EOF
