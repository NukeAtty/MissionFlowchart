import ctypes
import os
from ctypes import wintypes


FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')

FONT_WEIGHTS = {
    'Regular': 'HarmonyOS_Sans_SC_Regular.ttf',
    'Bold': 'HarmonyOS_Sans_SC_Bold.ttf',
    'Light': 'HarmonyOS_Sans_SC_Light.ttf',
    'Medium': 'HarmonyOS_Sans_SC_Medium.ttf',
}


def load_fonts():
    FR_PRIVATE = 0x10
    loaded = []
    for weight, filename in FONT_WEIGHTS.items():
        path = os.path.join(FONTS_DIR, filename)
        if os.path.exists(path):
            ctypes.windll.gdi32.AddFontResourceExW(path, FR_PRIVATE, 0)
            loaded.append(path)
    if loaded:
        try:
            ctypes.windll.user32.SendMessageW(0xFFFF, 0x001D, 0, 0)
        except Exception:
            pass
