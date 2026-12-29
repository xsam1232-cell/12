import asyncio
import time

import http_client

API = "https://api.stripe.com"
DEAD = {
    "do_not_honor", "generic_decline", "card_declined", "insufficient_funds",
    "incorrect_cvc", "invalid_cvc", "expired_card", "incorrect_number",
    "invalid_number", "invalid_expiry_month", "invalid_expiry_year",
    "processing_error", "call_issuer", "transaction_not_allowed",
}
BLOCKED = {
    "pickup_card", "restricted_card", "lost_card", "stolen_card",
    "velocity_exceeded", "card_not_supported", "currency_not_supported",
}
RETRY = {"fraudulent", "authentication_required", "approve_with_id", "try_again_later"}

PLANS = [(50, "usd"), (100, "usd"), (50, "eur"), (30, "gbp"), (100, "inr")]


def _cls(code: str, ok: bool) -> str:
    if ok:
        return "live"
    c = (code or "").lower()
    if c in BLOCKED:
        return "blocked"
    if c in RETRY:
        return "retry"
    return "dead"


def _err(js: dict) -> tuple[str, str]:
    e = (js.get("error") or {})
    return e.get("code") or e.get("decline_code") or "", e.get("message") or ""


async def auth(key: str, proxy: str | None = None) -> dict:
    t0 = time.time()
    try:
        r = await http_client.get(f"{API}/v1/balance", key=key, proxy=proxy, timeout=25)
    except Exception as e:
        return {"status": 0, "code": "net", "msg": str(e)[:80], "ms": 0}
    return {"status": r.status, "code": "ok" if r.status == 200 else "bad",
            "msg": "valid" if r.status == 200 else "invalid",
            "ms": int((time.time() - t0) * 1000)}


async def _token(card: dict, key: str, proxy: str | None) -> tuple[str, str, str]:
    data = {
        "card[number]": card["num"], "card[exp_month]": card["mm"],
        "card[exp_year]": card["yy"], "card[cvc]": card["cvv"],
    }
    r = await http_client.post(f"{API}/v1/tokens", data, key=key, proxy=proxy, timeout=30)
    js = r.json()
    if r.status == 200 and js.get("id"):
        return js["id"], "", ""
    c, m = _err(js)
    return "", c, m


async def _charge(tok: str, key: str, proxy: str | None, amount: int, cur: str) -> tuple[bool, str, str]:
    data = {"amount": amount, "currency": cur, "source": tok, "description": "verify"}
    r = await http_client.post(f"{API}/v1/charges", data, key=key, proxy=proxy, timeout=35)
    js = r.json()
    if r.status == 200 and js.get("paid"):
        return True, "charged", f"{amount} {cur.upper()} ok"
    c, m = _err(js)
    return False, c, m


async def check(card: dict, key: str, proxy: str | None) -> dict:
    t0 = time.time()
    try:
        tok, c, m = await _token(card, key, proxy)
        if not tok:
            return {"status": _cls(c, False), "code": c, "msg": m,
                    "ms": int((time.time() - t0) * 1000)}
        ok, c2, m2 = await _charge(tok, key, proxy, 50, "usd")
        return {"status": _cls(c2, ok), "code": c2, "msg": m2,
                "ms": int((time.time() - t0) * 1000)}
    except Exception as e:
        return {"status": "err", "code": "net", "msg": str(e)[:80], "ms": 0}


async def kill(card: dict, key: str, proxy: str | None, tries: int = 5) -> dict:
    t0 = time.time()
    last = {"status": "err", "code": "net", "msg": "no attempt", "ms": 0}
    for i in range(min(tries, len(PLANS))):
        amount, cur = PLANS[i]
        try:
            tok, c, m = await _token(card, key, proxy)
            if not tok:
                last = {"status": _cls(c, False), "code": c, "msg": m,
                        "ms": int((time.time() - t0) * 1000)}
                if last["status"] == "blocked":
                    return last
                await asyncio.sleep(0.7)
                continue
            ok, c2, m2 = await _charge(tok, key, proxy, amount, cur)
            last = {"status": _cls(c2, ok), "code": c2, "msg": m2,
                    "ms": int((time.time() - t0) * 1000)}
            if ok or last["status"] == "blocked":
                return last
            if last["status"] == "retry":
                await asyncio.sleep(1.0)
                continue
            return last
        except Exception as e:
            last = {"status": "err", "code": "net", "msg": str(e)[:80], "ms": 0}
            await asyncio.sleep(0.6)
    return last