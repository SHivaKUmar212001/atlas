from __future__ import annotations

import logging
import sys
import threading

from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)

_popup_ref = None


def _create_icon_image(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, size - 4, size - 4], fill=(59, 130, 246), outline=(30, 64, 175), width=2)
    cx, cy = size // 2, size // 2
    draw.text((cx - 6, cy - 8), "A", fill="white")
    return img


def _on_open_chat(icon, item):
    from atlas.ui.popup import show_popup
    show_popup()


def _on_pause(icon, item):
    logger.info("Atlas paused by user")


def _on_quit(icon, item):
    icon.stop()
    import os
    os._exit(0)


def run_tray():
    try:
        import pystray
        from pystray import MenuItem

        icon = pystray.Icon(
            "Atlas",
            _create_icon_image(),
            "Atlas AI",
            menu=pystray.Menu(
                MenuItem("Open Chat", _on_open_chat, default=True),
                MenuItem("Pause Atlas", _on_pause),
                pystray.Menu.SEPARATOR,
                MenuItem("Quit", _on_quit),
            ),
        )
        logger.info("System tray icon running")
        icon.run()
    except Exception as e:
        logger.warning("Tray icon unavailable (expected on non-Windows): %s", e)
        # Keep thread alive so asyncio.gather doesn't exit
        import time
        while True:
            time.sleep(60)
