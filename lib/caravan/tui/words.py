"""What is said: sizes, ranks, and how a job is getting on. The same words as in the window (qml/Stock.qml)."""
import textwrap

RANKS = ((40, "Legendary", ("#ff9a2e", 11)), (20, "Renowned", ("#b668ff", 13)), (8, "Trusted", ("#4a9dff", 12)), (2, "Known", ("#4fd35a", 10)), (0, "Hidden gem", ("#7fd8cf", 14)))
OVER = ("done", "failed", "stopped")


def rank(w):
    """How well known something is, by the share of Arch users who have it: (word, colour), or None"""
    return next(((name, ink) for least, name, ink in RANKS if w["users"] >= least), None) if "users" in w else None


def size(b):
    return "" if not b else f"{max(1, round(b / 1e3))} kB" if b < 1e6 else f"{b / 1e6:.1f} MB" if b < 1e7 else f"{b / 1e6:.0f} MB" if b < 1e9 else f"{b / 1e9:.1f} GB"


def some(names, most=4):
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def wrap(text, wide):
    return textwrap.wrap(text, max(8, wide)) if text else []


def saying(j):
    share = f" {round(j['part'] * 100)}%" if 0 < j["part"] < 1 else ""
    doing = {"remove": "Removing", "update": "Updating"}.get(j["op"], "Installing")
    return {"waiting": "In line", "asking": "Your password, please", "fetching": "Fetching" + share, "working": doing + share}.get(j["stage"], "")


def finished(j, w):
    """What to say when a job is over: (words, whether it went well)"""
    name = j["name"] or "The update"
    if j["stage"] == "stopped":
        return f"{name}: called off. Nothing was changed.", True
    if j["stage"] == "failed":
        return f"{name}{' is still here' if j['op'] == 'remove' else ' did not make it'}. {j['why']}", False
    if j["op"] == "remove":
        return f"{name} is gone. Your own files and settings stayed where they were.", True
    if j["op"] == "update":
        return "Everything is up to date. Restart the computer when it suits you.", True
    word = w.get("word") if w else ""
    return f"{name} is in your pack." + (f" Type {word}{' in a new terminal' if w.get('hook', {}).get('auto') else ''}." if word else ""), True
