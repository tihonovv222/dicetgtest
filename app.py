from flask import Flask, request, jsonify, render_template
import sqlite3
import random
import os

app = Flask(__name__)
DATABASE = 'dice_game.db'

def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            balance INTEGER DEFAULT 1000,
            total_rolls INTEGER DEFAULT 0,
            wins INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/user/<int:user_id>', methods=['GET'])
def get_user(user_id):
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM users WHERE user_id = ?', (user_id,)
    ).fetchone()
    conn.close()
    
    if user:
        return jsonify(dict(user))
    else:
        return jsonify({'error': 'User not found'}), 404

@app.route('/api/user/<int:user_id>', methods=['POST'])
def create_user(user_id):
    data = request.json
    conn = get_db_connection()
    
    try:
        conn.execute('''
            INSERT OR IGNORE INTO users 
            (user_id, username, first_name, balance) 
            VALUES (?, ?, ?, ?)
        ''', (user_id, data.get('username', 'user'), data.get('first_name', 'Player'), 1000))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success'})
    except Exception as e:
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/api/game/roll', methods=['POST'])
def roll_dice():
    data = request.json
    user_id = data.get('user_id', 1)  # По умолчанию user_id = 1
    bet_type = data.get('bet_type', 'even')
    bet_amount = data.get('bet_amount', 100)
    
    conn = get_db_connection()
    
    # Получаем или создаем пользователя
    user = conn.execute(
        'SELECT * FROM users WHERE user_id = ?', (user_id,)
    ).fetchone()
    
    if not user:
        # Создаем пользователя если не существует
        conn.execute('''
            INSERT INTO users (user_id, username, first_name, balance)
            VALUES (?, ?, ?, ?)
        ''', (user_id, 'user', 'Player', 1000))
        conn.commit()
        user = conn.execute(
            'SELECT * FROM users WHERE user_id = ?', (user_id,)
        ).fetchone()
    
    # Проверяем баланс
    if user['balance'] < bet_amount:
        conn.close()
        return jsonify({'error': 'Недостаточно средств'}), 400
    
    # Генерируем результат броска
    dice_result = random.randint(1, 6)
    
    # Проверяем выигрыш
    win = False
    multiplier = 2
    
    if bet_type == 'even' and dice_result % 2 == 0:
        win = True
    elif bet_type == 'odd' and dice_result % 2 == 1:
        win = True
    elif bet_type == 'low' and dice_result <= 3:
        win = True
    elif bet_type == 'high' and dice_result >= 4:
        win = True
    
    # Обновляем баланс и статистику
    new_balance = user['balance']
    win_amount = 0
    
    if win:
        win_amount = bet_amount * multiplier
        new_balance += win_amount
        conn.execute(
            'UPDATE users SET balance = ?, wins = wins + 1, total_rolls = total_rolls + 1 WHERE user_id = ?',
            (new_balance, user_id)
        )
    else:
        new_balance -= bet_amount
        conn.execute(
            'UPDATE users SET balance = ?, total_rolls = total_rolls + 1 WHERE user_id = ?',
            (new_balance, user_id)
        )
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'dice_result': dice_result,
        'win': win,
        'win_amount': win_amount,
        'new_balance': new_balance,
        'bet_type': bet_type,
        'bet_amount': bet_amount
    })

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
