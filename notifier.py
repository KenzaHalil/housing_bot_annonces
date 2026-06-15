"""
Envoi des notifications pour les nouvelles annonces.

Deux canaux disponibles :
  - TelegramNotifier : envoie un message via l'API Bot Telegram
  - EmailNotifier    : envoie un email via SMTP (Gmail ou autre)

Chaque notifier est désactivé silencieusement si ses identifiants sont vides.
"""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Dict

import requests

LOGGER = logging.getLogger(__name__)


def _format_listing(listing: Dict[str, object]) -> str:
    """Retourne une représentation texte lisible d'une annonce."""
    return (
        f"Titre  : {listing.get('title', '')}\n"
        f"Prix   : {listing.get('price', '')} EUR\n"
        f"Ville  : {listing.get('location', '')}\n"
        f"Score  : {listing.get('score', '')}\n"
        f"Lien   : {listing.get('url', '')}"
    )


class TelegramNotifier:
    """
    Envoie les alertes d'annonces via Telegram Bot API.

    Nécessite TELEGRAM_BOT_TOKEN et TELEGRAM_CHAT_ID dans le fichier .env.
    Si ces variables sont vides, le notifier est désactivé (aucune erreur levée).
    """

    def __init__(self, token: str, chat_id: str, timeout: int = 10) -> None:
        self.token = token
        self.chat_id = chat_id
        self.timeout = timeout

    @property
    def enabled(self) -> bool:
        """True si le token et le chat ID sont configurés."""
        return bool(self.token and self.chat_id)

    def send_listing(self, listing: Dict[str, object]) -> bool:
        """
        Envoie une annonce formatée sur Telegram.

        Args:
            listing: Dictionnaire de l'annonce (title, price, location, url, score).

        Returns:
            True si l'envoi a réussi, False sinon.
        """
        if not self.enabled:
            return False

        url = listing.get("url", "")
        message = (
            "<b>Nouvelle annonce</b>\n"
            f"Titre : {listing.get('title', '')}\n"
            f"Prix  : {listing.get('price', '')} EUR\n"
            f"Ville : {listing.get('location', '')}\n"
            f"Score : {listing.get('score', '')}\n"
            f'<a href="{url}">Voir l\'annonce</a>'
        )

        try:
            resp = requests.post(
                f"https://api.telegram.org/bot{self.token}/sendMessage",
                json={
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            if not resp.json().get("ok"):
                LOGGER.error("Telegram a retourné une erreur : %s", resp.json())
                return False
            return True
        except requests.RequestException as exc:
            LOGGER.exception("Échec de l'envoi Telegram : %s", exc)
            return False


class EmailNotifier:
    """
    Envoie les alertes d'annonces par email via SMTP.

    Compatible avec Gmail (utiliser un mot de passe d'application, pas le mot de passe du compte).
    Si les identifiants SMTP sont vides, le notifier est désactivé silencieusement.
    """

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        username: str,
        password: str,
        recipient_email: str,
        use_tls: bool = True,
        timeout: int = 10,
    ) -> None:
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.recipient_email = recipient_email
        self.use_tls = use_tls
        self.timeout = timeout

    @property
    def enabled(self) -> bool:
        """True si tous les champs SMTP obligatoires sont renseignés."""
        return bool(self.smtp_host and self.username and self.password and self.recipient_email)

    def send_listing(self, listing: Dict[str, object]) -> bool:
        """
        Envoie une annonce par email en texte brut.

        Args:
            listing: Dictionnaire de l'annonce (title, price, location, url, score).

        Returns:
            True si l'envoi a réussi, False sinon.
        """
        if not self.enabled:
            LOGGER.warning("Email non configuré — vérifier SMTP_USERNAME, SMTP_PASSWORD et ALERT_EMAIL_TO dans .env")
            return False

        msg = EmailMessage()
        msg["Subject"] = f"Nouvelle annonce : {listing.get('title', '')}"
        msg["From"] = self.username
        msg["To"] = self.recipient_email
        msg.set_content(f"Une nouvelle annonce correspond à vos critères.\n\n{_format_listing(listing)}\n")

        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=self.timeout) as server:
                if self.use_tls:
                    server.starttls()  # Chiffrement obligatoire pour Gmail
                server.login(self.username, self.password)
                server.send_message(msg)
            return True
        except (smtplib.SMTPException, OSError) as exc:
            LOGGER.exception("Échec de l'envoi email : %s", exc)
            return False
