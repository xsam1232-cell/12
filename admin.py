from datetime import datetime, timezone

import config

TOP = "┏━━━━━━━━━━━━━━━━━━━"
MID = "┠───────────────────"
END = "┗━━━━━━━━━━━━━━━━━━━"

BADGE = {
    "live": "🟢 <b>LIVE / CHARGED</b>",
    "dead": "🔴 <b>DEAD</b>",
    "blocked": "🟠 <b>ALREADY BLOCKED</b>",
    "retry": "🟡 <b>RETRY / OTP</b>",
    "err": "⚫ <b>ERROR</b>",
}


def ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _who(o) -> str:
    return "@" + (getattr(o, "username", None) or str(getattr(o, "id", "?")))


def _tail(px: str, ms: int, key: str) -> str:
    tail = key[-4:] if len(key) > 18 else ""
    return (
        f"{MID}\n"
        f"🌐 {px or 'direct'}\n"
        f"🔑 {key[:14]}…{tail}\n"
        f"⚡ {ms} ms\n"
        f"🕒 {ts()}\n"
        f"🤖 {config.BOT_NAME}\n"
        f"{END}"
    )


def card_block(kind: str, card: str, owner, px: str, r: dict, key: str, cost: float) -> str:
    st = r.get("status", "err")
    return (
        f"{TOP}\n"
        f"👑 {_who(owner)}\n"
        f"{MID}\n"
        f"{kind}\n"
        f"{MID}\n"
        f"💳 <code>{card}</code>\n"
        f"🏦 {card[:6]}\n"
        f"{BADGE.get(st, BADGE['err'])}\n"
        f"📟 {r.get('code') or '-'}\n"
        f"💬 {(r.get('msg') or '-')[:120]}\n"
        f"🪙 -{cost:g}\n"
        + _tail(px, r.get("ms", 0), key)
    )


def mass_header(total: int, cost: float) -> str:
    return (
        f"{TOP}\n"
        f"📦 <b>MASS CHECK</b>\n"
        f"{MID}\n"
        f"🔢 cards: {total}\n"
        f"🪙 cost: {cost:g}\n"
        f"{MID}\n"
    )


def mass_line(i: int, card: str, r: dict) -> str:
    icon = {"live": "🟢", "dead": "🔴", "blocked": "🟠", "retry": "🟡"}.get(r.get("status"), "⚫")
    return f"{icon} <code>{card}</code> — {r.get('code') or '-'}\n"