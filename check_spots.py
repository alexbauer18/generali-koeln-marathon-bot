import hashlib
import json
import os
import urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
import requests

URL = "https://generali-koeln-marathon.de/startplatzboerse/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128.0.0.0"}
STATE_FILE = Path("state.json")

PHONE = os.environ["CALLMEBOT_PHONE"]
API_KEY = os.environ["CALLMEBOT_API_KEY"]

# Phrases, die auf der Seite stehen, wenn KEIN Platz frei ist (ggf. an exakten Seitentext anpassen)
EMPTY_INDICATORS = [
    "aktuell keine startplätze",
    "keine angebote vorhanden",
    "momentan sind keine",
    "noch nicht geöffnet",
]


def send_whatsapp(message: str) -> None:
    encoded = urllib.parse.quote_plus(message)
    api_url = f"https://api.callmebot.com/whatsapp.php?phone={PHONE}&text={encoded}&apikey={API_KEY}"
    r = requests.get(api_url, timeout=15)
    print(f"WhatsApp Status: {r.status_code}")
    r.raise_for_status()


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"hm_hash": "", "marathon_hash": ""}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def extract_relevant_lines(soup: BeautifulSoup, keyword: str, exclude: str | None = None) -> list[str]:
    matches = []
    for tag in soup.find_all(["tr", "li", "div", "p", "article"]):
        text = " ".join(tag.get_text(" ", strip=True).split())
        low = text.lower()
        if not text or len(text) > 400:
            continue
        if any(ind in low for ind in EMPTY_INDICATORS):
            continue
        if keyword in low and (exclude is None or exclude not in low):
            if text not in matches:
                matches.append(text)
    return matches


def main() -> None:
    resp = requests.get(URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    state = load_state()

    # Variante 1: Halbmarathon
    hm_lines = extract_relevant_lines(soup, keyword="halbmarathon")
    hm_hash = hashlib.sha256("\n".join(hm_lines).encode("utf-8")).hexdigest() if hm_lines else ""

    # Variante 2: Marathon (ohne "halbmarathon")
    m_lines = extract_relevant_lines(soup, keyword="marathon", exclude="halbmarathon")
    m_hash = hashlib.sha256("\n".join(m_lines).encode("utf-8")).hexdigest() if m_lines else ""

    print(f"Treffer Halbmarathon: {len(hm_lines)} | Treffer Marathon: {len(m_lines)}")

    if hm_lines and hm_hash != state.get("hm_hash"):
        preview = "\n".join(f"- {line[:120]}" for line in hm_lines[:3])
        send_whatsapp(f"HALBMARATHON Startplatz-Update in Koeln!\n{preview}")
        state["hm_hash"] = hm_hash

    if m_lines and m_hash != state.get("marathon_hash"):
        preview = "\n".join(f"- {line[:120]}" for line in m_lines[:3])
        send_whatsapp(f"MARATHON Startplatz-Update in Koeln!\n{preview}")
        state["marathon_hash"] = m_hash

    save_state(state)


if __name__ == "__main__":
    main()
