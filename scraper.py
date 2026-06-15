"""
Scraper d'annonces Leboncoin.

Leboncoin est une application Next.js : le HTML seul ne contient pas les annonces.
Toutes les données sont intégrées dans un bloc JSON <script id="__NEXT_DATA__">
directement dans la page — c'est ce JSON que l'on extrait.

Fonctionnement :
  1. Télécharge la page de recherche Leboncoin
  2. Extrait le JSON __NEXT_DATA__ qui contient les annonces
  3. Si l'extraction échoue, retourne des annonces fictives (mode test)
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from config import LEBONCOIN_URL, REQUEST_TIMEOUT_SECONDS, USE_MOCK_ON_ERROR, USER_AGENT

LOGGER = logging.getLogger(__name__)

# Catégories Leboncoin considérées comme des logements
_HOUSING_CATEGORIES = {
    "appartements", "appartement",
    "maisons", "maison",
    "colocations", "colocation",
    "studios", "studio",
    "chambres", "chambre",
    "locations", "location",
}

# En-têtes HTTP pour imiter un navigateur réel et éviter les blocages
_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "fr-FR,fr;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
}


def _extract_listings(html: str, base_url: str) -> List[Dict[str, Any]]:
    """
    Extrait les annonces depuis le JSON __NEXT_DATA__ intégré dans la page.

    Next.js intègre toutes les données de la page dans une balise :
    <script id="__NEXT_DATA__" type="application/json">{ ... }</script>

    Les annonces se trouvent à : props → pageProps → searchData → ads

    Args:
        html:     Contenu HTML brut de la page Leboncoin.
        base_url: URL de base pour construire les URLs absolues.

    Returns:
        Liste d'annonces avec les clés : title, price, location, url.
        Liste vide si le JSON est absent ou mal structuré.
    """
    # Recherche la balise script contenant les données Next.js
    soup = BeautifulSoup(html, "html.parser")
    tag = soup.find("script", id="__NEXT_DATA__")
    if tag is None:
        LOGGER.warning("Balise __NEXT_DATA__ introuvable — la structure de la page a peut-être changé.")
        return []

    try:
        data = json.loads(tag.string or "")
        ads = data["props"]["pageProps"]["searchData"]["ads"]
    except (json.JSONDecodeError, KeyError, TypeError):
        LOGGER.warning("Impossible de lire les annonces dans __NEXT_DATA__.")
        return []

    listings = []
    for ad in ads:
        if not isinstance(ad, dict):
            continue

        # Filtre par catégorie pour ne garder que les logements
        category = str(ad.get("category_name", "")).strip().lower()
        if category and category not in _HOUSING_CATEGORIES:
            continue

        title = str(ad.get("subject", "")).strip()
        if not title:
            continue

        # Le prix est fourni sous forme de liste [450] ou d'entier
        price_raw = ad.get("price", [])
        if isinstance(price_raw, list) and price_raw:
            price = int(price_raw[0])
        elif isinstance(price_raw, (int, float)):
            price = int(price_raw)
        else:
            continue  # Prix absent ou non parseable

        city = str((ad.get("location") or {}).get("city", "")).strip()

        # Leboncoin fournit parfois l'URL directement, sinon on la reconstruit
        url = str(ad.get("url", "")).strip()
        if not url:
            list_id = ad.get("list_id", "")
            url = urljoin(base_url, f"/ad/locations/{list_id}") if list_id else ""
        if not url:
            continue

        listings.append({"title": title, "price": price, "location": city, "url": url})

    return listings


def get_mock_listings() -> List[Dict[str, Any]]:
    """
    Retourne des annonces fictives pour tester le bot sans connexion.

    Utilisé automatiquement quand USE_MOCK_ON_ERROR = True et que le scraping échoue.
    """
    return [
        {
            "title": "Studio meuble proche RER A Nanterre",
            "price": 480,
            "location": "Nanterre",
            "url": "https://www.leboncoin.fr/ad/locations/1234567890",
        },
        {
            "title": "Chambre etudiante Courbevoie centre",
            "price": 530,
            "location": "Courbevoie",
            "url": "https://www.leboncoin.fr/ad/locations/2234567890",
        },
        {
            "title": "Studio lumineux Rueil-Malmaison",
            "price": 495,
            "location": "Rueil-Malmaison",
            "url": "https://www.leboncoin.fr/ad/locations/3234567890",
        },
    ]


def scrape_listings(url: str = LEBONCOIN_URL) -> List[Dict[str, Any]]:
    """
    Télécharge et parse les annonces depuis Leboncoin.

    Args:
        url: URL de recherche Leboncoin (défaut : celle configurée dans config.py).

    Returns:
        Liste d'annonces (title, price, location, url), ou annonces fictives en cas d'échec.
    """
    try:
        response = requests.get(url, headers=_HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:
        LOGGER.exception("Erreur réseau lors du scraping : %s", exc)
        if USE_MOCK_ON_ERROR:
            LOGGER.warning("Utilisation des annonces fictives suite à l'erreur réseau.")
            return get_mock_listings()
        return []

    listings = _extract_listings(response.text, url)

    if listings:
        LOGGER.info("%d annonce(s) extraites depuis __NEXT_DATA__.", len(listings))
        return listings

    # Aucune annonce trouvée : fallback sur les données fictives si activé
    if USE_MOCK_ON_ERROR:
        LOGGER.warning("Aucune annonce extraite. Utilisation des annonces fictives.")
        return get_mock_listings()

    return []
