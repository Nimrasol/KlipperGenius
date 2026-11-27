#!/usr/bin/env python3
"""Apply the USB->UART0 bridge changes to a Klipper checkout (run from the klipper dir).
Idempotent: every edit checks for its marker first and fails loudly if an anchor is missing."""
import shutil, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))


def edit(path, anchor, new, marker, count=1):
    s = open(path).read()
    if marker in s:
        return
    if s.count(anchor) != count:
        sys.exit("anchor not found %dx in %s: %r" % (count, path, anchor[:60]))
    open(path, "w").write(s.replace(anchor, new))


for f in ("usb_uart_bridge.c", "usb_uart_bridge.h"):
    shutil.copy(os.path.join(HERE, f), "src/lpc176x/" + f)

# --- Kconfig / Makefile
edit("src/lpc176x/Kconfig", "\nendif\n",
     "\nconfig USB_UART_BRIDGE\n"
     "    bool \"Second USB serial port bridged to UART0 (P0.2/P0.3)\"\n"
     "    depends on LPC_USB\n    default n\n    help\n"
     "        Exposes a second CDC ACM port that passes bytes unchanged\n"
     "        to UART0, e.g. to drive a printer touch screen.\n\nendif\n",
     "USB_UART_BRIDGE")
edit("src/lpc176x/Makefile", "src-$(CONFIG_USBSERIAL) += generic/usb_cdc.c\n",
     "src-$(CONFIG_USBSERIAL) += generic/usb_cdc.c\n"
     "src-$(CONFIG_USB_UART_BRIDGE) += lpc176x/usb_uart_bridge.c\n",
     "usb_uart_bridge.c")

# --- lpc176x/usbserial.c: endpoints, configure, irq
p = "src/lpc176x/usbserial.c"
edit(p, '#include "usb_cdc_ep.h" // USB_CDC_EP_BULK_IN\n',
     '#include "usb_cdc_ep.h" // USB_CDC_EP_BULK_IN\n'
     '#include "autoconf.h" // CONFIG_USB_UART_BRIDGE\n'
     '#include "usb_uart_bridge.h" // usb_bridge_notify\n', "usb_uart_bridge.h")
edit(p, "#define EP5IN 0x0b\n",
     "#define EP5IN 0x0b\n#define EP4IN 0x09   // bridge ACM (logical 4, interrupt)\n"
     "#define EP8OUT 0x10  // bridge data (logical 8, bulk)\n#define EP8IN 0x11\n", "EP8OUT")
edit(p, "int_fast8_t\nusb_read_ep0(void *data",
     "#if CONFIG_USB_UART_BRIDGE\nint_fast8_t\nusb_read_bridge_out(void *data, uint_fast8_t max_len)\n{\n"
     "    return usb_read_packet(EP8OUT, data, max_len);\n}\n\nint_fast8_t\n"
     "usb_send_bridge_in(void *data, uint_fast8_t len)\n{\n"
     "    return usb_write_packet(EP8IN, data, len);\n}\n#endif\n\n"
     "int_fast8_t\nusb_read_ep0(void *data", "usb_read_bridge_out")
edit(p, "    realize_endpoint(EP5IN, USB_CDC_EP_BULK_IN_SIZE);\n",
     "    realize_endpoint(EP5IN, USB_CDC_EP_BULK_IN_SIZE);\n#if CONFIG_USB_UART_BRIDGE\n"
     "    realize_endpoint(EP4IN, USB_CDC_EP_ACM_SIZE);\n"
     "    realize_endpoint(EP8OUT, USB_BRIDGE_EP_SIZE);\n"
     "    realize_endpoint(EP8IN, USB_BRIDGE_EP_SIZE);\n#endif\n", "realize_endpoint(EP8OUT")
edit(p, "            usb_notify_bulk_in();\n        }\n",
     "            usb_notify_bulk_in();\n        }\n#if CONFIG_USB_UART_BRIDGE\n"
     "        if (ueis & (1<<EP8OUT)) {\n            sie_select_and_clear(EP8OUT);\n"
     "            usb_bridge_notify();\n        }\n"
     "        if (ueis & (1<<EP8IN)) {\n            sie_select_and_clear(EP8IN);\n"
     "            usb_bridge_notify();\n        }\n#endif\n", "(1<<EP8OUT)")

# --- generic/usb_cdc.c: composite descriptors + per-interface line coding
p = "src/generic/usb_cdc.c"
edit(p, '#include "usb_cdc.h" // usb_notify_ep0\n',
     '#include "usb_cdc.h" // usb_notify_ep0\n#if CONFIG_USB_UART_BRIDGE\n'
     '#include "board/usb_uart_bridge.h" // usb_bridge_set_baud\n\n'
     '// interface association descriptor: groups each CDC function (control+data)\n'
     'struct usb_iad_descriptor {\n    uint8_t bLength, bDescriptorType, bFirstInterface, bInterfaceCount;\n'
     '    uint8_t bFunctionClass, bFunctionSubClass, bFunctionProtocol, iFunction;\n} PACKED;\n'
     '#define USB_IAD(first) { .bLength = sizeof(struct usb_iad_descriptor), \\\n'
     '    .bDescriptorType = 0x0B, .bFirstInterface = (first), .bInterfaceCount = 2, \\\n'
     '    .bFunctionClass = USB_CLASS_COMM, .bFunctionSubClass = USB_CDC_SUBCLASS_ACM, \\\n'
     '    .bFunctionProtocol = USB_CDC_ACM_PROTO_AT_V25TER }\n#endif\n', "struct usb_iad_descriptor")
