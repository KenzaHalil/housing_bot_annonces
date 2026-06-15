"""
Filtrage et classement des annonces.

Pipeline :
  1. filter_listings() — garde uniquement les annonces dans le budget et la zone
  2. rank_listings()   — trie du meilleur au moins bon selon un score
"""

import re
import unicodedata
from typing import Any, Dict, List


def _normalize(text: str) -> str:
    """
    Normalise un texte pour une comparaison robuste.

    Supprime les accents, met en minuscules et compresse les espaces.
    Exemple : "Île-de-France" → "ile-de-france"
    """
    text = text.strip().lower()
    # Décompose les caractères accentués puis retire les diacritiques
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text)


def _parse_price(value: Any) -> int | None:
    """
    Convertit n'importe quelle représentation de prix en entier.

    Accepte : 450, 450.0, "450 €", "1 200 €"
    Retourne None si le prix est absent ou invalide.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value) if value >= 0 else None

    # Extrait tous les groupes de chiffres et les concatène ("1 200" → 1200)
    digits = re.findall(r"\d+", str(value))
    return int("".join(digits)) if digits else None


def filter_listings(
    listings: List[Dict[str, Any]],
    max_price: int,
    allowed_locations: List[str],
    exclude_keywords: List[str] | None = None,
) -> List[Dict[str, Any]]:
    """
    Filtre les annonces selon le budget, la zone et les mots-clés exclus.

    Args:
        listings:          Liste brute d'annonces issues du scraper.
        max_price:         Prix maximum accepté (en euros, inclus).
        allowed_locations: Fragments de villes acceptées (ex. ["nanterre", "rueil"]).
        exclude_keywords:  Mots-clés à rejeter dans le titre (ex. ["parking", "cave"]).

    Returns:
        Liste filtrée avec les clés propres : title, price, location, url.
    """
    result = []

    for listing in listings:
        price = _parse_price(listing.get("price"))
        title = str(listing.get("title", "")).strip()
        location = str(listing.get("location", "")).strip()
        url = str(listing.get("url", "")).strip()

        # Rejette si prix manquant, trop élevé, ou champs obligatoires vides
        if not price or price > max_price or not title or not url:
            continue

        # Rejette si la ville n'est pas dans la zone cible
        if not any(_normalize(loc) in _normalize(location) for loc in allowed_locations):
            continue

        # Rejette les annonces indésirables (parking, cave, demandes...)
        if exclude_keywords:
            title_norm = _normalize(title)
            if any(_normalize(kw) in title_norm for kw in exclude_keywords):
                continue

        result.append({"title": title, "price": price, "location": location, "url": url})

    return result


def rank_listings(
    listings: List[Dict[str, Any]],
    keyword_bonus: Dict[str, int],
    max_price: int,
) -> List[Dict[str, Any]]:
    """
    Attribue un score à chaque annonce et trie du meilleur au moins bon.

    Formule : score = (max_price - price) + bonus_mots_clés
    → Plus l'annonce est bon marché et contient des mots valorisants, plus le score est élevé.

    Args:
        listings:      Annonces filtrées.
        keyword_bonus: Mots-clés et leurs points bonus (ex. {"meuble": 20}).
        max_price:     Prix de référence pour le calcul du score de prix.

    Returns:
        Liste triée par score décroissant, avec le champ "score" ajouté.
    """
    def score(listing: Dict[str, Any]) -> float:
        price = _parse_price(listing.get("price")) or max_price
        base = max(0, max_price - price)  # score de prix : plus c'est moins cher, mieux c'est

        # Ajoute les points bonus si les mots-clés sont dans le titre ou la ville
        haystack = _normalize(f"{listing.get('title', '')} {listing.get('location', '')}")
        bonus = sum(pts for kw, pts in keyword_bonus.items() if _normalize(kw) in haystack)

        return float(base + bonus)

    ranked = [{**listing, "score": score(listing)} for listing in listings]
    return sorted(ranked, key=lambda x: x["score"], reverse=True)
