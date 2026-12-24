import asyncio


def selector_loop_factory() -> asyncio.AbstractEventLoop:
    """Return a SelectorEventLoop instance compatible with Psycopg 3 async on Windows."""
    return asyncio.SelectorEventLoop()
