import re
import time

RE = re.compile(r"^(\d{13,19})\D+(\d{1,2})\D+(\d{2,4})\D+(\d{3,4})$")


def luhn(n: str) -> bool:
    s = 0
    for i, ch in enumerate(reversed(n)):
        d = int(ch)
        if i % 2:
            d *= 2
            if d > 9:
                d -= 9
        s += d
    return s % 10 == 0


def parse(raw: str):
    raw = (raw or "").strip().replace(" ", "")
    m = RE.match(raw)
    if not m:
        return None
    num, mm, yy, cvv = m.groups()
    mm = mm.zfill(2)
    if len(yy) == 4:
        yy = yy[2:]
    if not (1 <= int(mm) <= 12):
        return None
    if not luhn(num):
        return None
    now = time.gmtime()
    if (2000 + int(yy), int(mm)) < (now.tm_year, now.tm_mon):
        return None
    return {"num": num, "mm": mm, "yy": yy, "cvv": cvv, "bin": num[:6],
            "s": f"{num}|{mm}|{yy}|{cvv}"}


def parse_many(raw: str) -> list:
    out = []
    for line in re.split(r"[\n,;]+", raw or ""):
        c = parse(line)
        if c:
            out.append(c)
    return out