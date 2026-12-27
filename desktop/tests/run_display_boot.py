#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the native display driver against retained panel RAM and traced GPIO."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r"""
#include <cassert>
#include <cstdint>
constexpr int HIGH = 1, LOW = 0, OUTPUT = 1, PIN_TFT_LEDA_CTL = 12;
#ifdef WADA_M9
constexpr int light = 17, active = LOW;
#else
constexpr int light = PIN_TFT_LEDA_CTL, active = HIGH;
#endif
bool lit = true, stale = true, locked = false;
void pinMode(int pin, int mode) { assert(pin == light && mode == OUTPUT); }
void digitalWrite(int pin, int level) {
    assert(pin == light);
    lit = level == active;
    assert(!lit || !stale);
}
void wadaSpiLock() { assert(!locked); locked = true; }
void wadaSpiUnlock() { assert(locked); locked = false; }
struct SPIClass {} SPI, SPI_HSPI;
struct Adafruit_ST7789 {
    Adafruit_ST7789(SPIClass *, int, int, int) {}
    void init(int, int) { assert(!lit && locked); }
    void setRotation(int) { assert(!lit && locked); }
    void fillScreen(int color) {
        assert(!lit && locked && color == 0);
        stale = false;
    }
    int width() { return 240; }
    int height() { return 320; }
    void setTextSize(...) {} void setTextColor(...) {} void setCursor(...) {}
    void print(...) {} void fillRect(...) {} void drawRect(...) {} void drawBitmap(...) {}
    void getTextBounds(...) {} void startWrite() {} void setAddrWindow(...) {}
    void writePixels(...) {} void endWrite() {}
};
#include "ST7789LCDDisplay.h"
int main() {
    ST7789LCDDisplay display;
    display.prepareForBoot();
    assert(!lit && !display.isOn());
    assert(display.begin() && display.isOn() && lit && !stale && !locked);
    stale = true;
    assert(display.begin() && display.isOn() && lit && !stale && !locked);
}
"""

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for header in ['WadaPlatform.h', 'SPI.h', 'Adafruit_ST7789.h']:
        (folder / header).touch()
    (folder / 'boot.cpp').write_text(SOURCE)
    for flags in [[], ['-DWADA_M9']]:
        subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', *flags, '-I.',
                        '-I', ROOT / 'meshtastic/app/port/helpers/ui',
                        '-I', ROOT / 'meshtastic/firmware/lib/WadaApp/core',
                        'boot.cpp', '-o', 'boot'], cwd=folder, check=True)
        subprocess.run([folder / 'boot'], check=True)
print('PASS: native display blanks retained pixels before active-high and active-low backlight')
