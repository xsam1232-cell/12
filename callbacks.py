from aiogram import F, Router
from aiogram.types import CallbackQuery

import cards
import keys
import proxy
import report
import storage
import stripe_api

router = Router(name="cb")


@router.callback_query(F.data.startswith("re:"))
async def cb_recheck(q: CallbackQuery):
    c = cards.parse(q.data[3:])
    if not c:
        await q.answer("bad card", show_alert=True)
        return
    await q.answer("checking…")
    key = keys.pick(2) or keys.pick(1)
    if not key:
        await q.message.answer("🔑 pool khaali")
        return
    px = await proxy.pick()
    r = await stripe_api.check(c, key, px or None)
    await storage.bump(q.from_user.id, "chk", r["status"])
    await q.message.answer(
        report.card_block("♻️ <b>RE-CHECK</b>", c["s"], q.from_user, px, r, key, 0)
    )


@router.callback_query(F.data.startswith("kill:"))
async def cb_kill(q: CallbackQuery):
    c = cards.parse(q.data[5:])
    if not c:
        await q.answer("bad card", show_alert=True)
        return
    if not storage.is_admin(q.from_user.id) and storage.balance(q.from_user.id) < 3:
        await q.answer("🪙 3 credits chahiye", show_alert=True)
        return
    await q.answer("killing…")
    key = keys.pick(2) or keys.pick(1)
    if not key:
        await q.message.answer("🔑 pool khaali")
        return
    px = await proxy.pick()
    r = await stripe_api.kill(c, key, px or None)
    await storage.charge(q.from_user.id, 3)
    await storage.bump(q.from_user.id, "kill", r["status"])
    await q.message.answer(
        report.card_block("🔪 <b>KILL</b>", c["s"], q.from_user, px, r, key, 3)
    )