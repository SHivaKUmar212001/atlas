"""Entry point: python -m atlas"""
import asyncio
import sys

from atlas.core.service import start_atlas


def main():
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(start_atlas())


if __name__ == "__main__":
    main()
