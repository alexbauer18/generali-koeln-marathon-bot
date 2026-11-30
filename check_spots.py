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


def extract_offers(soup: BeautifulSoup) -> tuple[list[str], list[str]]:
    hm_offers = []
    m_offers = []

    for row in soup.select("table tr"):
        cells = [" ".join(c.get_text(" ", strip=True).split()) for c in row.find_all(["td", "th"])]
        if len(cells) < 5 or cells[0].lower() == "wettbewerb":
            continue

        disziplin = cells[0].lower()
        summary = f"{cells[0]} | Nr. {cells[1]} | {cells[2]} ({cells[4]})"

        if "halbmarathon" in disziplin:
            hm_offers.append(summary)
        elif "marathon" in disziplin:
            m_offers.append(summary)

    return hm_offers, m_offers


def main() -> None:
    resp = requests.get(URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    hm_offers, m_offers = extract_offers(soup)
    print(f"Treffer Halbmarathon: {len(hm_offers)} | Treffer Marathon: {len(m_offers)}")

    state = load_state()

    hm_hash = hashlib.sha256("\n".join(hm_offers).encode("utf-8")).hexdigest() if hm_offers else ""
    m_hash = hashlib.sha256("\n".join(m_offers).encode("utf-8")).hexdigest() if m_offers else ""

    if hm_offers and hm_hash != state.get("hm_hash"):
        preview = "\n".join(f"- {item}" for item in hm_offers[:5])
        send_whatsapp(f"HALBMARATHON Startplatz-Update in Koeln ({len(hm_offers)}):\n{preview}")
        state["hm_hash"] = hm_hash

    if m_offers and m_hash != state.get("marathon_hash"):
        preview = "\n".join(f"- {item}" for item in m_offers[:5])
        send_whatsapp(f"MARATHON Startplatz-Update in Koeln ({len(m_offers)}):\n{preview}")
        state["marathon_hash"] = m_hash

    save_state(state)


if __name__ == "__main__":
    main()
