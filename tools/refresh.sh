#!/bin/bash
set -e
cd /tmp/gcp
adb -s 127.0.0.1:5559 shell 'am force-stop app.source.getcontact'
env -u PYTHONPATH timeout 90 /tmp/venv17/bin/frida -H 127.0.0.1:27042 -f app.source.getcontact --runtime=qjs -l /tmp/gcp/session_capture.js -q -t 60 > /tmp/gcp/session_capture.out 2>&1 || true
python3 - <<'EOF'
import json, re
text = open('/tmp/gcp/session_capture.out', errors='replace').read()
tokens = re.findall(r'\[SESSION-TOKEN\] (\S+)', text)
keys = re.findall(r'\[SESSION-KEY\] ([0-9a-f]{64})', text)
if not tokens or not keys:
    print('capture gagal: token=%d key=%d' % (len(tokens), len(keys)))
    raise SystemExit(1)
sess = {'token': tokens[-1], 'final_key': keys[-1]}
json.dump(sess, open('/tmp/gcp/session.json', 'w'), indent=1)
print('saved', sess['token'][:16] + '...', sess['final_key'][:16] + '...')
EOF
