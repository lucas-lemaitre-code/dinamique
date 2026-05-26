# 📖 Documentation Complète — Dashboard Crypto Flask

### Le guide exhaustif du projet de Dashboard Cryptomonnaie

> **Mode d'emploi :** Ce document explique en détail l'architecture, la base de données, la logique backend et frontend du projet de Dashboard Crypto. Il fait suite au projet Flask initial et explique toutes les nouvelles fonctionnalités implémentées (API, Graphiques, Thème sombre, Alertes Email).

---

## 🗺️ Vue d'ensemble : Le Système Complet

```
┌─────────────────────────────────────────────────────────────────┐
│                     TON NAVIGATEUR WEB                          │
│   (Thème Dark/Fuchsia/Pink, Graphiques Chart.js interactifs)    │
└─────────────────────┬───────────────────────────────────────────┘
                      │  Requête HTTP (GET/POST) ou JS Fetch
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│               CONTENEUR DOCKER "app" (Flask)                    │
│                                                                 │
│  ┌───────────────┐     ┌───────────────┐    ┌────────────────┐  │
│  │   app.py      │ ◄─► │  models.py    │    │  Scheduler     │  │
│  │ (Routes, API) │     │ (Requêtes BDD)│    │ (Emails Auto)  │  │
│  └──────┬────────┘     └───────┬───────┘    └────────┬───────┘  │
│         │                      │                     │          │
│         ▼                      ▼                     │          │
│ ┌───────────────┐      ┌───────────────┐             │          │
│ │ API CoinGecko │      │ Base MySQL    │             ▼          │
│ │ (Prix, Stats) │      │ (Users, Favs) │       Serveur SMTP     │
│ └───────────────┘      └───────────────┘       (Alertes Email)  │
└─────────────────────────────────────────────────────────────────┘
```

**Nouvelles Fonctionnalités Clés :**
1. **Design UI/UX Premium :** Thème sombre avec des touches de Fuchsia, Rose et Violet (Tailwind CSS).
2. **Dashboard Interactif :** Liste déroulante dynamique pour choisir parmi 15 cryptos, affichage du prix en temps réel, évolution sur 24h et graphique sur 7 jours avec `Chart.js`.
3. **Système de Favoris (Alertes) :** Possibilité de cliquer sur une étoile pour s'abonner à une crypto.
4. **Tâche de Fond (Scheduler) :** Vérification automatique toutes les heures des prix. Si une crypto en favori augmente, un email est envoyé à l'utilisateur.

---

## 🗃️ ÉTAPE 1 — La Base de Données (`db/init.sql`)

### C'est quoi ?
Pour supporter les nouvelles fonctionnalités, la base de données a été enrichie avec deux nouvelles tables : `available_cryptos` (la liste des cryptos supportées) et `favorites` (les cryptos suivies par chaque utilisateur).

```sql
-- TABLE : Liste des cryptomonnaies disponibles dans le menu déroulant
CREATE TABLE IF NOT EXISTS available_cryptos (
    symbol VARCHAR(50) PRIMARY KEY,
    -- Le symbole (ex: 'bitcoin', 'ethereum') sert de clé primaire unique.
    name VARCHAR(100) NOT NULL
    -- Le nom complet pour l'affichage (ex: 'Bitcoin').
);

-- TABLE : Les alertes/favoris des utilisateurs
CREATE TABLE IF NOT EXISTS favorites (
    user_id INT,
    -- L'ID de l'utilisateur qui suit cette crypto.
    crypto_symbol VARCHAR(50),
    -- Le symbole de la crypto suivie.
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, crypto_symbol),
    -- Clé primaire composée : un utilisateur ne peut suivre une crypto qu'une seule fois.
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    -- Si l'utilisateur est supprimé, ses favoris le sont aussi.
    FOREIGN KEY (crypto_symbol) REFERENCES available_cryptos(symbol) ON DELETE CASCADE
);
```

---

## 🔌 ÉTAPE 2 — Le Modèle de Données (`app/models.py`)

### C'est quoi ?
Le fichier `models.py` contient désormais les requêtes SQL permettant d'interagir avec les cryptos et les favoris.

```python
def get_available_cryptos():
    # ... connexion DB ...
    cursor.execute("SELECT * FROM available_cryptos")
    return cursor.fetchall()
    # Récupère toute la liste pour alimenter le menu déroulant HTML

def add_favorite(user_id, crypto_symbol):
    # ...
    sql = "INSERT IGNORE INTO favorites (user_id, crypto_symbol) VALUES (%s, %s)"
    cursor.execute(sql, (user_id, crypto_symbol))
    # INSERT IGNORE permet d'éviter une erreur si le favori existe déjà.

def get_all_alerts_targets():
    # ...
    sql = '''
    SELECT u.email, f.crypto_symbol 
    FROM favorites f 
    JOIN users u ON f.user_id = u.id
    '''
    # C'est une JOINTURE (JOIN) : on récupère l'email de l'utilisateur 
    # et le symbole de la crypto qu'il surveille.
    # Cette fonction est cruciale pour le système d'envoi d'emails.
```

---

## ⚙️ ÉTAPE 3 — Le Cerveau & Le Scheduler (`app/app.py`)

### C'est quoi ?
`app.py` ne gère plus seulement des requêtes HTTP, il lance aussi une **tâche de fond** (Background Task) qui tourne en continu pour envoyer des emails. De plus, il intègre l'API CoinGecko pour obtenir les vrais prix des cryptos.

### L'Alerte Email (APScheduler + SMTP)

