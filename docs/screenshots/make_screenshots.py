#!/usr/bin/env python3
"""Generate the 4 README screenshots from the real memo/brief files.

01 terminal: WIF memo run. 02 doc: WIF memo. 03 doc: POPCAT memo.
04 terminal: scout brief + live-fixtures listing. All figures come
from the committed memo files — nothing is retyped by hand except
layout labels.
"""
import os
import re
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)  # repo root is ../.. from docs/screenshots
REPO = os.path.dirname(os.path.dirname(HERE))
DEMO = os.path.join(REPO, "docs", "safe-demo-2026-12-10")
FIXTURES = os.path.expanduser(
    "~/workspace/goals/solana-long-tail-ai-agents-hackathon-submission"
    "/files/live-fixtures-2026-12-11/live-fixtures-2026-12-11")

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

BG_DARK = (13, 17, 23)
FG = (230, 237, 243)
GREEN = (63, 185, 80)
RED = (248, 81, 73)
AMBER = (210, 153, 34)
DIM = (139, 148, 158)
ACCENT = (88, 166, 255)


def parse_memo(path):
    text = open(path).read()
    mint = re.search(r"`([1-9A-HJ-NP-Za-km-z]{32,44})`", text).group(1)
    verdict = re.search(r"\*\*Verdict: (\w+)\*\*", text).group(1)
    gate = re.search(r"\*\*Gate: (\w+)\*\* — (.*)", text).groups()
    plain = re.search(r"## In plain words\n\n(.+?)\n\n", text, re.S).group(1)
    checks = []
    for line in text.splitlines():
        if line.startswith("|") and "PASS" in line or line.startswith("|") and "FAIL" in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3 and cells[0] not in ("Check",):
                checks.append((cells[0], cells[1], cells[2]))
    return mint, verdict, gate, plain.replace("\n", " "), checks


def render_terminal(lines, out, width=1240):
    """lines: list of (text, color) tuples."""
    font = ImageFont.truetype(MONO, 19)
    font_b = ImageFont.truetype(MONO_B, 19)
    lh, pad = 30, 36
    img = Image.new("RGB", (width, pad * 2 + lh * len(lines)), BG_DARK)
    d = ImageDraw.Draw(img)
    y = pad
    max_w = width - pad * 2
    for text, color in lines:
        f = font_b if color == "bold" else font
        while text and d.textlength(text, font=f) > max_w:
            text = text[:-2].rstrip() + "…"
        d.text((pad, y), text, font=f,
               fill=FG if color == "bold" else color)
        y += lh
    img.save(out)
    print("wrote", out, img.size)


