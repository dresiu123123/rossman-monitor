
import os
import json
import requests
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

STATUS_FILE = "status.json"

PRODUKTY = {
    "Autumn Vibes": {
        "url": "https://www.rossmann.pl/Produkt/Wody-toaletowe/Maison-Margiela-Replica-Autumn-Vibes-woda-toaletowa-unisex-100-ml,2097244,13280"
    },
    "By the Fireplace": {
        "url": "https://www.rossmann.pl/Produkt/Wody-toaletowe/Maison-Margiela-Replica-By-the-Fireplace-woda-toaletowa-unisex-100-ml,2077049,13280"
    }, 
        "Swiss Arabian Incense": {
        "url": "https://www.rossmann.pl/Produkt/Wody-perfumowane/Swiss-Arabian-Incense-woda-perfumowana-unisex-50-ml,2111705,13279"
    },

    "Replica When the Rain Stops 30ml": {
        "url": "https://www.rossmann.pl/Produkt/Wody-toaletowe/Maison-Margiela-Replica-When-the-Rain-Stops-woda-toaletowa-dla-kobiet-30-ml,2092740,13267"
    },

    "Montale Arabians Tonka": {
        "url": "https://www.rossmann.pl/Produkt/Wody-perfumowane/Montale-Arabians-Tonka-woda-perfumowana-unisex-100-ml,2121416,13279"
    },

    "Replica Jazz Club": {
        "url": "https://www.rossmann.pl/Produkt/Wody-toaletowe/Maison-Margiela-Replica-Jazz-Club-woda-toaletowa-dla-mezczyzn-100-ml,2076986,13274"
    },

    "Replica When the Rain Stops 100ml": {
        "url": "https://www.rossmann.pl/Produkt/Wody-toaletowe/Maison-Margiela-Replica-When-the-Rain-Stops-woda-toaletowa-unisex-100-ml,2076989,13280"
    },

    "Swiss Arabian Patchouli 01": {
        "url": "https://www.rossmann.pl/Produkt/Ekstrakty-perfum/Swiss-Arabian-Patchouli-01-ekstrakt-perfum-unisex-50-ml,2144668,19815"
    },

    "Francesca Bianchi The Black Knight": {
        "url": "https://www.rossmann.pl/Produkt/Ekstrakty-perfum/Francesca-Bianchi-The-Black-Knight-ekstrakt-perfum-unisex-30-ml,2121409,19815"
    },

    "Francesca Bianchi The Dark Side": {
        "url": "https://www.rossmann.pl/Produkt/Ekstrakty-perfum/Francesca-Bianchi-The-Dark-Side-ekstrakt-perfum-unisex-30-ml,2121408,19815"
    },

    "Francesca Bianchi Tyger Tyger": {
        "url": "https://www.rossmann.pl/Produkt/Ekstrakty-perfum/Francesca-Bianchi-Tyger-Tyger-ekstrakt-perfum-unisex-30-ml,2121406,19815"
    },

    "Francesca Bianchi Under My Skin": {
        "url": "https://www.rossmann.pl/Produkt/Ekstrakty-perfum/Francesca-Bianchi-Under-My-Skin-ekstrakt-perfum-unisex-30-ml,2121405,19815"
    }
    
}


def wczytaj_status():
    try:
        with open(STATUS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def zapisz_status(status):
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=4)


def wyslij_powiadomienie(nazwa, url):
    if not DISCORD_WEBHOOK_URL:
        print("Brak konfiguracji webhooka Discord!")
        return False

    wiadomosc = {
        "content": "🚨 **ROSSMANN ALERT – PRODUKT DOSTĘPNY!**",
        "embeds": [{
            "title": f"✅ {nazwa}",
            "description": (
                "Produkt jest dostępny!\n\n"
                f"[🛒 KUP TERAZ – ROSSMANN]({url})"
            ),
            "url": url,
            "color": 5763719,
            "footer": {
                "text": "Rossmann Monitor • GitHub Actions"
            }
        }]
    }

    try:
        response = requests.post(
            DISCORD_WEBHOOK_URL,
            json=wiadomosc,
            timeout=15
        )
        response.raise_for_status()
        print(f"Wysłano Discord: {nazwa}")
        return True

    except requests.RequestException as e:
        print(f"Błąd Discord: {e}")
        return False


def sprawdz_produkty():
    statusy = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for nazwa, dane in PRODUKTY.items():
            try:
                print(f"Sprawdzam: {nazwa}")

                page.goto(
                    dane["url"],
                    wait_until="domcontentloaded",
                    timeout=45000
                )

                page.wait_for_timeout(3000)
                tekst = page.locator("body").inner_text()

                if "Chwilowo niedostępny" in tekst:
                    statusy[nazwa] = False
                    print(f"{nazwa}: NIEDOSTĘPNY")

                elif "Dodaj do koszyka" in tekst:
                    statusy[nazwa] = True
                    print(f"{nazwa}: DOSTĘPNY")

                else:
                    statusy[nazwa] = None
                    print(f"{nazwa}: NIEZNANY STATUS")

            except PlaywrightTimeoutError:
                statusy[nazwa] = None
                print(f"{nazwa}: TIMEOUT")

            except Exception as e:
                statusy[nazwa] = None
                print(f"{nazwa}: BŁĄD: {e}")

        browser.close()

    return statusy


def main():
    print(f"\n[{datetime.now()}] Rossmann Monitor START")

    poprzednie = wczytaj_status()
    aktualne = sprawdz_produkty()

    for nazwa, status in aktualne.items():

        if status is True:
            if poprzednie.get(nazwa) is not True:
                print(f"NOWA DOSTĘPNOŚĆ: {nazwa}")

                sukces = wyslij_powiadomienie(
                    nazwa,
                    PRODUKTY[nazwa]["url"]
                )

                if sukces:
                    poprzednie[nazwa] = True

        elif status is False:
            poprzednie[nazwa] = False

        # Nieznany status nie zmienia poprzedniego stanu.

    zapisz_status(poprzednie)

    print("Zakończono sprawdzanie.")


if __name__ == "__main__":
    main()
