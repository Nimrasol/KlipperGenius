#ifndef __LPC176X_USB_UART_BRIDGE_H
#define __LPC176X_USB_UART_BRIDGE_H

#include <stdint.h>

// logical endpoints of the second CDC function (LPC176x: 4 = interrupt, 8 = bulk)
#define USB_BRIDGE_EP_ACM 4
#define USB_BRIDGE_EP_BULK 8
#define USB_BRIDGE_EP_SIZE 64

// usbserial.c
int_fast8_t usb_read_bridge_out(void *data, uint_fast8_t max_len);
int_fast8_t usb_send_bridge_in(void *data, uint_fast8_t len);

// usb_uart_bridge.c
void usb_bridge_notify(void);
void usb_bridge_set_baud(uint32_t baud);

#endif // usb_uart_bridge.h
