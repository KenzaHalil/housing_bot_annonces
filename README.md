# 🏠 Bot de surveillance d'annonces Leboncoin

Un bot Python qui surveille Leboncoin en temps réel et t'envoie une alerte email dès qu'une nouvelle annonce correspond à tes critères.

Idéal pour la recherche de logement étudiant — reçois les annonces avant tout le monde.

---

## Ce que fait le bot

- Vérifie Leboncoin toutes les 60 secondes
- Filtre les annonces par **prix maximum** et **villes**
- Exclut automatiquement les parkings, caves et annonces "je cherche"
- Classe les résultats par score (moins cher + mots-clés utiles = meilleur score)
- Envoie un **email** dès qu'une nouvelle annonce apparaît
- Ne t'envoie jamais deux fois la même annonce

---

## Prérequis

- Python 3.10 ou plus récent → [télécharger](https://www.python.org/downloads/)
- Un compte Gmail

---

## Installation

### 1. Récupérer le projet

```bash
git clone https://github.com/TON_USERNAME/bot-annonces.git
cd bot-annonces
```

### 2. Créer un environnement virtuel et installer les dépendances

```bash
python -m venv .venv

# Windows
.\.venv\Scripts\activate

# Mac / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configurer le bot

Copier le fichier d'exemple et le remplir :

```bash
cp .env.example .env
```

Ouvrir `.env` et remplir les champs :

```
SMTP_USERNAME=ton.adresse@gmail.com
SMTP_PASSWORD=xxxx xxxx xxxx xxxx   ← mot de passe d'application Gmail
ALERT_EMAIL_TO=email.qui.recoit@gmail.com
```

> **Comment obtenir un mot de passe d'application Gmail :**
> 1. Aller sur [myaccount.google.com/security](https://myaccount.google.com/security)
> 2. Activer la validation en deux étapes
> 3. Aller sur [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
> 4. Créer un mot de passe → copier les 16 caractères générés

### 4. Adapter les critères de recherche

Ouvrir `config.py` et modifier selon tes besoins :

```python
MAX_PRICE = 500          # prix maximum en euros
LOCATIONS = ["nanterre", "courbevoie", "rueil", "puteaux"]  # villes acceptées
SCRAPING_INTERVAL_SECONDS = 60   # fréquence de vérification
```

Pour changer la zone de recherche, modifier l'URL dans `config.py` :

```python
LEBONCOIN_URL = "https://www.leboncoin.fr/recherche?category=10&real_estate_type=1,2&locations=..."
```

> Astuce : faire la recherche manuellement sur Leboncoin, puis copier l'URL de la page de résultats.

---

## Lancement

```bash
.\.venv\Scripts\python.exe main.py   # Windows
python main.py                        # Mac / Linux
```

Au démarrage, un email de test est envoyé pour confirmer que la configuration fonctionne.

---

## Structure du projet

```
bot-annonces/
├── main.py          # Boucle principale
├── scraper.py       # Récupère les annonces sur Leboncoin
├── filter.py        # Filtre et classe les annonces
├── database.py      # Stocke les annonces déjà vues (SQLite)
├── notifier.py      # Envoie les alertes email / Telegram
├── config.py        # Tous les paramètres
├── .env.example     # Modèle de configuration (à copier en .env)
└── requirements.txt # Dépendances Python
```

---

## Ajouter Telegram (optionnel)

Si tu veux recevoir les alertes sur Telegram en plus de l'email :

1. Créer un bot via [@BotFather](https://t.me/BotFather) sur Telegram → récupérer le token
2. Obtenir ton Chat ID via [@userinfobot](https://t.me/userinfobot)
3. Ajouter dans `.env` :

```
TELEGRAM_BOT_TOKEN=123456789:AAFxxxxxx
TELEGRAM_CHAT_ID=123456789
```

---

## Contribuer

Les pull requests sont les bienvenues ! Idées d'améliorations :
- Ajouter d'autres sites (SeLoger, PAP, Leboncoin colocations...)
- Interface web pour configurer les critères sans toucher au code
- Notification WhatsApp

---

## Auteur

Projet réalisé par une étudiante en informatique en alternance.
