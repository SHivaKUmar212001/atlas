from __future__ import annotations

import logging
import threading

logger = logging.getLogger(__name__)

_registered = False


def register_hotkey(hotkey: str, callback):
    global _registered
    if _registered:
        return

    def _listener():
        try:
            import keyboard
            keyboard.add_hotkey(hotkey, callback)
            logger.info("Global hotkey registered: %s", hotkey)
            keyboard.wait()
        except ImportError:
            logger.warning("keyboard module not available — hotkey disabled")
        except Exception as e:
            logger.warning("Hotkey registration failed: %s", e)

    t = threading.Thread(target=_listener, daemon=True)
    t.start()
    _registered = True
