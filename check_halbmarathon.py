"""Meldet neue Halbmarathon-Angebote der Kölner Startplatzbörse."""

import json
import os
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


PAGE_URL = "https://generali-koeln-marathon.de/startplatzboerse/"
DATA_URL = "https://api.raceresult.com/432369/ZKOV3WVRYDVFME3QXBZ12BSB66PMDOXO"
CALLMEBOT_URL = "https://api.callmebot.com/whatsapp.php"
STATE_FILE = Path("state_halfmarathon.json")
DISCIPLINE = "halbmarathon"
MAX_OFFERS_IN_MESSAGE = 5
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; KoelnStartplatzMonitor/1.0; "
        "+https://generali-koeln-marathon.de/)"
    )
}


def get_text(cell) -> str:
    return " ".join(cell.get_text(" ", strip=True).split())


def fetch_offers() -> list[dict[str, str]]:
    # Die WordPress-Seite lädt die Tabelle separat von RaceResult nach.
    response = requests.get(DATA_URL, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    tables = soup.select("table")
    if not tables:
        preview = " ".join(response.text[:200].split())
        raise RuntimeError(
            "Die RaceResult-Antwort enthält keine Tabelle. "
            f"Content-Type={response.headers.get('content-type')!r}; Anfang={preview!r}"
        )

    offers = []
    for table in tables:
        for row in table.select("tr"):
            cells = row.find_all(["td", "th"], recursive=False)
            if len(cells) < 5:
                continue

            competition = get_text(cells[0])
            if competition.casefold() == "wettbewerb":
                continue
            if DISCIPLINE not in competition.casefold():
                continue

            link = cells[3].find("a", href=True)
            offers.append(
                {
                    "id": get_text(cells[1]) or get_text(cells[2]),
                    "startnummer": get_text(cells[1]),
                    "vorname": get_text(cells[2]),
                    "datum": get_text(cells[4]),
                    "kaufen": urljoin(PAGE_URL, link["href"]) if link else PAGE_URL,
                }
            )

    return offers


def load_known_ids() -> set[str] | None:
    if not STATE_FILE.exists():
        return None

    data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    ids = data.get("known_ids")
    if not isinstance(ids, list):
        raise RuntimeError(f"{STATE_FILE} enthält keine gültige known_ids-Liste.")
    return {str(item) for item in ids}


def save_known_ids(offers: list[dict[str, str]]) -> None:
    ids = sorted({offer["id"] for offer in offers if offer["id"]})
    STATE_FILE.write_text(
        json.dumps({"known_ids": ids}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def send_whatsapp(message: str) -> None:
    phone = os.getenv("CALLMEBOT_PHONE", "").strip()
    api_key = os.getenv("CALLMEBOT_API_KEY", "").strip()
    if not phone or not api_key:
        raise RuntimeError(
            "CALLMEBOT_PHONE oder CALLMEBOT_API_KEY fehlt in den GitHub Actions Secrets."
        )

    response = requests.get(
        CALLMEBOT_URL,
        params={"phone": phone, "text": message, "apikey": api_key},
        timeout=30,
    )
    safe_body = response.text.replace(phone, "[Telefonnummer]").replace(api_key, "[API-Schlüssel]")
    print(f"CallMeBot HTTP-Status: {response.status_code}; Antwort: {safe_body[:300]}")
    response.raise_for_status()


def format_message(new_offers: list[dict[str, str]], is_first_run: bool) -> str:
    heading = "Erster Check" if is_first_run else "Neuer Startplatz"
    lines = [
        f"{heading}: Halbmarathon beim Generali Köln Marathon",
        f"Neue passende Plätze: {len(new_offers)}",
        "",
    ]
    for offer in new_offers[:MAX_OFFERS_IN_MESSAGE]:
        lines.append(
            f"Nr. {offer['startnummer']} | {offer['vorname']} | "
            f"{offer['datum']}\nKaufen: {offer['kaufen']}"
        )
    if len(new_offers) > MAX_OFFERS_IN_MESSAGE:
        lines.append(f"Weitere Plätze: {len(new_offers) - MAX_OFFERS_IN_MESSAGE}")
    return "\n".join(lines)


def main() -> None:
    offers = fetch_offers()
    known_ids = load_known_ids()
    new_offers = [offer for offer in offers if known_ids is None or offer["id"] not in known_ids]

    print(f"Halbmarathon-Angebote gefunden: {len(offers)}")
    print(f"Neue Angebote: {len(new_offers)}")

    if new_offers:
        send_whatsapp(format_message(new_offers, is_first_run=known_ids is None))

    # Erst nach erfolgreichem Versand speichern, damit ein fehlgeschlagener
    # WhatsApp-Aufruf beim nächsten Lauf erneut versucht wird.
    save_known_ids(offers)


if __name__ == "__main__":
    main()
