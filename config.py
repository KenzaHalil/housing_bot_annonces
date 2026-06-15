"""
Configuration du bot de surveillance d'annonces Leboncoin.

Toutes les valeurs sensibles (mot de passe, tokens) sont lues depuis le fichier .env.
Copier .env.example en .env et remplir les champs avant de lancer le bot.
"""

import os

# Charge les variables du fichier .env si python-dotenv est installé
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ── Scraping ──────────────────────────────────────────────────────────────────

# URL de recherche Leboncoin : locations (cat. 10), appartements et maisons (type 1 et 2)
LEBONCOIN_URL = (
    "https://www.leboncoin.fr/recherche?category=10"
    "&real_estate_type=1,2"
    "&locations=Nanterre_92000__48.8924_2.2067_6000"
)

REQUEST_TIMEOUT_SECONDS = 15

# En-tête User-Agent pour imiter un navigateur Chrome standard
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# Si True, retourne des annonces fictives quand le scraping échoue (utile pour tester)
USE_MOCK_ON_ERROR = True

# ── Filtres ───────────────────────────────────────────────────────────────────

# Prix maximum accepté (en euros)
MAX_PRICE = 500

# Villes acceptées (comparaison insensible à la casse et aux accents)
LOCATIONS = ["nanterre", "la defense", "courbevoie", "rueil", "puteaux"]

# Annonces rejetées si leur titre contient l'un de ces mots
EXCLUDE_KEYWORDS = [
    "parking", "box", "garage", "stationnement", "place de parking",
    "cave", "cellier",
    "je cherche", "recherche logement", "recherche chambre", "recherche studio",
]

# ── Classement ────────────────────────────────────────────────────────────────

# Points bonus ajoutés au score d'une annonce si son titre contient ces mots-clés
KEYWORD_BONUS = {
    "meuble": 20,
    "proche rer": 15,
}

# ── Intervalle de surveillance ────────────────────────────────────────────────

# Délai entre deux vérifications (en secondes)
SCRAPING_INTERVAL_SECONDS = 60

# ── Base de données ───────────────────────────────────────────────────────────

DATABASE_PATH = "listings.db"

# ── Notifications Telegram ────────────────────────────────────────────────────

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# ── Notifications Email ───────────────────────────────────────────────────────

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes"}

# Adresse qui recevra les alertes
ALERT_EMAIL_TO = os.getenv("ALERT_EMAIL_TO", "")

# Si True, envoie un email de test au démarrage pour vérifier la configuration
SEND_STARTUP_EMAIL_TEST = os.getenv("SEND_STARTUP_EMAIL_TEST", "true").strip().lower() in {"1", "true", "yes"}

# ── Logs ──────────────────────────────────────────────────────────────────────

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
