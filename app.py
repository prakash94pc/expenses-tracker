from flask import Flask, render_template, request, jsonify
from flask_mysqldb import MySQL
from datetime import datetime, timedelta
import os
import json

app = Flask(__name__)

# MySQL Configuration
app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'db')
app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'user')
app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', 'password')
app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', 'expense_db')
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)

# Initialize Database
def init_database():
    cur = mysql.connection.cursor()
    
    # Expenses table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INT AUTO_INCREMENT PRIMARY KEY,
            amount DECIMAL(10,2) NOT NULL,
            category VARCHAR(50) NOT NULL,
            description TEXT,
            expense_date DATE NOT NULL,
            payment_method VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Budget table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS budget (
            id INT AUTO_INCREMENT PRIMARY KEY,
            monthly_budget DECIMAL(10,2) DEFAULT 0,
            month_year DATE,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert default budget if not exists
    cur.execute("SELECT COUNT(*) as count FROM budget")
    count = cur.fetchone()
    if count['count'] == 0:
        current_month = datetime.now().replace(day=1)
        cur.execute(
            "INSERT INTO budget (monthly_budget, month_year) VALUES (%s, %s)",
            (50000, current_month)
        )
    
    mysql.connection.commit()
    cur.close()

@app.route('/')
def index():
    return render_template('index.html')

# API: Get all expenses
@app.route('/api/expenses', methods=['GET'])
def get_expenses():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM expenses ORDER BY expense_date DESC")
    expenses = cur.fetchall()
    cur.close()
    
    # Convert date objects to string
    for expense in expenses:
        expense['expense_date'] = str(expense['expense_date'])
        expense['amount'] = float(expense['amount'])
    
    return jsonify(expenses)

# API: Add expense
@app.route('/api/expenses', methods=['POST'])
def add_expense():
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO expenses (amount, category, description, expense_date, payment_method) VALUES (%s, %s, %s, %s, %s)",
        (data['amount'], data['category'], data['description'], data['expense_date'], data['payment_method'])
    )
    mysql.connection.commit()
    cur.close()
    return jsonify({"message": "Expense added successfully"}), 201

# API: Update expense
@app.route('/api/expenses/<int:id>', methods=['PUT'])
def update_expense(id):
    data = request.json
    cur = mysql.connection.cursor()
    cur.execute(
        "UPDATE expenses SET amount=%s, category=%s, description=%s, expense_date=%s, payment_method=%s WHERE id=%s",
        (data['amount'], data['category'], data['description'], data['expense_date'], data['payment_method'], id)
    )
    mysql.connection.commit()
    cur.close()
    return jsonify({"message": "Expense updated successfully"})

# API: Delete expense
@app.route('/api/expenses/<int:id>', methods=['DELETE'])
def delete_expense(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM expenses WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    return jsonify({"message": "Expense deleted successfully"})

# API: Get statistics
@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    cur = mysql.connection.cursor()
    
    # Current month expenses
    current_month = datetime.now().replace(day=1).strftime('%Y-%m-%d')
    cur.execute("SELECT SUM(amount) as total FROM expenses WHERE expense_date >= %s", (current_month,))
    result = cur.fetchone()
    total_expenses = float(result['total']) if result['total'] else 0
    
    # Get monthly budget
    cur.execute("SELECT monthly_budget FROM budget ORDER BY id DESC LIMIT 1")
    budget_result = cur.fetchone()
    monthly_budget = float(budget_result['monthly_budget']) if budget_result else 50000
    
    # Category wise expenses
    cur.execute("""
        SELECT category, SUM(amount) as total 
        FROM expenses 
        WHERE expense_date >= %s 
        GROUP BY category
    """, (current_month,))
    categories = cur.fetchall()
    
    # Last 7 days expenses
    last_7_days = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    cur.execute("""
        SELECT DATE(expense_date) as date, SUM(amount) as total 
        FROM expenses 
        WHERE expense_date >= %s 
        GROUP BY DATE(expense_date)
        ORDER BY date
    """, (last_7_days,))
    daily = cur.fetchall()
    
    cur.close()
    
    return jsonify({
        'total_expenses': total_expenses,
        'monthly_budget': monthly_budget,
        'remaining': monthly_budget - total_expenses,
        'categories': categories,
        'daily_expenses': daily
    })

# API: Update budget
@app.route('/api/budget', methods=['POST'])
def update_budget():
    data = request.json
    cur = mysql.connection.cursor()
    current_month = datetime.now().replace(day=1)
    cur.execute(
        "UPDATE budget SET monthly_budget = %s WHERE month_year = %s",
        (data['budget'], current_month)
    )
    if cur.rowcount == 0:
        cur.execute(
            "INSERT INTO budget (monthly_budget, month_year) VALUES (%s, %s)",
            (data['budget'], current_month)
        )
    mysql.connection.commit()
    cur.close()
    return jsonify({"message": "Budget updated successfully"})

if __name__ == '__main__':
    with app.app_context():
        init_database()
    app.run(host='0.0.0.0', port=5000, debug=True)