edit(p, "    .bDeviceClass = USB_CLASS_COMM,\n",
     "#if CONFIG_USB_UART_BRIDGE\n    .bDeviceClass = 0xEF, // misc: functions described by IADs\n"
     "    .bDeviceSubClass = 0x02,\n    .bDeviceProtocol = 0x01,\n#else\n"
     "    .bDeviceClass = USB_CLASS_COMM,\n#endif\n", "bDeviceClass = 0xEF")
edit(p, "    struct usb_config_descriptor config;\n    struct usb_interface_descriptor iface0;\n",
     "    struct usb_config_descriptor config;\n#if CONFIG_USB_UART_BRIDGE\n"
     "    struct usb_iad_descriptor iad0;\n#endif\n    struct usb_interface_descriptor iface0;\n", "iad0;")
edit(p, "    struct usb_endpoint_descriptor ep3;\n} PACKED cdc_config_descriptor PROGMEM = {\n",
     "    struct usb_endpoint_descriptor ep3;\n#if CONFIG_USB_UART_BRIDGE\n"
     "    struct usb_iad_descriptor iad1;\n    struct usb_interface_descriptor iface2;\n"
     "    struct usb_cdc_header_descriptor cdc_hdr2;\n    struct usb_cdc_acm_descriptor cdc_acm2;\n"
     "    struct usb_cdc_union_descriptor cdc_union2;\n    struct usb_endpoint_descriptor ep4;\n"
     "    struct usb_interface_descriptor iface3;\n    struct usb_endpoint_descriptor ep5;\n"
     "    struct usb_endpoint_descriptor ep6;\n#endif\n"
     "} PACKED cdc_config_descriptor PROGMEM = {\n", "iface3;")
edit(p, "        .bNumInterfaces = 2,\n",
     "#if CONFIG_USB_UART_BRIDGE\n        .bNumInterfaces = 4,\n#else\n"
     "        .bNumInterfaces = 2,\n#endif\n", "bNumInterfaces = 4")
edit(p, "    .iface0 = {\n",
     "#if CONFIG_USB_UART_BRIDGE\n    .iad0 = USB_IAD(0),\n#endif\n    .iface0 = {\n", ".iad0 =")
BRIDGE_DESC = """#if CONFIG_USB_UART_BRIDGE
    .iad1 = USB_IAD(2),
    .iface2 = {
        .bLength = sizeof(cdc_config_descriptor.iface2),
        .bDescriptorType = USB_DT_INTERFACE,
        .bInterfaceNumber = 2,
        .bNumEndpoints = 1,
        .bInterfaceClass = USB_CLASS_COMM,
        .bInterfaceSubClass = USB_CDC_SUBCLASS_ACM,
        .bInterfaceProtocol = USB_CDC_ACM_PROTO_AT_V25TER,
    },
    .cdc_hdr2 = {
        .bLength = sizeof(cdc_config_descriptor.cdc_hdr2),
        .bDescriptorType = USB_CDC_CS_INTERFACE,
        .bDescriptorSubType = USB_CDC_HEADER_TYPE,
        .bcdCDC = 0x0110,
    },
    .cdc_acm2 = {
        .bLength = sizeof(cdc_config_descriptor.cdc_acm2),
        .bDescriptorType = USB_CDC_CS_INTERFACE,
        .bDescriptorSubType = USB_CDC_ACM_TYPE,
        .bmCapabilities = 0x06,
    },
    .cdc_union2 = {
        .bLength = sizeof(cdc_config_descriptor.cdc_union2),
        .bDescriptorType = USB_CDC_CS_INTERFACE,
        .bDescriptorSubType = USB_CDC_UNION_TYPE,
        .bMasterInterface0 = 2,
        .bSlaveInterface0 = 3,
    },
    .ep4 = {
        .bLength = sizeof(cdc_config_descriptor.ep4),
        .bDescriptorType = USB_DT_ENDPOINT,
        .bEndpointAddress = USB_BRIDGE_EP_ACM | USB_DIR_IN,
        .bmAttributes = USB_ENDPOINT_XFER_INT,
        .wMaxPacketSize = cpu_to_le16(USB_CDC_EP_ACM_SIZE),
        .bInterval = 255,
    },
    .iface3 = {
        .bLength = sizeof(cdc_config_descriptor.iface3),
        .bDescriptorType = USB_DT_INTERFACE,
        .bInterfaceNumber = 3,
        .bNumEndpoints = 2,
        .bInterfaceClass = 0x0A,
    },
    .ep5 = {
        .bLength = sizeof(cdc_config_descriptor.ep5),
        .bDescriptorType = USB_DT_ENDPOINT,
        .bEndpointAddress = USB_BRIDGE_EP_BULK,
        .bmAttributes = USB_ENDPOINT_XFER_BULK,
        .wMaxPacketSize = cpu_to_le16(USB_BRIDGE_EP_SIZE),
    },
    .ep6 = {
        .bLength = sizeof(cdc_config_descriptor.ep6),
        .bDescriptorType = USB_DT_ENDPOINT,
        .bEndpointAddress = USB_BRIDGE_EP_BULK | USB_DIR_IN,
        .bmAttributes = USB_ENDPOINT_XFER_BULK,
        .wMaxPacketSize = cpu_to_le16(USB_BRIDGE_EP_SIZE),
    },
#endif
};

// List of available descriptors"""
edit(p, "};\n\n// List of available descriptors", BRIDGE_DESC, ".cdc_union2 = {")

