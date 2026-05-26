import os
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler

import models

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev_secret_key_change_me')
bcrypt = Bcrypt(app)

# ════ MAPPING COINGECKO -> BINANCE ════════════════════════════════════════
CG_TO_BINANCE = {
    'bitcoin': 'BTCEUR', 'ethereum': 'ETHEUR', 'solana': 'SOLEUR',
    'ripple': 'XRPEUR', 'cardano': 'ADAEUR', 'polkadot': 'DOTEUR',
    'dogecoin': 'DOGEEUR', 'chainlink': 'LINKEUR', 'litecoin': 'LTCEUR',
    'stellar': 'XLMEUR', 'monero': 'XMRUSDT', 'tron': 'TRXEUR',
    'avalanche-2': 'AVAXEUR', 'matic-network': 'MATICEUR', 'cosmos': 'ATOMEUR'
}

# ════ FONCTIONS D'ALERTE EMAIL ════════════════════════════════════════════
def send_alert_email(sender, password, recipient, crypto, price, change, trend):
    msg = MIMEMultipart()
    msg['From'] = sender
    msg['To'] = recipient
    
    if trend == 'hausse':
        msg['Subject'] = f"Alerte Hausse : {crypto.capitalize()} !"
        body = f"Bonjour,\n\nLe prix du {crypto.capitalize()} est en hausse !\n\nPrix actuel : {price} €\nVariation sur 24h : +{change:.2f}%\n\nCordialement,\nVotre Dashboard Crypto"
    else:
        msg['Subject'] = f"Alerte Baisse : {crypto.capitalize()} !"
        body = f"Bonjour,\n\nLe prix du {crypto.capitalize()} est en baisse !\n\nPrix actuel : {price} €\nVariation sur 24h : {change:.2f}%\n\nCordialement,\nVotre Dashboard Crypto"
        
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender, password)
        text = msg.as_string()
        server.sendmail(sender, recipient, text)
        server.quit()
        print(f"Email envoyé à {recipient} pour {crypto} ({trend})")
    except Exception as e:
        print(f"Erreur envoi email à {recipient}: {e}")

def check_crypto_prices():
    print("[*] Vérification des prix des cryptos pour les alertes...")
    with app.app_context():
        try:
            targets = models.get_all_alerts_targets()
            if not targets:
                return
                
            unique_cryptos = list(set([t['crypto_symbol'] for t in targets]))
            binance_symbols = [CG_TO_BINANCE.get(c) for c in unique_cryptos if CG_TO_BINANCE.get(c)]
            
            if not binance_symbols:
                return

            symbols_json = '["' + '","'.join(binance_symbols) + '"]'
            url = f"https://api.binance.com/api/v3/ticker/24hr?symbols={symbols_json}"
            response = requests.get(url)
            
            if response.status_code != 200:
                print("Erreur API Binance")
                return
                
            data = response.json()
            
            email_user = os.getenv('EMAIL_USER')
            email_pass = os.getenv('EMAIL_PASS')
            
            if not email_user or not email_pass:
                print("Identifiants email non configurés dans .env")
                return

            for crypto in unique_cryptos:
                binance_sym = CG_TO_BINANCE.get(crypto)
                crypto_data = next((item for item in data if item["symbol"] == binance_sym), None)
                
                if crypto_data:
                    price = float(crypto_data['lastPrice'])
                    change_24h = float(crypto_data['priceChangePercent'])
                    
                    if abs(change_24h) >= 0.01:
                        trend = 'hausse' if change_24h > 0 else 'baisse'
                        emails = [t['email'] for t in targets if t['crypto_symbol'] == crypto]
                        for user_email in emails:
                            send_alert_email(email_user, email_pass, user_email, crypto, price, change_24h, trend)
        except Exception as e:
            print(f"Erreur lors de la vérification des prix: {e}")

# Lancement du scheduler (1 fois par heure)
scheduler = BackgroundScheduler()
scheduler.add_job(func=check_crypto_prices, trigger="interval", hours=1)
scheduler.start()


# ════ DÉCORATEURS DE SÉCURITÉ ══════════════════════════════════════════════
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash("Accès réservé aux administrateurs.", "error")
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function


# ════ ROUTES D'AUTHENTIFICATION ══════════════════════════════════════════
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
        
        try:
            models.create_user(username, email, hashed_pw)
            flash("Compte créé avec succès ! Connectez-vous.", "success")
            return redirect(url_for('login'))
        except Exception as e:
            print("Erreur création compte:", e)
            flash(f"Erreur : {str(e)}", "error")
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = models.get_user_by_username(username)
        
        if user and bcrypt.check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('home'))
        else:
            flash("Identifiants incorrects.", "error")
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ════ ROUTES PRINCIPALES (DASHBOARD) ════════════════════════════════════
@app.route('/')
@login_required
def home():
    available_cryptos = models.get_available_cryptos()
    favorites = models.get_user_favorites(session['user_id'])
    
    # Init default cryptos if empty
    if not available_cryptos:
        default_cryptos = [
            ('bitcoin', 'Bitcoin'), ('ethereum', 'Ethereum'), ('solana', 'Solana'),
            ('ripple', 'XRP'), ('cardano', 'Cardano'), ('polkadot', 'Polkadot'),
            ('dogecoin', 'Dogecoin'), ('chainlink', 'Chainlink'), ('litecoin', 'Litecoin'),
            ('stellar', 'Stellar'), ('monero', 'Monero'), ('tron', 'TRON'),
            ('avalanche-2', 'Avalanche'), ('matic-network', 'Polygon'), ('cosmos', 'Cosmos')
        ]
        for sym, name in default_cryptos:
            models.add_available_crypto(sym, name)
        available_cryptos = models.get_available_cryptos()

    return render_template('index.html', cryptos=available_cryptos, favorites=favorites)

@app.route('/api/favorites/toggle', methods=['POST'])
@login_required
def toggle_favorite():
    data = request.get_json()
    symbol = data.get('symbol')
    
    favorites = models.get_user_favorites(session['user_id'])
    if symbol in favorites:
        models.remove_favorite(session['user_id'], symbol)
        status = "removed"
    else:
        models.add_favorite(session['user_id'], symbol)
        status = "added"
        
    return jsonify({"status": status, "symbol": symbol})

# ════ ROUTES ADMINISTRATION ══════════════════════════════════════════════
@app.route('/admin')
@admin_required
def admin_dashboard():
    stats = models.get_global_stats()
    users = models.get_all_users_admin()
    cryptos = models.get_available_cryptos()
    return render_template('admin.html', stats=stats, users=users, cryptos=cryptos)

@app.route('/admin/cryptos/add', methods=['POST'])
@admin_required
def admin_add_crypto():
    symbol = request.form.get('symbol').lower().strip()
    name = request.form.get('name').strip()
    if symbol and name:
        models.add_available_crypto(symbol, name)
        flash(f"Crypto {name} ajoutée avec succès.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/cryptos/remove/<symbol>', methods=['POST'])
@admin_required
def admin_remove_crypto(symbol):
    models.remove_available_crypto(symbol)
    flash(f"Crypto {symbol} retirée.", "success")
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    # Empêche le scheduler de se lancer deux fois en mode debug (à cause du reloader)
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
