// KlipperGenius framebuffer mode: the TFT only draws what the host (Pi) streams and reports touches.
//
// Line protocol (ASCII, '\n' terminated, lines not starting with '#' are ignored, e.g. Marlin "ok"):
//   host -> TFT
//     #P                     ping, answered with "FB:PONG <ver>"
//     #W x y w h             set draw window (decimal), resets pixel stream
//     #D<b64>.HH             RLE pixels into window: 3-byte runs [count(0=256)][rgb565 hi][lo],
//                            HH = sum8 of decoded bytes (hex); mismatch -> "FB:ERR"
//     #UB size               begin firmware update (writes SD:MKSTFT28.tmp, EVO name on GD32)
//     #UD<b64>.HH            firmware data chunk, answered "FB:A" (host waits, SD writes are slow)
//     #UE crc32hex           finish: verify, rename to MKSTFT28.bin, reboot into MKS bootloader
//     #L 0|1                 backlight off / on (the stream switches it off for the screen saver)
//   TFT -> host (prefixed "M118 P1 " so Marlin forwards it to USB while testing; raw path just strips it)
//     FB:T x y p             touch (p: 1 down/move, 0 up), FB:PONG, FB:ERR, FB:A, FB:UOK, FB:UERR <why>
#include "includes.h"
#include "GPIO_Init.h"  // GPIO_InitSet, pin names (backlight)
#include "FrameBuffer.h"

#ifdef FB_MODE

#ifndef FB_BAUD
  #define FB_BAUD 250000  // Marlin BAUDRATE_2; raised later for the Klipper USB->UART0 passthrough
#endif

#define FB_VERSION  "3"
#define FB_PORT     SERIAL_PORT
#define FB_RX_SIZE  8192
#define FB_LINE_MAX 1100
#ifdef GD32F3XX
  #define FW_NAME   "SD:MKSTFT28EVO"  // MKS GD bootloader
#else
  #define FW_NAME   "SD:MKSTFT28"     // MKS STM32 bootloader (Artillery Genius TFT)
#endif

static char line[FB_LINE_MAX];
static uint16_t lineLen;
static uint32_t pxLeft;  // pixels still expected in current window
static FIL upd;
static bool updOpen;
static uint32_t updSize, updWritten, updCrc;

static void reply(const char * msg)
{
  char buf[64];
  snprintf(buf, sizeof(buf), "M118 P1 FB:%s\n", msg);
  Serial_Put(FB_PORT, buf);
}

static int8_t b64val(char c)
{
  if (c >= 'A' && c <= 'Z') return c - 'A';
  if (c >= 'a' && c <= 'z') return c - 'a' + 26;
  if (c >= '0' && c <= '9') return c - '0' + 52;
  if (c == '+') return 62;
  if (c == '/') return 63;
  return -1;
}

// decodes "<b64>.HH" in place into out, returns length or -1 on bad data/checksum
static int32_t decodeChecked(const char * s, uint8_t * out, uint32_t outMax)
{
  const char * dot = strrchr(s, '.');
  if (dot == NULL || (dot - s) % 4 != 0) return -1;

  uint32_t n = 0;
  uint8_t sum = 0;

  for (const char * p = s; p < dot; p += 4)
  {
    int8_t a = b64val(p[0]), b = b64val(p[1]), c = b64val(p[2]), d = b64val(p[3]);
    uint8_t bytes = 3;

    if (p[3] == '=') { d = 0; bytes = 2; }
    if (p[2] == '=') { c = 0; bytes = 1; }
    if (a < 0 || b < 0 || c < 0 || d < 0 || n + bytes > outMax) return -1;

    uint32_t v = (a << 18) | (b << 12) | (c << 6) | d;
    uint8_t tmp[3] = {v >> 16, v >> 8, v};

    for (uint8_t i = 0; i < bytes; i++) { out[n++] = tmp[i]; sum += tmp[i]; }
  }

  return (strtoul(dot + 1, NULL, 16) == sum) ? (int32_t)n : -1;
}

static uint32_t crc32Update(uint32_t crc, const uint8_t * p, uint32_t n)
{
  crc = ~crc;
  while (n--)
  {
    crc ^= *p++;
    for (uint8_t k = 0; k < 8; k++) crc = (crc >> 1) ^ (0xEDB88320 & -(crc & 1));
  }
  return ~crc;
}

static void handleDraw(const char * s)
{
  static uint8_t buf[FB_LINE_MAX * 3 / 4];
  int32_t n = decodeChecked(s, buf, sizeof(buf));

  if (n < 0 || n % 3) { reply("ERR"); pxLeft = 0; return; }

  for (int32_t i = 0; i < n && pxLeft; i += 3)
  {
    uint32_t cnt = buf[i] ? buf[i] : 256;
    uint16_t color = (buf[i + 1] << 8) | buf[i + 2];

    if (cnt > pxLeft) cnt = pxLeft;  // never write past the window, LCD would wrap
    pxLeft -= cnt;
    while (cnt--) LCD_WR_16BITS_DATA(color);
  }
}

