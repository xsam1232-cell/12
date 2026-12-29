import asyncio
import logging
import random
import time

import config
import http_client

log = logging.getLogger("proxy")

SRC = [
    "https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&protocol=http&proxy_format=ipport&format=text&country=us,gb,ca",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
]

POOL: list[str] = []
DEAD: set[str] = set()
_TS = 0.0
_L = asyncio.Lock()


def _parse(text: str) -> list[str]:
    out = []
    for line in text.split():
        line = line.strip()
        if line.count(":") == 1:
            h, p = line.split(":")
            if p.isdigit() and 1 <= int(p) <= 65535:
                out.append(f"{h}:{p}")
    return out


async def _fill() -> None:
    global _TS
    _TS = time.time()
    raw: list[str] = []
    for u in SRC:
        try:
            r = await http_client.get(u, timeout=20)
            if r.status == 200:
                raw += _parse(r.text)
        except Exception:
            continue
    random.shuffle(raw)
    raw = [p for p in dict.fromkeys(raw) if p not in DEAD][:120]

    sem = asyncio.Semaphore(40)
    ok: list[str] = []

    async def one(p: str):
        async with sem:
            try:
                r = await http_client.get("https://api.ipify.org?format=json", proxy=p, timeout=8)
                if r.status == 200:
                    ok.append(p)
            except Exception:
                DEAD.add(p)

    await asyncio.gather(*(one(p) for p in raw))
    POOL[:] = ok
    log.info("proxy pool: %d live", len(POOL))


async def refresh(force: bool = False) -> None:
    async with _L:
        if not force:
            if POOL and time.time() - _TS < 600:
                return
            if time.time() - _TS < 60:
                return
        await _fill()


async def pick() -> str:
    if len(POOL) < 15:
        await refresh()
    if POOL:
        return random.choice(POOL)
    return ""


def drop(p: str) -> None:
    DEAD.add(p)
    if p in POOL:
        POOL.remove(p)


async def loop() -> None:
    while True:
        try:
            await refresh(force=True)
        except Exception as e:
            log.warning("proxy loop: %s", e)
        await asyncio.sleep(600)