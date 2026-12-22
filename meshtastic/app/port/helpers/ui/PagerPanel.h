// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <Adafruit_ST77xx.h>
#include <IoExpanderXL9555.hpp>

// The native variant owns the expander and initializes the shared SPI bus.
// Only reset the panel and keyboard, leaving radio, GPS and SD power alone.
extern IoExpanderXL9555 io;
class PagerPanel : public Adafruit_ST77xx
{
  public:
    PagerPanel() : Adafruit_ST77xx(480, 222, &SPI, 38, 37, -1) {}
    void init()
    {
        pinMode(39, OUTPUT); // NFC CS
        digitalWrite(39, HIGH);
        io.pinMode(2, OUTPUT);
        io.digitalWrite(2, HIGH);
        io.pinMode(6, OUTPUT);
        io.digitalWrite(6, LOW);
        delay(20);
        io.digitalWrite(6, HIGH);
        delay(120);
        begin(40000000);
        sendCommand(ST77XX_SLPOUT);
        delay(120);
        uint8_t format = 0x55; // RGB565
        sendCommand(ST77XX_COLMOD, &format, 1);
        // Fixed landscape, BGR. Centre the 222 visible rows in 320-row GRAM.
        uint8_t addressMode = ST77XX_MADCTL_MV | ST77XX_MADCTL_MX | ST77XX_MADCTL_MY | 0x08;
        sendCommand(ST77XX_MADCTL, &addressMode, 1);
        _ystart = 49;
        sendCommand(ST77XX_INVON);
        sendCommand(ST77XX_DISPON);
        delay(20);
    }
};