static void handleUpdate(const char * s)
{
  if (s[0] == 'B')
  {
    if (updOpen) f_close(&upd);
    updOpen = (f_open(&upd, FW_NAME ".tmp", FA_CREATE_ALWAYS | FA_WRITE) == FR_OK);
    updSize = strtoul(s + 1, NULL, 10);
    updWritten = updCrc = 0;
    reply(updOpen ? "A" : "UERR open");
  }
  else if (s[0] == 'D')
  {
    static uint8_t buf[FB_LINE_MAX * 3 / 4];
    int32_t n = decodeChecked(s + 1, buf, sizeof(buf));
    UINT bw;

    if (!updOpen || n < 0) { reply("UERR data"); return; }
    if (f_write(&upd, buf, n, &bw) != FR_OK || bw != (UINT)n) { reply("UERR write"); return; }

    updWritten += n;
    updCrc = crc32Update(updCrc, buf, n);
    reply("A");
  }
  else if (s[0] == 'E')
  {
    if (!updOpen) { reply("UERR state"); return; }

    f_close(&upd);
    updOpen = false;

    if (updWritten != updSize || updCrc != strtoul(s + 1, NULL, 16))
    {
      f_unlink(FW_NAME ".tmp");
      reply("UERR crc");
      return;
    }

    // the MKS bootloader flashes FW_NAME.bin on the next boot and renames it to .CUR;
    // an old .CUR makes that rename fail and the bootloader hangs at "booting"
    f_unlink(FW_NAME ".CUR");
    f_unlink(FW_NAME ".bin");
    f_rename(FW_NAME ".tmp", FW_NAME ".bin");
    #ifdef GD32F3XX  // only the GD bootloader needs these markers; stock STM32 firmware wipes its icons on them
      f_mkdir("SD:mks_font");
      f_mkdir("SD:mks_pic");
      if (f_open(&upd, "SD:mks_config.txt", FA_OPEN_ALWAYS | FA_WRITE) == FR_OK) f_close(&upd);
    #endif

    reply("UOK");
    Delay_ms(200);  // let the reply leave the UART before resetting
    NVIC_SystemReset();
  }
}

#ifndef GD32F3XX
  // Backlight of the Genius TFT, found by driving the free pins one by one (high = on); the
  // bootloader switches it on, the BTT firmware never touches it
  #define FB_BACKLIGHT PD12
#endif

static void setBacklight(uint8_t on)
{
  #ifdef FB_BACKLIGHT
    GPIO_InitSet(FB_BACKLIGHT, MGPIO_MODE_OUT_PP, 0);
    GPIO_SetLevel(FB_BACKLIGHT, on);
  #endif
}

static void handleLine(void)
{
  line[lineLen] = 0;

  if (line[0] != '#') return;

  switch (line[1])
  {
    case 'P':
      reply("PONG " FB_VERSION);
      break;

    case 'L':
      setBacklight(line[2] == ' ' && line[3] == '1');
      break;

    case 'W':
    {
      unsigned x, y, w, h;
      if (sscanf(line + 2, "%u %u %u %u", &x, &y, &w, &h) == 4 && w && h && x + w <= LCD_WIDTH && y + h <= LCD_HEIGHT)
      {
        LCD_SetWindow(x, y, x + w - 1, y + h - 1);
        pxLeft = (uint32_t)w * h;
      }
      else
      {
        pxLeft = 0;
        reply("ERR");
      }
      break;
    }

    case 'D':
      handleDraw(line + 2);
      break;

    case 'U':
      handleUpdate(line + 2);
      break;
  }
}

static void pollSerial(void)
{
  DMA_CIRCULAR_BUFFER * rx = &dmaL1DataRX[FB_PORT];
  uint32_t w = Serial_GetWritingIndexRX(FB_PORT);

  while (rx->rIndex != w)
  {
    char c = rx->cache[rx->rIndex];
    rx->rIndex = (rx->rIndex + 1) % rx->cacheSize;

    if (c == '\n' || c == '\r')
    {
      if (lineLen) handleLine();
      lineLen = 0;
    }
    else if (lineLen < FB_LINE_MAX - 1)
    {
      line[lineLen++] = c;
    }
    else
    {
      lineLen = 0;  // overlong line: drop it, the checksum of the next one keeps us in sync
    }
  }
}

static void pollTouch(void)
{
  static uint32_t next;
  static bool down;
  static uint16_t lx, ly;
  char msg[32];

  if (OS_GetTimeMs() < next) return;
  next = OS_GetTimeMs() + 30;  // ~33 Hz is plenty for taps and drags

  bool pressed = !XPT2046_Read_Pen();

  if (pressed)
  {
    uint16_t x, y;
    TS_GetCoordinates(&x, &y);
    if (!down || abs(x - lx) > 2 || abs(y - ly) > 2)
    {
      snprintf(msg, sizeof(msg), "T %u %u 1", x, y);
      reply(msg);
      lx = x;
      ly = y;
    }
  }
  else if (down)
  {
    snprintf(msg, sizeof(msg), "T %u %u 0", lx, ly);
    reply(msg);
  }

  down = pressed;
}

void FB_Run(void)
{
  // a firmware file left on the card would be re-flashed by the bootloader on every boot
  if (f_file_exists(FW_NAME ".bin"))
  {
    f_unlink(FW_NAME ".CUR");
    f_rename(FW_NAME ".bin", FW_NAME ".CUR");
  }

  setBacklight(1);
  Serial_DeConfig(FB_PORT);
  Serial_Config(FB_PORT, FB_RX_SIZE, 512, FB_BAUD);

  GUI_Clear(BLACK);
  GUI_SetColor(WHITE);
  GUI_DispString(10, 10, (uint8_t *) "KlipperScreen: waiting for host...");
  reply("PONG " FB_VERSION);

  for (;;)
  {
    pollSerial();
    pollTouch();
  }
}

#endif  // FB_MODE
