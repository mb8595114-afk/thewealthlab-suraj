"""Script, retention, branding, and dynamic template enhancer for YouTube Shorts & Longs."""
from __future__ import annotations

import hashlib
import re

DEFAULT_CHANNEL = {
    "channel_name": "The Wealth Lab",
    "handle": "@TheWealthLab-Suraj",
    "lang": "en",
    "niche": "personal finance and wealth building",
    "default_question_en": "Which wealth rule or money trap hit closest to home? Comment below — I reply to every answer!",
    "default_question_hi": "Aaj ki kaunsi baat aapko sabse zyada pasand aayi? Comment me batayein!",
}


def _pick_template_id(cfg: dict) -> int:
    if "template_id" in cfg:
        return int(cfg["template_id"]) % 4
    seed = int(cfg.get("seed", 1))
    if seed != 1:
        return seed % 4
    key = cfg.get("id") or cfg.get("yt_title") or "default"
    return int(hashlib.sha1(key.encode("utf-8")).hexdigest()[:8], 16) % 4


def _ensure_channel_mention(text: str, channel_name: str, lang: str) -> str:
    low = text.lower()
    tokens = [t for t in re.split(r"[^a-z0-9]+", channel_name.lower()) if len(t) > 2]
    if any(t in low for t in tokens[:2]):
        return text
    if lang == "hi":
        return f"{channel_name} par aaj dekhiye: {text}"
    return f"Welcome to {channel_name}. {text}"


def _ensure_viewer_question(text: str, question: str, channel_name: str, lang: str) -> str:
    has_q = "?" in text
    has_comment = any(k in text.lower() for k in ("comment", "batayein", "batao", "answer", "reply"))
    parts = [text.strip()]
    if not has_q:
        parts.append(question.strip())
    elif not has_comment:
        parts.append("Comment me apna jawab likhein!" if lang == "hi" else "Drop your answer in the comments — I reply to every one!")
    if channel_name.lower().split()[0] not in text.lower():
        if lang == "hi":
            parts.append(f"Kal ke naye episode ke liye {channel_name} ko subscribe zaroor karein.")
        else:
            parts.append(f"Subscribe to {channel_name} and come back tomorrow for the next episode.")
    return " ".join(p for p in parts if p)


def enhance_short_config(cfg: dict, channel_cfg: dict | None = None) -> dict:
    """Return an enriched copy of a Short config with channel name, viewer question, retention pacing, and varied template_id."""
    ch = dict(DEFAULT_CHANNEL)
    if channel_cfg:
        ch.update(channel_cfg)
    out = dict(cfg)
    raw_beats = cfg.get("beats", {})
    lang = out.get("lang", ch.get("lang", "en"))
    channel_name = ch["channel_name"]

    out["template_id"] = _pick_template_id(out)

    rate_map = {"hook": "+6%", "setup": "+3%", "escalate": "+6%", "panic": "+7%", "twist": "+3%", "cta": "+2%"}
    question = out.get("viewer_question") or (
        ch["default_question_hi"] if lang == "hi" else ch["default_question_en"]
    )
    out["viewer_question"] = question

    def _enrich_beat(key: str, beat: dict) -> dict:
        b = dict(beat)
        if key in rate_map and "rate" not in b:
            b["rate"] = rate_map[key]
        if key == "hook" and b.get("text"):
            b["text"] = _ensure_channel_mention(b["text"], channel_name, lang)
        if key == "cta" and b.get("text"):
            b["text"] = _ensure_viewer_question(b["text"], question, channel_name, lang)
        return b

    if isinstance(raw_beats, dict):
        out["beats"] = {k: _enrich_beat(k, v) for k, v in raw_beats.items()}
    elif isinstance(raw_beats, list):
        out["beats"] = [
            _enrich_beat(str(b.get("name") or b.get("beat") or b.get("id") or ""), b)
            for b in raw_beats
        ]
    else:
        out["beats"] = raw_beats
    out.setdefault("thumb_kicker", ch["handle"].upper())
    out.setdefault("thumb_line1", (out.get("hook_pill") or out.get("yt_title", "WATCH NOW"))[:28].upper())
    out.setdefault("thumb_line2", (out.get("twist_main") or channel_name)[:30].upper())
    return out


def enhance_long_config(cfg: dict, channel_cfg: dict | None = None) -> dict:
    """Return an enriched copy of a Long documentary config with channel name, viewer question, and varied thumbnail template_id."""
    ch = dict(DEFAULT_CHANNEL)
    if channel_cfg:
        ch.update(channel_cfg)
    out = dict(cfg)
    segs = [dict(s) for s in cfg.get("segments", [])]
    lang = out.get("lang", ch.get("lang", "en"))
    channel_name = ch["channel_name"]

    out["template_id"] = _pick_template_id(out)

    if segs:
        if segs[0].get("text"):
            segs[0]["text"] = _ensure_channel_mention(segs[0]["text"], channel_name, lang)
        question = out.get("viewer_question") or (
            ch["default_question_hi"] if lang == "hi" else ch["default_question_en"]
        )
        out["viewer_question"] = question
        if segs[-1].get("text"):
            segs[-1]["text"] = _ensure_viewer_question(segs[-1]["text"], question, channel_name, lang)

    out["segments"] = segs
    return out
