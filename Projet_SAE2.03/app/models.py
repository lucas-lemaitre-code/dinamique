import pymysql
import os
import time
from pymysql.cursors import DictCursor

def get_db():
    retries = 10
    while retries > 0:
        try:
            connection = pymysql.connect(
                host=os.getenv('DB_HOST', 'db'),
                user=os.getenv('DB_USER'),
                password=os.getenv('DB_PASSWORD'),
                database=os.getenv('DB_NAME'),
                cursorclass=DictCursor
            )
            return connection
        except Exception as e:
            print(f"[*] Attente BDD... ({retries} essais restants) - Erreur: {e}")
            retries -= 1
            time.sleep(3)
    
    raise Exception("Impossible de se connecter après plusieurs tentatives.")

def create_user(username, email, password_hash, role='user'):
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = "INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (username, email, password_hash, role))
            db.commit()
            return True
    finally:
        db.close()

def get_user_by_username(username):
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = "SELECT * FROM users WHERE username = %s"
            cursor.execute(sql, (username,))
            return cursor.fetchone()
    finally:
        db.close()

def get_global_stats():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as count FROM users")
            users_count = cursor.fetchone()['count']
            cursor.execute("SELECT COUNT(*) as count FROM favorites")
            favorites_count = cursor.fetchone()['count']
            return {'users': users_count, 'favorites': favorites_count}
    finally:
        db.close()

def get_all_users_admin():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT id, username, email, role, created_at FROM users ORDER BY created_at DESC")
            return cursor.fetchall()
    finally:
        db.close()

# --- NOUVELLES METHODES POUR CRYPTO ET FAVORIS ---

def get_available_cryptos():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM available_cryptos")
            return cursor.fetchall()
    finally:
        db.close()

def add_available_crypto(symbol, name):
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = "INSERT IGNORE INTO available_cryptos (symbol, name) VALUES (%s, %s)"
            cursor.execute(sql, (symbol, name))
            db.commit()
            return True
    finally:
        db.close()

def remove_available_crypto(symbol):
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = "DELETE FROM available_cryptos WHERE symbol = %s"
            cursor.execute(sql, (symbol,))
            db.commit()
            return True
    finally:
        db.close()

def get_user_favorites(user_id):
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = "SELECT crypto_symbol FROM favorites WHERE user_id = %s"
            cursor.execute(sql, (user_id,))
            rows = cursor.fetchall()
            return [row['crypto_symbol'] for row in rows]
    finally:
        db.close()

def add_favorite(user_id, crypto_symbol):
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = "INSERT IGNORE INTO favorites (user_id, crypto_symbol) VALUES (%s, %s)"
            cursor.execute(sql, (user_id, crypto_symbol))
            db.commit()
            return True
    finally:
        db.close()

def remove_favorite(user_id, crypto_symbol):
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = "DELETE FROM favorites WHERE user_id = %s AND crypto_symbol = %s"
            cursor.execute(sql, (user_id, crypto_symbol))
            db.commit()
            return True
    finally:
        db.close()

def get_all_alerts_targets():
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = '''
            SELECT u.email, f.crypto_symbol 
            FROM favorites f 
            JOIN users u ON f.user_id = u.id
            '''
            cursor.execute(sql)
            return cursor.fetchall()
    finally:
        db.close()
