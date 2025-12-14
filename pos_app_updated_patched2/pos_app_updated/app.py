from flask import Flask, jsonify, request
from flask_mysqldb import MySQL
import decimal, json, os
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Configure via env vars or edit directly
app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD', 'your_mysql_password')
app.config['MYSQL_DB'] = os.getenv('MYSQL_DB', 'caxipos')

mysql = MySQL(app)

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, decimal.Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

@app.route('/api/products', methods=['GET'])
def get_products():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, sku, name, price, stock, category FROM products")
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    products = [dict(zip(cols, r)) for r in rows]
    return app.response_class(json.dumps(products, cls=DecimalEncoder), mimetype='application/json')

@app.route('/api/checkout', methods=['POST'])
def checkout():
    data = request.get_json()
    items = data.get('items', [])
    payment_method = data.get('payment_method', 'cash')
    cashier_username = data.get('cashier_username', None)

    if not cashier_username:
        return jsonify({'error':'cashier_username required'}), 400

    subtotal = decimal.Decimal('0.00')
    total_tax = decimal.Decimal('0.00')

    cur = mysql.connection.cursor()
    # find cashier id
    cur.execute("SELECT id FROM users WHERE username=%s AND role='cashier'", (cashier_username,))
    row = cur.fetchone()
    if not row:
        return jsonify({'error':'Invalid cashier account'}), 400
    cashier_id = row[0]

    try:
        # validate and compute under transaction
        for it in items:
            cur.execute("SELECT price, stock FROM products WHERE id = %s FOR UPDATE", (it['product_id'],))
            row = cur.fetchone()
            if not row:
                return jsonify({'error': f"Product {it['product_id']} not found"}), 400
            price, stock = row
            qty = int(it['qty'])
            if qty > stock:
                return jsonify({'error': f"Not enough stock for product {it['product_id']}"}), 400
            line = decimal.Decimal(price) * qty
            subtotal += line

        total = subtotal + total_tax

        cur.execute("INSERT INTO sales (cashier_id, total, payment_method) VALUES (%s,%s,%s)",
                    (cashier_id, str(total), payment_method))
        sale_id = cur.lastrowid

        for it in items:
            cur.execute("SELECT price FROM products WHERE id = %s", (it['product_id'],))
            price = decimal.Decimal(cur.fetchone()[0])
            qty = int(it['qty'])
            cur.execute("INSERT INTO sale_items (sale_id, product_id, quantity, price_each) VALUES (%s,%s,%s,%s)",
                        (sale_id, it['product_id'], qty, str(price)))
            cur.execute("UPDATE products SET stock = stock - %s WHERE id = %s", (qty, it['product_id']))

        mysql.connection.commit()

        return jsonify({'sale_id': sale_id, 'subtotal': float(subtotal), 'tax': float(total_tax), 'total': float(total), 'items': items}), 201
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
