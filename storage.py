import asyncio
import json
import os
import random
import string
import time

import config

_L = asyncio.Lock()
PATH = ""
DB = {"users": {}, "codes": {}, "keys": {"1": [], "2": []}, "bins": []}


def _new() -> dict:
    return {
        "credits": 0.0, "bonus": 0.0, "cred_exp": 0.0,
        "total": 0, "chk": 0, "live": 0, "dead": 0, "blocked": 0,
        "kill": 0, "ping": 0, "daily": 0.0, "refs": 0,
        "ref_by": None, "admin": False, "ts": time.time(),
    }


def _u(uid) -> dict:
    u = DB["users"].setdefault(str(uid), _new())
    if u["credits"] and time.time() > u["cred_exp"]:
        u["credits"] = 0.0
    return u


async def _save() -> None:
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(DB, f)
    os.replace(tmp, PATH)


async def init() -> None:
    global PATH
    os.makedirs(config.DATA_DIR, exist_ok=True)
    PATH = os.path.join(config.DATA_DIR, "db.json")
    if os.path.exists(PATH):
        try:
            with open(PATH, "r", encoding="utf-8") as f:
                DB.update(json.load(f))
        except Exception:
            pass
    DB.setdefault("users", {})
    DB.setdefault("codes", {})
    DB.setdefault("keys", {"1": [], "2": []})
    DB["keys"].setdefault("1", [])
    DB["keys"].setdefault("2", [])
    DB.setdefault("bins", [])
    if config.ADMIN_ID:
        _u(config.ADMIN_ID)["admin"] = True
    await _save()


def get(uid) -> dict:
    return _u(uid)


def balance(uid) -> float:
    u = _u(uid)
    return round(u["credits"] + u["bonus"], 2)


def is_admin(uid) -> bool:
    if config.ADMIN_ID and int(uid) == config.ADMIN_ID:
        return True
    return bool(_u(uid)["admin"])


def any_admin() -> bool:
    if config.ADMIN_ID:
        return True
    return any(u.get("admin") for u in DB["users"].values())


async def claim(uid) -> bool:
    async with _L:
        if any_admin():
            return False
        _u(uid)["admin"] = True
        await _save()
    return True


async def add(uid, amount: float, bonus: bool = False) -> None:
    async with _L:
        u = _u(uid)
        if bonus:
            u["bonus"] = round(u["bonus"] + amount, 2)
        else:
            u["credits"] = round(u["credits"] + amount, 2)
            u["cred_exp"] = time.time() + config.CRED_TTL
        await _save()


async def charge(uid, amount: float) -> bool:
    if is_admin(uid):
        return True
    async with _L:
        u = _u(uid)
        if u["credits"] >= amount:
            u["credits"] = round(u["credits"] - amount, 2)
        elif u["credits"] + u["bonus"] >= amount:
            rest = round(amount - u["credits"], 2)
            u["credits"] = 0.0
            u["bonus"] = round(u["bonus"] - rest, 2)
        else:
            return False
        await _save()
    return True


async def bump(uid, field: str, status: str = "") -> None:
    async with _L:
        u = _u(uid)
        u["total"] += 1
        if field in u:
            u[field] += 1
        if status == "live":
            u["live"] += 1
        elif status == "dead":
            u["dead"] += 1
        elif status == "blocked":
            u["blocked"] += 1
        await _save()


async def set_ping(uid, ms: int) -> None:
    async with _L:
        _u(uid)["ping"] = ms
        await _save()


async def daily(uid) -> bool:
    async with _L:
        u = _u(uid)
        if time.time() - u["daily"] < 86400:
            return False
        u["daily"] = time.time()
        u["credits"] = round(u["credits"] + config.DAILY_CREDITS, 2)
        u["cred_exp"] = time.time() + config.CRED_TTL
        await _save()
    return True


async def ref(uid, by) -> bool:
    if int(uid) == int(by):
        return False
    async with _L:
        u = _u(uid)
        if u["ref_by"]:
            return False
        b = DB["users"].get(str(by))
        if not b:
            return False
        u["ref_by"] = int(by)
        b["refs"] += 1
        b["bonus"] = round(b["bonus"] + config.REF_CREDITS, 2)
        await _save()
    return True


def _code() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


async def code_new(credits: float, secs: int, by) -> str:
    async with _L:
        c = _code()
        while c in DB["codes"]:
            c = _code()
        DB["codes"][c] = {"c": credits, "exp": time.time() + secs, "by": int(by), "uses": 0, "max": 1}
        await _save()
    return c


async def redeem(uid, code: str):
    code = code.strip().upper()
    async with _L:
        for k in [k for k, v in DB["codes"].items() if v["exp"] < time.time()]:
            DB["codes"].pop(k, None)
        c = DB["codes"].get(code)
        if not c:
            return False, "Code galat ya expire."
        if c["uses"] >= c["max"]:
            return False, "Code ki limit khatam."
        c["uses"] += 1
        u = _u(uid)
        u["bonus"] = round(u["bonus"] + c["c"], 2)
        if c["uses"] >= c["max"]:
            DB["codes"].pop(code, None)
        await _save()
    return True, f"{c['c']:g} credits add (kabhi expire nahi)"


def codes_active() -> list:
    now = time.time()
    return [(k, v) for k, v in DB["codes"].items() if v["exp"] > now]


async def key_add(k: str, tier: int = 1) -> bool:
    async with _L:
        if k in DB["keys"]["1"] or k in DB["keys"]["2"]:
            return False
        DB["keys"][str(tier)].append(k)
        await _save()
    return True


async def key_promote(k: str) -> None:
    async with _L:
        if k in DB["keys"]["1"]:
            DB["keys"]["1"].remove(k)
            if k not in DB["keys"]["2"]:
                DB["keys"]["2"].append(k)
            await _save()


async def key_remove(k: str) -> bool:
    async with _L:
        for t in ("1", "2"):
            if k in DB["keys"][t]:
                DB["keys"][t].remove(k)
                await _save()
                return True
    return False


async def key_wipe(keep: int = 100) -> None:
    async with _L:
        if len(DB["keys"]["1"]) > keep:
            DB["keys"]["1"] = DB["keys"]["1"][-keep:]
            await _save()


def key_count(tier: int = 0) -> int:
    if tier:
        return len(DB["keys"][str(tier)])
    return len(DB["keys"]["1"]) + len(DB["keys"]["2"])


def key_pick(tier: int = 0) -> str:
    pool = DB["keys"]["2"] if (tier == 2 or (tier == 0 and DB["keys"]["2"])) else DB["keys"]["1"]
    return random.choice(pool) if pool else ""


def key_tier1() -> list:
    return list(DB["keys"]["1"])


async def bin_block(b: str) -> bool:
    async with _L:
        if b in DB["bins"]:
            return False
        DB["bins"].append(b)
        await _save()
    return True


def bin_blocked(bin6: str) -> bool:
    return any(bin6.startswith(b) for b in DB["bins"])


def top(n: int = 10) -> list:
    rows = sorted(DB["users"].items(), key=lambda x: x[1].get("live", 0), reverse=True)
    return [(k, v) for k, v in rows if v.get("live")][:n]