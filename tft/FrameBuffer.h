#ifndef _FRAMEBUFFER_H_
#define _FRAMEBUFFER_H_

#ifdef __cplusplus
extern "C" {
#endif

void FB_Run(void);  // never returns: draw host-streamed pixels, report touches

#ifdef __cplusplus
}
#endif

#endif
