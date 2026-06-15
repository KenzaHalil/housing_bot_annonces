"""
Gestion de la base de données SQLite.

Rôle : stocker les annonces déjà vues pour éviter d'envoyer deux fois
la même notification.
"""

import logging
import sqlite3
from typing import Dict

LOGGER = logging.getLogger(__name__)

# Schéma de la table des annonces
_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS listings (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    title    TEXT    NOT NULL,
    price    INTEGER NOT NULL,
    location TEXT    NOT NULL,
    url      TEXT    NOT NULL UNIQUE  -- l'URL est la clé de déduplication
);
"""


class ListingDatabase:
    """Base de données SQLite pour la déduplication des annonces."""

    def __init__(self, db_path: str) -> None:
        """
        Initialise la base de données.

        Args:
            db_path: Chemin vers le fichier SQLite (créé automatiquement s'il n'existe pas).
        """
        self.db_path = db_path
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        """Ouvre une connexion SQLite vers le fichier configuré."""
        return sqlite3.connect(self.db_path)

    def _init_schema(self) -> None:
        """Crée la table des annonces si elle n'existe pas encore."""
        with self._connect() as conn:
            conn.execute(_CREATE_TABLE)
            conn.commit()
        LOGGER.debug("Base de données prête : %s", self.db_path)

    def exists(self, url: str) -> bool:
        """
        Vérifie si une annonce est déjà connue.

        Args:
            url: URL unique de l'annonce.

        Returns:
            True si l'annonce est déjà en base, False sinon.
        """
        row = self._connect().execute(
            "SELECT 1 FROM listings WHERE url = ? LIMIT 1", (url,)
        ).fetchone()
        return row is not None

    def insert(self, listing: Dict[str, object]) -> None:
        """
        Enregistre une nouvelle annonce.

        Si l'URL est déjà présente (insertion concurrente), l'erreur est ignorée.

        Args:
            listing: Dictionnaire avec les clés title, price, location, url.
        """
        with self._connect() as conn:
            try:
                conn.execute(
                    "INSERT INTO listings (title, price, location, url) VALUES (?, ?, ?, ?)",
                    (
                        str(listing["title"]),
                        int(listing["price"]),  # type: ignore[arg-type]
                        str(listing["location"]),
                        str(listing["url"]),
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                # L'URL existe déjà : doublon inoffensif, on ignore.
                LOGGER.debug("Annonce déjà présente, ignorée : %s", listing.get("url"))
