// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "WadaPlatform.h"
#include "WebBoard.h"
#include "WebDisplay.h"
#include "WebFiles.h"
#include "WebLocation.h"
#include "WebRadio.h"
#include "helpers/ClockFloorRTC.h"
#include <Mesh.h>
#include <helpers/SensorManager.h>
#ifdef WADA_SIM_PAGER
#include "SimPagerBoard.h"
extern TLoraPagerBoard board;
#else
extern WebBoard board;
#endif
extern WebRadio radio_driver;
extern ClockFloorRTC rtc_clock;
extern WebSensorManager sensors;
extern WebDisplay display;
class SPIClass;
SPIClass *tdeckSharedSPI();
