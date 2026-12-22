// SPDX-License-Identifier: GPL-3.0-or-later
#if (defined(WADA_PAGER) || defined(WADA_M9)) && !defined(WADA_WEB)
#include "helpers/input/HeltecV4CapTouch.h"

// The common UI queries pointer state even with keyboard-only navigation.
// Do not probe or reset an unrelated controller on the native I2C bus.
bool heltecV4CapTouchBegin() { return false; }
int heltecV4CapTouchCheck() { return 0; }
bool heltecV4CapTouchPopTap(uint16_t *, uint16_t *) { return false; }
bool heltecV4CapTouchGetLive(uint16_t *, uint16_t *) { return false; }
bool heltecV4CapTouchPopSwipe(int8_t *, int8_t *) { return false; }
bool heltecV4CapTouchStartBackgroundPoll(uint32_t) { return false; }
bool heltecV4CapTouchIsAsyncPolling() { return false; }
bool heltecV4CapTouchIsSwiping() { return false; }
void heltecV4CapTouchSetRotation(uint8_t) {}
void heltecV4CapTouchSetSlowPoll(bool) {}
void heltecV4CapTouchSetPointRotation(uint8_t) {}
const char *heltecV4CapTouchDebug() { return "Keyboard and wheel"; }
void heltecV4CapTouchGetRaw(uint16_t *x, uint16_t *y)
{
    if (x) *x = 0;
    if (y) *y = 0;
}
#endif
