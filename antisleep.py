import asyncio
import logging

import config
import http_client

log = logging.getLogger("sleep")


async def loop(bot) -> None:
    me = config.PING_URL
    while True:
        try:
            await bot.get_me()
            if me:
                await http_client.get(me, timeout=15)
        except Exception as e:
            log.info("antisleep: %s", e)
        await asyncio.sleep(config.ANTISLEEP)


def start(bot) -> None:
    asyncio.create_task(loop(bot))