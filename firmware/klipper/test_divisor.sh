#!/bin/sh
# Host test of the UART0 baud divisor search of the bridge (bridge_divisor in usb_uart_bridge.c):
# the rates used must come out (nearly) exact, and a fractional divider never with DL < 3, which
# the LPC176x does not support (the TFT then got no data at 2.25 Mbaud).
set -e
cd "$(dirname "$0")"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
{
  echo '#include <stdint.h>'; echo '#include <stdio.h>'
  sed -n '/^\/\/ Pick DL, DivAddVal, MulVal/,/^}$/p' usb_uart_bridge.c
  cat <<'EOF'
int main(void)
{
    const uint32_t pclk = 120000000, bauds[] = {2250000, 250000, 115200, 1000000};
    int fail = 0;
    for (unsigned i = 0; i < sizeof(bauds) / sizeof(bauds[0]); i++) {
        uint32_t dl, div, mul;
        bridge_divisor(pclk, bauds[i], &dl, &div, &mul);
        double got = pclk / (16.0 * dl * (1.0 + (double)div / mul));
        double err = (got - bauds[i]) / bauds[i];
        printf("%7u baud: DL %u DivAdd %u Mul %u -> %.0f (%+.3f%%)\n", bauds[i], dl, div, mul, got, err * 100);
        if ((div && dl < 3) || div >= mul || err > .01 || err < -.01)
            fail = 1;
    }
    return fail;
}
EOF
} > "$T/t.c"
gcc -o "$T/t" "$T/t.c"
"$T/t"
echo "divisor test ok"
