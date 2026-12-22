# SPDX-License-Identifier: GPL-3.0-or-later
Import("env")
from pathlib import Path

root = Path(env.subst("$PROJECT_DIR")) / "lib" / "WadaApp"
# The SDK also has a Mesh.h; these private UI headers must win within this library.
env.Prepend(
    CPPPATH=[
        str(root / part)
        for part in (
            "port",
            "m9",
            "backend",
            "vendor",
            "vendor/ui-touch",
            "core",
            "ed25519",
            "lib/lua/src",
            "include",
        )
    ]
)

# Only compile input drivers for the selected native board.
board = env.subst("$PIOENV")
rotation = {"wada-heltec-v4": 2, "wada-heltec-r8": 2, "wada-m9": 1, "wada-rak-tap-v2": 3}.get(board, 0)
env.Append(CPPDEFINES=[("DISPLAY_ROTATION", rotation)])
if board in ("wada-heltec-v4", "wada-heltec-r8"):
    r8 = board == "wada-heltec-r8"
    env.Append(CPPDEFINES=[
        "HAS_HELTEC_V4_CAP_TOUCH",
        ("PIN_TOUCH_SDA", 17 if r8 else 47), ("PIN_TOUCH_SCL", 18 if r8 else 48),
        ("PIN_TOUCH_RST", -1 if r8 else 44), ("PIN_TFT_LEDA_CTL", 44 if r8 else 21),
        ("PIN_TFT_CS", 47 if r8 else 15), ("PIN_TFT_DC", 48 if r8 else 16),
        ("PIN_TFT_RST", 21 if r8 else 18), ("PIN_TFT_SCL", 16 if r8 else 17),
        ("PIN_TFT_SDA", 15 if r8 else 33),
    ])
elif board == "wada-rak-tap-v2":
    env.Append(CPPDEFINES=[
        ("PIN_TFT_LEDA_CTL", 41), ("PIN_TFT_CS", 12), ("PIN_TFT_DC", 42),
        ("RAK_TS_FLIP_X", 1), ("RAK_TS_FLIP_Y", 1),
    ])
elif board == "wada-m9":
    env.Append(CPPDEFINES=["HAS_M9_KEYBOARD", ("PIN_TFT_CS", 16), ("PIN_TFT_DC", 15)])
else:
    env.Append(CPPDEFINES=[("PIN_TFT_LEDA_CTL", 42)])

if board == "wada-pager":
    env.Append(CPPDEFINES=["HAS_PAGER_KEYBOARD", "HAS_PAGER_ENCODER"])
elif board == "t-deck-tft":
    env.Append(CPPDEFINES=[
        ("HAS_TDECK_GT911", 1),
        ("HAS_TDECK_TRACKBALL", 1),
        ("HAS_TDECK_KEYBOARD", 1),
        ("LILYGO_TDECK", 1),
        ("PIN_TB_UP", 15),
        ("PIN_TB_DOWN", 3),
        ("PIN_TB_LEFT", 2),
        ("PIN_TB_RIGHT", 1),
    ])
