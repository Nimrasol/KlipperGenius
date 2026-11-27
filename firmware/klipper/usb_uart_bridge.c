// Second USB CDC port bridged byte-for-byte to UART0 (P0.2 TX / P0.3 RX).
// Used to stream KlipperScreen to the printer TFT over the one USB cable,
// without touching the Klipper protocol on the first CDC port.
//
// This file may be distributed under the terms of the GNU GPLv3 license.

#include "board/armcm_boot.h" // armcm_enable_irq
#include "board/irq.h" // irq_save
#include "command.h" // DECL_CONSTANT_STR
#include "internal.h" // gpio_peripheral
#include "sched.h" // DECL_TASK
#include "usb_uart_bridge.h"

DECL_CONSTANT_STR("RESERVE_PINS_uart_bridge", "P0.3,P0.2");

#define BRIDGE_DEFAULT_BAUD 2250000  // TFT (STM32F107 USART2 @36MHz) exact divider

// power-of-two rings, indices free-running
static uint8_t tx_ring[2048], rx_ring[256];
static volatile uint32_t tx_head, tx_tail, rx_head, rx_tail;
static struct task_wake bridge_wake;

#define TX_USED() (tx_head - tx_tail)
#define RX_USED() (rx_head - rx_tail)

void
usb_bridge_notify(void)
{
    sched_wake_task(&bridge_wake);
}

// Fill the UART tx fifo from the ring (irq context or irqs disabled)
static void
kick_tx(void)
{
    while (LPC_UART0->LSR & (1<<5)) {  // THR empty: fifo has room for 16
        if (tx_tail == tx_head) {
            LPC_UART0->IER = 0x01;  // nothing left: rx irq only
            return;
        }
        uint32_t n = 16;
        while (n-- && tx_tail != tx_head)
            LPC_UART0->THR = tx_ring[tx_tail++ % sizeof(tx_ring)];
        usb_bridge_notify();  // ring space freed: the task may pull the next USB packet
    }
    LPC_UART0->IER = 0x03;
}

void
UART0_IRQHandler(void)
{
    for (;;) {
        uint32_t status = LPC_UART0->IIR & 0x0f;
        if (status == 0x04 || status == 0x0c) {  // rx data / rx timeout
            while (LPC_UART0->LSR & 0x01) {
                uint8_t c = LPC_UART0->RBR;
                if (RX_USED() < sizeof(rx_ring))
                    rx_ring[rx_head++ % sizeof(rx_ring)] = c;
            }
            usb_bridge_notify();
        } else if (status == 0x02) {
            kick_tx();
        } else if (status == 0x06) {
            (void)LPC_UART0->LSR;  // line status error: reading LSR clears it
        } else {
            return;
        }
    }
}

// Pick DL, DivAddVal, MulVal for pclk / (16 * DL * (1 + div/mul)) closest to baud.
// Pure arithmetic, tested on the host by firmware/klipper/test_divisor.sh.
static void
bridge_divisor(uint32_t pclk, uint32_t baud, uint32_t *best_dl, uint32_t *best_div,
               uint32_t *best_mul)
{
    uint32_t best_err = ~0, mul, div;
    *best_dl = 1;
    *best_div = 0;
    *best_mul = 1;
    for (mul = 1; mul <= 15; mul++) {
        for (div = 0; div < mul; div++) {
            uint64_t den = (uint64_t)16 * baud * (mul + div);
            uint32_t dl = ((uint64_t)pclk * mul + den / 2) / den;
            if (!dl || dl > 0xffff || (div && dl < 3))
                continue;  // UM10360: a fractional divider needs DLM:DLL >= 3
            uint32_t got = (uint64_t)pclk * mul / ((uint64_t)16 * dl * (mul + div));
            uint32_t err = got > baud ? got - baud : baud - got;
            if (err < best_err) {
                best_err = err;
                *best_dl = dl;
                *best_div = div;
                *best_mul = mul;
            }
        }
    }
}

void
usb_bridge_set_baud(uint32_t baud)
{
    if (!baud)
        return;
    uint32_t best_dl, best_div, best_mul;
    bridge_divisor(get_pclock_frequency(PCLK_UART0), baud, &best_dl, &best_div, &best_mul);
    irqstatus_t flag = irq_save();
    LPC_UART0->LCR = (1<<7);  // DLAB
    LPC_UART0->DLL = best_dl & 0xff;
    LPC_UART0->DLM = best_dl >> 8;
    LPC_UART0->FDR = (best_mul << 4) | best_div;
    LPC_UART0->LCR = 3;  // 8N1
    irq_restore(flag);
}

void
usb_bridge_task(void)
{
    if (!sched_check_wake(&bridge_wake))
        return;

    // USB -> UART: pull one 64-byte packet if it fits; the endpoint NAKs
    // the host while we leave it unread, which is the flow control
    if (sizeof(tx_ring) - TX_USED() >= USB_BRIDGE_EP_SIZE) {
        uint8_t buf[USB_BRIDGE_EP_SIZE];
        int_fast8_t ret = usb_read_bridge_out(buf, sizeof(buf));
        if (ret > 0) {
            uint32_t i;
            for (i = 0; i < (uint32_t)ret; i++)
                tx_ring[(tx_head + i) % sizeof(tx_ring)] = buf[i];
            irqstatus_t flag = irq_save();
            tx_head += ret;
            kick_tx();
            irq_restore(flag);
            usb_bridge_notify();
        }
    }

    // UART -> USB: up to 63 bytes so no zero-length packet is needed
    uint32_t n = RX_USED();
    if (n) {
        uint8_t buf[USB_BRIDGE_EP_SIZE - 1];
        if (n > sizeof(buf))
            n = sizeof(buf);
        uint32_t i;
        for (i = 0; i < n; i++)
            buf[i] = rx_ring[(rx_tail + i) % sizeof(rx_ring)];
        int_fast8_t ret = usb_send_bridge_in(buf, n);
        if (ret > 0) {
            rx_tail += ret;
            if (RX_USED())
                usb_bridge_notify();
        }
    }
}
DECL_TASK(usb_bridge_task);

void
usb_bridge_init(void)
{
    enable_pclock(PCLK_UART0);
    usb_bridge_set_baud(BRIDGE_DEFAULT_BAUD);
    LPC_UART0->FCR = 0x07 | (2<<6);  // enable + reset fifos, rx irq at 8 bytes
    gpio_peripheral(GPIO(0, 3), 1, 0);
    gpio_peripheral(GPIO(0, 2), 1, 0);
    armcm_enable_irq(UART0_IRQHandler, UART0_IRQn, 1);
    LPC_UART0->IER = 0x01;
}
DECL_INIT(usb_bridge_init);