# class requests: interface 0 = Klipper (as before), interface 2 = bridge
edit(p, "static struct usb_cdc_line_coding line_coding;\n",
     "static struct usb_cdc_line_coding line_coding;\n#if CONFIG_USB_UART_BRIDGE\n"
     "static struct usb_cdc_line_coding bridge_coding;\n"
     "#define IS_BRIDGE(req) ((req)->wIndex == 2)\n#else\n#define IS_BRIDGE(req) 0\n#endif\n",
     "bridge_coding;")
edit(p, """    if (req->bRequestType != 0x21 || req->wValue || req->wIndex
        || req->wLength != sizeof(line_coding)) {
        usb_do_stall();
        return;
    }
    usb_do_xfer(&line_coding, sizeof(line_coding), UX_READ);
    check_reboot();""",
     """    if (req->bRequestType != 0x21 || req->wValue
        || (req->wIndex && !IS_BRIDGE(req))
        || req->wLength != sizeof(line_coding)) {
        usb_do_stall();
        return;
    }
#if CONFIG_USB_UART_BRIDGE
    if (IS_BRIDGE(req)) {
        // the data stage usually arrives later; usb_ep0_task applies the baud once it has
        usb_do_xfer(&bridge_coding, sizeof(bridge_coding), UX_READ);
        return;
    }
#endif
    usb_do_xfer(&line_coding, sizeof(line_coding), UX_READ);
    check_reboot();""", "applies the baud once it has")
edit(p, """    if (req->bRequestType != 0xa1 || req->wValue || req->wIndex
        || req->wLength < sizeof(line_coding)) {
        usb_do_stall();
        return;
    }
    usb_do_xfer(&line_coding, sizeof(line_coding), UX_SEND);""",
     """    if (req->bRequestType != 0xa1 || req->wValue
        || (req->wIndex && !IS_BRIDGE(req))
        || req->wLength < sizeof(line_coding)) {
        usb_do_stall();
        return;
    }
#if CONFIG_USB_UART_BRIDGE
    if (IS_BRIDGE(req)) {
        usb_do_xfer(&bridge_coding, sizeof(bridge_coding), UX_SEND);
        return;
    }
#endif
    usb_do_xfer(&line_coding, sizeof(line_coding), UX_SEND);""", "usb_do_xfer(&bridge_coding, sizeof(bridge_coding), UX_SEND)")
edit(p, """    if (req->bRequestType != 0x21 || req->wIndex || req->wLength) {
        usb_do_stall();
        return;
    }
    line_control_state = req->wValue;""",
     """    if (req->bRequestType != 0x21 || (req->wIndex && !IS_BRIDGE(req))
        || req->wLength) {
        usb_do_stall();
        return;
    }
    if (IS_BRIDGE(req)) {
        usb_do_xfer(NULL, 0, UX_SEND);  // DTR/RTS of the bridge port: nothing to do
        return;
    }
    line_control_state = req->wValue;""", "DTR/RTS of the bridge port")
edit(p, """    if (usb_xfer_flags)
        usb_do_xfer(usb_xfer_data, usb_xfer_size, usb_xfer_flags);
    else
        usb_state_ready();
""", """    if (usb_xfer_flags)
        usb_do_xfer(usb_xfer_data, usb_xfer_size, usb_xfer_flags);
    else
        usb_state_ready();
#if CONFIG_USB_UART_BRIDGE
    // apply a new bridge baud only after SET_LINE_CODING's data stage really arrived
    static uint32_t bridge_baud;
    if (!usb_xfer_flags && bridge_coding.dwDTERate != bridge_baud) {
        bridge_baud = bridge_coding.dwDTERate;
        usb_bridge_set_baud(bridge_baud);
    }
#endif
""", "static uint32_t bridge_baud;")
print("patch applied")
