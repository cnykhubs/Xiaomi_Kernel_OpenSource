#!/bin/sh
# Confirm the public cert is present in the reference kernel and verifies a
# signed stock module. Does not assert ABI or runtime compatibility.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
kernel="$root/stock-surya-V14.0.1.0.SJGMIXM/boot/kernel"
module="$root/stock-surya-V14.0.1.0.SJGMIXM/vendor/lib/modules/audio_apr.ko"
cert="$root/certs/surya-miui14-module.x509.pem"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
openssl x509 -in "$cert" -outform DER -out "$tmp/cert.der"
gzip -dc "$kernel" > "$tmp/Image"
python3 - "$tmp/Image" "$tmp/cert.der" <<'PY'
from pathlib import Path
import sys
image = Path(sys.argv[1]).read_bytes()
cert = Path(sys.argv[2]).read_bytes()
count = image.count(cert)
if count != 1:
    raise SystemExit('expected exactly one copy of the certificate in the reference kernel; found %d' % count)
print('Reference kernel contains certificate at offset %#x' % image.find(cert))
PY
"$root/scripts/extract-module-sig.pl" -0 "$module" > "$tmp/unsigned.ko"
"$root/scripts/extract-module-sig.pl" -s "$module" > "$tmp/signature.der"
openssl cms -verify -binary -inform DER -in "$tmp/signature.der" \
  -content "$tmp/unsigned.ko" -certfile "$cert" -noverify -out /dev/null
openssl x509 -in "$cert" -noout -subject -serial -fingerprint -sha256
