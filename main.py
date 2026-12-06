"""Knife Hit — точка входа.  Запуск:  python main.py"""
import logging
import sys
import traceback

import config as C


def _setup_logging():
    handlers = [logging.StreamHandler(sys.stderr)]
    try:
        handlers.append(logging.FileHandler(C.get_save_dir() / "knifehit.log", encoding="utf-8"))
    except OSError:
        pass
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s: %(message)s",
                        handlers=handlers)


def main():
    _setup_logging()
    log = logging.getLogger("knifehit")
    try:
        import pygame                                           # noqa: F401
    except ImportError:
        print("Не найден pygame. Установите:  python -m pip install pygame-ce\n"
              "(для Python 3.15 нужен именно pygame-ce, обычный pygame на 3.15 не ставится)")
        return 1
    from game.game_manager import GameManager
    try:
        GameManager().run()
    except Exception:                                           # noqa: BLE001
        log.error("Критическая ошибка:\n%s", traceback.format_exc())
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
