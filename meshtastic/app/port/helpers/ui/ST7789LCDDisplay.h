// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "WadaPlatform.h"
#include "helpers/ui/DisplayDriver.h"
#ifdef WADA_PAGER
#include "PagerPanel.h"
#else
#include <Adafruit_ST7789.h>
#endif
#include <SPI.h>
#if defined(WADA_M9) || defined(WADA_RAK)
extern SPIClass SPI_HSPI; // owned by the native SD driver
#endif
class ST7789LCDDisplay : public DisplayDriver
{
#ifdef WADA_PAGER
    PagerPanel panel;
#elif defined(WADA_M9)
    Adafruit_ST7789 panel{&SPI_HSPI, 16, 15, 14};
#elif defined(WADA_RAK)
    Adafruit_ST7789 panel{&SPI_HSPI, PIN_TFT_CS, PIN_TFT_DC, -1};
#elif defined(WADA_HELTEC)
    SPIClass displayBus{HSPI};
    Adafruit_ST7789 panel{&displayBus, PIN_TFT_CS, PIN_TFT_DC, PIN_TFT_RST};
#else
    Adafruit_ST7789 panel{&SPI, 12, 11, -1};
#endif
#ifdef WADA_M9
    static constexpr int backlight = 17, lit = LOW;
#else
    static constexpr int backlight = PIN_TFT_LEDA_CTL, lit = HIGH;
#endif
    bool on = false;
    uint16_t color = 0xffff;
    struct Guard {
        Guard() { wadaSpiLock(); }
        ~Guard() { wadaSpiUnlock(); }
    };

  public:
#ifdef WADA_PAGER
    ST7789LCDDisplay() : DisplayDriver(480, 222) {}
#else
    ST7789LCDDisplay() : DisplayDriver(240, 320) {}
#endif
    void prepareForBoot()
    {
        pinMode(backlight, OUTPUT);
        turnOff();
    }
    bool begin()
    {
        prepareForBoot();
        Guard g;
#ifdef WADA_PAGER
        panel.init();
#else
#ifdef WADA_HELTEC
        displayBus.begin(PIN_TFT_SCL, -1, PIN_TFT_SDA, PIN_TFT_CS);
#endif
        panel.init(240, 320);
#ifdef HELTEC_V4_TFT
        // The CHSC6x reports points in the panel's rotation-2 coordinates.
        panel.setRotation(DISPLAY_ROTATION);
#else
        panel.setRotation(0);
#endif
#endif
        // The controller can retain pixels across a CPU reset. Clear the
        // visible area under the existing SPI guard before exposing it.
        panel.fillScreen(0);
        turnOn();
        return true;
    }
    bool isOn() override { return on; }
    void turnOn() override
    {
        on = true;
        digitalWrite(backlight, lit);
    }
    void turnOff() override
    {
        on = false;
        digitalWrite(backlight, !lit);
    }
    void clear() override
    {
        Guard g;
        panel.fillScreen(0);
    }
    void startFrame(ColorVal c = 0) override
    {
        Guard g;
        panel.fillScreen(c);
    }
    void setTextSize(int n) override { panel.setTextSize(n); }
    void setColor(ColorVal c) override
    {
        color = c;
        panel.setTextColor(c);
    }
    void setCursor(int x, int y) override { panel.setCursor(x, y); }
    void print(const char *t) override
    {
        Guard g;
        panel.print(t);
    }
    void fillRect(int x, int y, int w, int h) override
    {
        Guard g;
        panel.fillRect(x, y, w, h, color);
    }
    void drawRect(int x, int y, int w, int h) override
    {
        Guard g;
        panel.drawRect(x, y, w, h, color);
    }
    void drawXbm(int x, int y, const uint8_t *data, int w, int h) override
    {
        Guard g;
        panel.drawBitmap(x, y, data, w, h, color);
    }
    uint16_t getTextWidth(const char *t) override
    {
        int16_t x, y;
        uint16_t w, h;
        panel.getTextBounds(t, 0, 0, &x, &y, &w, &h);
        return w;
    }
    void endFrame() override {}
    void setDisplayRotation(uint8_t r)
    {
        Guard g;
#ifndef WADA_PAGER
        panel.setRotation(r);
#endif
        setLogicalSize(panel.width(), panel.height());
    }
    void writePixelsRGB565(int x, int y, int w, int h, const uint16_t *pixels)
    {
        Guard g;
        panel.startWrite();
        panel.setAddrWindow(x, y, w, h);
        panel.writePixels(const_cast<uint16_t *>(pixels), w * h);
        panel.endWrite();
    }
};
