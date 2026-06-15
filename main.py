"""
Bot de surveillance d'annonces Leboncoin.

Boucle principale :
  Toutes les SCRAPING_INTERVAL_SECONDS secondes :
    1. Scrape les annonces sur Leboncoin
    2. Filtre par prix, ville et mots-clés exclus
    3. Classe les annonces par score (moins cher + mots-clés valorisants = meilleur score)
    4. Pour chaque nouvelle annonce (non vue avant) :
       - L'enregistre en base de données
       - Envoie une notification email (et Telegram si configuré)

Lancement : python main.py
"""

from __future__ import annotations

import logging
import time

import config
from database import ListingDatabase
from filter import filter_listings, rank_listings
from notifier import EmailNotifier, TelegramNotifier
from scraper import scrape_listings


def _configure_logging() -> None:
    """Configure le format et le niveau des logs."""
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _run_cycle(db: ListingDatabase, telegram: TelegramNotifier, email: EmailNotifier) -> int:
    """
    Exécute un cycle complet de surveillance.

    Returns:
        Nombre de nouvelles annonces trouvées et notifiées.
    """
    logger = logging.getLogger(__name__)

    # Étape 1 : récupération des annonces brutes
    raw = scrape_listings()
    logger.info("%d annonce(s) récupérée(s) depuis Leboncoin.", len(raw))

    # Étape 2 : filtrage (prix, ville, mots-clés exclus)
    filtered = filter_listings(raw, config.MAX_PRICE, config.LOCATIONS, config.EXCLUDE_KEYWORDS)

    # Étape 3 : classement par score
    ranked = rank_listings(filtered, config.KEYWORD_BONUS, config.MAX_PRICE)
    logger.info("%d annonce(s) après filtrage.", len(ranked))

    # Étape 4 : notification des nouvelles annonces uniquement
    new_count = 0
    for listing in ranked:
        url = str(listing.get("url", ""))
        if not url or db.exists(url):
            continue  # Déjà connue, on passe

        db.insert(listing)
        telegram_ok = telegram.send_listing(listing)
        email_ok = email.send_listing(listing)
        new_count += 1

        if telegram_ok or email_ok:
            logger.info(
                "Notifié : %s | %s EUR | score=%.0f | telegram=%s | email=%s",
                listing.get("title"), listing.get("price"), listing.get("score", 0),
                telegram_ok, email_ok,
            )
        else:
            logger.warning("Annonce enregistrée mais toutes les notifications ont échoué : %s", url)

    logger.info("Cycle terminé — %d nouvelle(s) annonce(s).", new_count)
    return new_count


def run() -> None:
    """Démarre la boucle de surveillance infinie."""
    logger = logging.getLogger(__name__)

    # Initialisation des composants
    db = ListingDatabase(config.DATABASE_PATH)
    telegram = TelegramNotifier(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)
    email = EmailNotifier(
        smtp_host=config.SMTP_HOST,
        smtp_port=config.SMTP_PORT,
        username=config.SMTP_USERNAME,
        password=config.SMTP_PASSWORD,
        recipient_email=config.ALERT_EMAIL_TO,
        use_tls=config.SMTP_USE_TLS,
    )

    logger.info("Bot démarré — vérification toutes les %ds.", config.SCRAPING_INTERVAL_SECONDS)
    logger.info("Notifications email vers : %s", config.ALERT_EMAIL_TO)

    # Email de test au démarrage pour valider la configuration
    if config.SEND_STARTUP_EMAIL_TEST:
        test = {"title": "[Test] Bot démarré", "price": 0, "location": "Système", "url": "https://example.com", "score": 0}
        if email.send_listing(test):
            logger.info("Email de test envoyé avec succès.")
        else:
            logger.warning("Échec de l'email de test — vérifier la configuration SMTP.")

    # Boucle principale
    while True:
        try:
            _run_cycle(db, telegram, email)
        except Exception:
            # On attrape toutes les erreurs pour que le bot ne s'arrête jamais
            logger.exception("Erreur inattendue pendant le cycle — le bot continue.")
        time.sleep(config.SCRAPING_INTERVAL_SECONDS)


if __name__ == "__main__":
    _configure_logging()
    try:
        run()
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Bot arrêté manuellement (Ctrl+C).")
