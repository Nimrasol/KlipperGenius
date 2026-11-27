#!/bin/sh
# Cross-check: Python encoder (fbhost.py) against the C decoder/CRC compiled out of FrameBuffer.c.
set -e
cd "$(dirname "$0")"
T=$(mktemp -d)
{
  echo '#include <stdint.h>'; echo '#include <string.h>'; echo '#include <stdlib.h>'; echo '#include <stdio.h>'
  sed -n '/^static int8_t b64val/,/^static void handleDraw/p' FrameBuffer.c | sed '$d'
  cat <<'EOF'
int main(int argc, char ** argv)
{
  uint8_t out[2048];
  int32_t n = decodeChecked(argv[1], out, sizeof(out));
  if (n < 0) { puts("BAD"); return 1; }
  for (int32_t i = 0; i < n; i++) printf("%02x", out[i]);
  printf(" %08lx\n", (unsigned long) crc32Update(0, out, n));
  return 0;
}
EOF
} > "$T/t.c"
gcc -o "$T/t" "$T/t.c"
python3 - "$T/t" <<'EOF'
import sys, subprocess, binascii, os
sys.argv = [sys.argv[0], sys.argv[1]]
import importlib.util
spec = importlib.util.spec_from_file_location("fbhost", "fbhost.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for data in (b"\x01\x02\x03", os.urandom(600), os.urandom(59), b"\xff" * 4):
    hexs, crc = subprocess.check_output([sys.argv[1], m.checked_b64(data)]).decode().split()
    assert bytes.fromhex(hexs) == data and int(crc, 16) == binascii.crc32(data), data
bad = m.checked_b64(b"\x01\x02\x03")[:-1] + "0"
assert subprocess.run([sys.argv[1], bad], capture_output=True).returncode == 1
print("C decoder matches Python encoder")
EOF
python3 fbhost.py --selftest
rm -rf "$T"
