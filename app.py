from flask import Flask, request, jsonify, g, render_template
import sqlite3
import os
import random

app = Flask(__name__)
DATABASE = 'dice_game.db'

# Инициализация базы данных
def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                balance INTEGER DEFAULT 1000,
                total_rolls INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0
            )
        ''')
        db.commit()

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    if hasattr(g, 'db'):
        g.db.close()

# Главная страница
@app.route('/')
def index():
    return render_template('index.html')

# API endpoints
@app.route('/api/user/<int:user_id>', methods=['GET'])
def get_user(user_id):
    db = get_db()
    user = db.execute(
        'SELECT * FROM users WHERE user_id = ?', (user_id,)
    ).fetchone()
    
    if user:
        return jsonify(dict(user))
    else:
        return jsonify({'error': 'User not found'}), 404

@app.route('/api/user/<int:user_id>', methods=['POST'])
def create_user(user_id):
    data = request.json
    db = get_db()
    
    try:
        db.execute('''
            INSERT OR IGNORE INTO users 
            (user_id, username, first_name, balance) 
            VALUES (?, ?, ?, ?)
        ''', (user_id, data.get('username'), data.get('first_name'), 1000))
        db.commit()
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/game/roll', methods=['POST'])
def roll_dice():
    data = request.json
    user_id = data.get('user_id')
    bet_type = data.get('bet_type')
    bet_amount = data.get('bet_amount')
    
    db = get_db()
    
    # Получаем пользователя
    user = db.execute(
        'SELECT * FROM users WHERE user_id = ?', (user_id,)
    ).fetchone()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Проверяем баланс
    if user['balance'] < bet_amount:
        return jsonify({'error': 'Недостаточно средств'}), 400
    
    # Генерируем результат броска
    dice_result = random.randint(1, 6)
    
    # Проверяем выигрыш
    win = False
    multiplier = 2
    
    if bet_type == 'even' and dice_result % 2 == 0:  # Четное
        win = True
    elif bet_type == 'odd' and dice_result % 2 == 1:  # Нечетное
        win = True
    elif bet_type == 'low' and dice_result <= 3:  # Меньше (1-3)
        win = True
    elif bet_type == 'high' and dice_result >= 4:  # Больше (4-6)
        win = True
    
    # Обновляем баланс и статистику
    new_balance = user['balance']
    win_amount = 0
    
    if win:
        win_amount = bet_amount * multiplier
        new_balance += win_amount
        db.execute(
            'UPDATE users SET balance = ?, wins = wins + 1, total_rolls = total_rolls + 1 WHERE user_id = ?',
            (new_balance, user_id)
        )
    else:
        new_balance -= bet_amount
        db.execute(
            'UPDATE users SET balance = ?, total_rolls = total_rolls + 1 WHERE user_id = ?',
            (new_balance, user_id)
        )
    
    db.commit()
    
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
