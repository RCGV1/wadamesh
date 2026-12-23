// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <string>

// Local official-protobuf fixture; no hardware, network or native cryptography.
void desktopRadioInit(const std::string &dataDir = {});
void desktopRadioLoop();
std::string desktopSimulationState();
bool desktopSimulationScenario(const char *name);