```python
from apscheduler.schedulers.background import BackgroundScheduler
import smtplib
from email.mime.text import MIMEText

def send_alert_email(sender, password, recipient, crypto, price, change):
    # Prépare l'email (Sujet, Corps, Destinataire)
    msg = MIMEMultipart()
    # ... configuration du message ...
    
    # Connexion au serveur SMTP de Google (Gmail)
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls() # Sécurise la connexion
    server.login(sender, password) # S'authentifie avec les secrets du .env
    server.sendmail(sender, recipient, text) # Envoie l'email
    server.quit()

def check_crypto_prices():
    # Cette fonction est appelée toutes les heures
    targets = models.get_all_alerts_targets() # Qui surveille quoi ?
    
    # Récupère les prix actuels depuis l'API CoinGecko
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={cryptos}&vs_currencies=usd&include_1h_change=true"
    response = requests.get(url)
    data = response.json()
    
    # Vérifie si le changement sur 1h est positif
    if change_1h > 0:
        send_alert_email(...) # Envoie l'alerte !

# Démarrage du Scheduler
scheduler = BackgroundScheduler()
scheduler.add_job(func=check_crypto_prices, trigger="interval", hours=1)
# Lance `check_crypto_prices` automatiquement toutes les heures, en arrière-plan.
scheduler.start()
```

### Route API pour les Favoris

```python
@app.route('/api/favorites/toggle', methods=['POST'])
@login_required
def toggle_favorite():
    # Cette route est appelée en JavaScript (AJAX) depuis le navigateur
    # sans recharger la page complète !
    data = request.get_json()
    symbol = data.get('symbol')
    
    # Logique de bascule (Toggle) : si présent, on supprime. Sinon on ajoute.
    if symbol in favorites:
        models.remove_favorite(session['user_id'], symbol)
        status = "removed"
    else:
        models.add_favorite(session['user_id'], symbol)
        status = "added"
        
    return jsonify({"status": status, "symbol": symbol})
    # Renvoie une réponse JSON (pas de template HTML) lue par le JavaScript frontend.
```

---

## 🎨 ÉTAPE 4 — L'Interface Moderne (`app/templates/index.html`)

### C'est quoi ?
Le frontend utilise **Tailwind CSS** pour un design futuriste (Dark Mode) et **Chart.js** pour afficher un graphique de l'évolution du prix sur les 7 derniers jours. Le tout est dynamisé avec du **JavaScript vanilla** (fetch).

### Le Graphique Dynamique (Chart.js + API CoinGecko)

Plutôt que de faire faire le travail à Flask (ce qui surchargerait le serveur), c'est le **navigateur de l'utilisateur** qui appelle directement l'API CoinGecko via JavaScript et dessine le graphique.

```javascript
// Fonction appelée quand on change de crypto dans la liste déroulante
function loadCryptoData(symbol, name) {
    // 1. Récupère le prix actuel
    fetch(`https://api.coingecko.com/api/v3/simple/price?ids=${symbol}&vs_currencies=usd&include_24hr_change=true`)
        .then(res => res.json())
        .then(data => {
            // Met à jour l'affichage HTML du prix et du % (Vert/Rouge)
        });

    // 2. Récupère l'historique sur 7 jours pour le graphique
    fetch(`https://api.coingecko.com/api/v3/coins/${symbol}/market_chart?vs_currency=usd&days=7`)
        .then(res => res.json())
        .then(data => {
            // Prépare les données pour Chart.js (Dates en X, Prix en Y)
            const isPositive = dataPoints[fin] >= dataPoints[debut];
            const lineColor = isPositive ? '#d946ef' : '#f43f5e'; // Fuchsia si hausse, Rose/Rouge si baisse
            
            // Dessine le graphique Canvas
            currentChart = new Chart(ctx, {
                type: 'line',
                data: { ... },
                options: { responsive: true }
            });
        });
}
```

### Le Design Tailwind CSS

Quelques classes clés utilisées pour le design Premium :
- `bg-black text-white` : Mode sombre intégral.
- `bg-clip-text text-transparent bg-gradient-to-r from-fuchsia-400 to-purple-600` : Texte avec un dégradé de couleur (Fuchsia vers Violet).
- `shadow-[0_0_20px_rgba(255,255,255,0.05)]` : Ombre portée subtile avec une couleur hexadécimale personnalisée.
- `animate-pulse` : Fait clignoter doucement les badges de favoris en attente de chargement.
- `backdrop-blur` / `bg-fuchsia-500/20` : Effet "Glassmorphism" (fond semi-transparent avec flou) pour les éléments superposés.

### La Gestion des Favoris en JavaScript (AJAX)

```javascript
function toggleFavorite() {
    const symbol = cryptoSelect.value;
    
    // Fait une requête POST silencieuse vers notre serveur Flask
    fetch('/api/favorites/toggle', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ symbol: symbol })
    })
    .then(response => response.json())
    .then(data => {
        // Change la couleur de l'étoile selon le statut retourné par Flask
        if(data.status === 'added') {
            favoriteBtn.classList.add('favorited'); // L'étoile devient fuchsia brillante
        } else {
            favoriteBtn.classList.remove('favorited'); // L'étoile redevient grise
        }
    });
}
```

---

## 🚀 Lancement et Test des Mails

Pour que l'envoi d'emails fonctionne, vous devez :
1. Avoir un compte Gmail.
2. Créer un **Mot de passe d'application** dans les paramètres de sécurité de votre compte Google (l'authentification à 2 facteurs doit être activée).
3. Ajouter ces informations dans votre fichier `.env` :

```env
EMAIL_USER=votre.email@gmail.com
EMAIL_PASS=votre_mot_de_passe_d_application_sans_espaces
```

Le serveur Flask (`app.py`) utilisera automatiquement ces variables pour se connecter au serveur SMTP de Google lors des vérifications horaires.