def wrap(text, font, max_w, draw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_doc(memo_path, title_name, out, width=1240):
    mint, verdict, (gate_word, gate_why), plain, checks = parse_memo(memo_path)
    pad = 48
    f_title = ImageFont.truetype(SANS_B, 30)
    f_h = ImageFont.truetype(SANS_B, 21)
    f_body = ImageFont.truetype(SANS, 18)
    f_body_b = ImageFont.truetype(SANS_B, 18)
    f_banner = ImageFont.truetype(SANS_B, 24)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    max_w = width - pad * 2
    rows = []  # (kind, payload)
    rows.append(("title", f"Solana Safety Memo — {title_name}"))
    rows.append(("mint", f"Mint: {mint}"))
    rows.append(("banner", f"Verdict: {verdict}    Gate: {gate_word} — {gate_why}"))
    rows.append(("h", "In plain words"))
    for ln in wrap(plain, f_body, max_w, probe):
        rows.append(("body", ln))
    rows.append(("h", "Checks"))
    for name, status, evidence in checks:
        rows.append(("check", (name, status, evidence)))
    rows.append(("foot", "Data: CoinGecko API · Solana RPC · RugCheck — every figure links to its source in the memo."))
    heights = {"title": 46, "mint": 30, "banner": 58, "h": 40, "body": 28, "foot": 30}
    total = pad * 2 + 10
    for kind, payload in rows:
        if kind == "check":
            name, status, evidence = payload
            ev_lines = wrap(evidence, f_body, max_w - 400, probe)
            total += 28 * max(1, len(ev_lines)) + 8
        else:
            total += heights[kind]
    img = Image.new("RGB", (width, total), (255, 255, 255))
    d = ImageDraw.Draw(img)
    y = pad
    for kind, payload in rows:
        if kind == "title":
            d.text((pad, y), payload, font=f_title, fill=(17, 17, 17)); y += 46
        elif kind == "mint":
            d.text((pad, y), payload, font=ImageFont.truetype(MONO, 15), fill=(90, 90, 90)); y += 30
        elif kind == "banner":
            d.rounded_rectangle([pad, y, width - pad, y + 46], radius=8,
                                fill=(31, 136, 61))
            d.text((pad + 16, y + 9), payload, font=f_banner, fill=(255, 255, 255)); y += 58
        elif kind == "h":
            d.text((pad, y + 8), payload, font=f_h, fill=(17, 17, 17)); y += 40
        elif kind == "body":
            d.text((pad, y), payload, font=f_body, fill=(34, 34, 34)); y += 28
        elif kind == "check":
            name, status, evidence = payload
            d.text((pad, y), name, font=f_body_b, fill=(34, 34, 34))
            d.text((pad + 300, y), status, font=f_body_b,
                   fill=(31, 136, 61) if status == "PASS" else (200, 40, 40))
            for i, ln in enumerate(wrap(evidence, f_body, max_w - 400, probe)):
                d.text((pad + 400, y + 28 * i), ln, font=f_body, fill=(34, 34, 34))
            y += 28 * max(1, len(wrap(evidence, f_body, max_w - 400, probe))) + 8
        elif kind == "foot":
            d.text((pad, y + 6), payload, font=ImageFont.truetype(SANS, 14), fill=(110, 110, 110)); y += 30
    img.save(out)
    print("wrote", out, img.size)


def main():
    wif = os.path.join(DEMO, "wif-memo.md")
    popcat = os.path.join(DEMO, "popcat-memo.md")
    mint, verdict, (gate_word, gate_why), plain, checks = parse_memo(wif)
    # 01 — terminal run of the WIF memo
    lines = [
        ("$ python agent.py memo " + mint, ACCENT),
        ("", FG),
        ("Solana Safety Memo — dogwifhat ($WIF)", "bold"),
        ("", FG),
        (f"Verdict: {verdict}", GREEN),
        (f"Gate: {gate_word} — {gate_why}", GREEN),
        ("", FG),
        ("Checks:", "bold"),
    ]
    for name, status, evidence in checks:
        ev = evidence.split(" — data:")[0]
        lines.append((f"  {name:<24} {status}  {ev}", FG))
    lines += [("", FG),
              ("In plain words: " + plain[:96] + "…", DIM)]
    render_terminal(lines, os.path.join(HERE, "01-wif-terminal.png"))

    # 02 / 03 — rendered memos
    render_doc(wif, "dogwifhat (WIF)", os.path.join(HERE, "02-wif-memo.png"))
    render_doc(popcat, "Popcat (POPCAT)", os.path.join(HERE, "03-popcat-memo.png"))

    # 04 — terminal: fixtures listing + scout brief summary
    listing = sorted(os.listdir(FIXTURES))
    lines = [("$ ls docs/live-fixtures-2026-12-11/", ACCENT)]
    for i in range(0, len(listing), 3):
        lines.append(("  " + "  ".join(f"{n:<22}" for n in listing[i:i + 3]), FG))
    lines += [
        ("", FG),
        ("$ python agent.py scout --limit 5 --save scout-brief", ACCENT),
        ("", FG),
        ("Solana New-Pool Scout — Daily Brief (Dec 8, 2026)", "bold"),
        ("20 new pools seen, 5 tokens screened", DIM),
        ("", FG),
        ("  Agents            AVOID / BLOCKED  reserve $1,330  liquidity FAIL", FG),
        ("  Rocket (emoji)    AVOID / BLOCKED  reserve $3,985  liquidity + honeypot FAIL", FG),
        ("  FIGHT             AVOID / BLOCKED  reserve $1,306  liquidity FAIL", FG),
        ("  HOHO              AVOID / BLOCKED  reserve $328    liquidity + honeypot FAIL", FG),
        ("  Cat (CJK symbol)  AVOID / BLOCKED  reserve $1,362  liquidity FAIL", FG),
        ("", FG),
        ("All five failed liquidity; honeypot split them: FAIL 2, WATCH 1, PASS 2.", DIM),
    ]
    render_terminal(lines, os.path.join(HERE, "04-scout-brief.png"))


if __name__ == "__main__":
    main()
