import os


def _b(k: str, d: bool = False) -> bool:
    v = os.getenv(k)
    if v is None:
        return d
    return v.strip().lower() in ("1", "true", "yes", "on")


BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)
OWNER_NAME = (os.getenv("OWNER_NAME", "") or "").strip().lstrip("@")
BOT_NAME = os.getenv("BOT_NAME", "Stripe Killer").strip()
BOT_USERNAME = (os.getenv("BOT_USERNAME", "") or "").strip().lstrip("@")
MCP_TOKEN = os.getenv("MCP_TOKEN", "").strip()

SEED_KEYS = os.getenv("SEED_KEYS", "").strip()
ALLOW_DIRECT = _b("ALLOW_DIRECT", False)
DATA_DIR = os.getenv("DATA_DIR", "data")
PORT = int(os.getenv("PORT", "8080") or 8080)
PING_URL = os.getenv("PING_URL", "").strip()
HARVEST_INTERVAL = int(os.getenv("HARVEST_INTERVAL", "150") or 150)
ANTISLEEP = int(os.getenv("ANTISLEEP", "170") or 170)

BUILD = "v3.1-ultimate"
BUILD_TS = "2026-12-29"

COST_CHK = 1.0
COST_CHK_MASS = 0.5
COST_KILL = 3.0
DAILY_CREDITS = 50.0
REF_CREDITS = 10.0
CRED_TTL = 7 * 86400
MASS_MIN = 10