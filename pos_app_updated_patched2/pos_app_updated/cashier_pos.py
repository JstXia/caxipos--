from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QLabel, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QMessageBox, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt
from theme import LogoLabel
from receipt_window import ReceiptWindow
from datetime import datetime
from logic.inventory_manager import load_inventory_to_table, get_inventory_by_sku, get_inventory_by_id
from logic.sales import Cart, checkout_cart
from ui.receipt_window import ReceiptWindow


class CashierPOSWindow(QMainWindow):
    def __init__(self, cashier_name='cashier', logo_path=None):
        # backend additions
        self.cart_obj = Cart()
        self.receipt_window = None
        try:
            load_inventory_to_table(self.inventory_table)
        except Exception:
            pass
        super().__init__()
        self.cashier_name = cashier_name
        self.logo_path = logo_path
        self.setWindowTitle('CaXiPOS - POS')
        self.setMinimumSize(1000, 600)
        self.products = []  # frontend products list
        self.cart = []
        self.next_pid = 1
        self.setup_ui()
        self.populate_sample_products()

    def setup_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)

        left = QFrame()
        left.setMinimumWidth(520)
        left_layout = QVBoxLayout(left)
        header = QHBoxLayout()
        logo = LogoLabel(logo_path=self.logo_path, max_width=120)
        logo.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        header.addWidget(logo)
        title = QLabel(f'Cashier: {self.cashier_name}')
        title.setStyleSheet('font-weight:bold; margin-left:8px;')
        header.addWidget(title)
        header.addStretch()
        left_layout.addLayout(header)

        self.search = QLineEdit()
        self.search.setPlaceholderText('Search products (filter by name)')
        self.search.textChanged.connect(self.refresh_products)
        left_layout.addWidget(self.search)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(['ID', 'Name','Price','Stock'])
        left_layout.addWidget(self.table)

        btn_add = QPushButton('Add Selected to Cart')
        btn_add.clicked.connect(self.add_selected_to_cart)
        left_layout.addWidget(btn_add)

        right = QFrame()
        right_layout = QVBoxLayout(right)
        cart_title = QLabel('Cart')
        right_layout.addWidget(cart_title)
        self.cart_table = QTableWidget(0, 4)
        self.cart_table.setHorizontalHeaderLabels(['Name', 'Qty', 'Price', 'Total'])
        right_layout.addWidget(self.cart_table)

        pay_layout = QHBoxLayout()
        self.total_lbl = QLabel('Total: 0.00')
        self.cash_in = QLineEdit()
        self.cash_in.setPlaceholderText('Cash received')
        btn_pay = QPushButton('Pay & Print Receipt')
        btn_pay.clicked.connect(self.handle_payment)
        pay_layout.addWidget(self.total_lbl)
        pay_layout.addWidget(self.cash_in)
        pay_layout.addWidget(btn_pay)
        right_layout.addLayout(pay_layout)

        layout.addWidget(left)
        layout.addWidget(right, 1)

    def populate_sample_products(self):
        # 20 computer parts sample items
        samples = [
            ('CPU Intel i9', 450.00, 5),
            ('CPU AMD Ryzen 9', 400.00, 5),
            ('GPU NVIDIA RTX 4090', 1599.99, 3),
            ('GPU AMD RX 7900 XTX', 999.99, 3),
            ('Motherboard ASUS Z790', 350.00, 4),
            ('Motherboard MSI B550', 200.00, 4),
            ('RAM 16GB DDR5', 120.00, 10),
            ('RAM 32GB DDR5', 220.00, 8),
            ('SSD 1TB NVMe', 150.00, 12),
            ('SSD 2TB NVMe', 280.00, 6),
            ('HDD 4TB', 100.00, 7),
            ('Power Supply 750W', 120.00, 5),
            ('Power Supply 1000W', 200.00, 4),
            ('Cooling Fan 120mm', 15.00, 20),
            ('CPU Cooler Liquid', 95.00, 6),
            ('Case Mid Tower', 80.00, 8),
            ('Case Full Tower', 150.00, 5),
            ('Monitor 27" 4K', 350.00, 7),
            ('Keyboard Mechanical', 90.00, 10),
            ('Mouse Gaming', 60.00, 12)
        ]
        for name, price, stock in samples:
            self.products.append({'id': self.next_pid, 'name': name, 'price': price, 'stock': stock})
            self.next_pid += 1
        self.refresh_products()

    def refresh_products(self):
        q = self.search.text().lower()
        self.table.setRowCount(0)
        for p in self.products:
            if q and q not in p['name'].lower():
                continue
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(str(p['id'])))
            self.table.setItem(r, 1, QTableWidgetItem(p['name']))
            self.table.setItem(r, 2, QTableWidgetItem(f"{p['price']:.2f}"))
            self.table.setItem(r, 3, QTableWidgetItem(str(p['stock'])))

            # Price column
            price_item = QTableWidgetItem(f"{p['price']:.2f}" if p['stock'] > 0 else "Out of Stock")
            if p['stock'] <= 0:
                price_item.setForeground(Qt.GlobalColor.red)
            self.table.setItem(r, 2, price_item)

            # Stock column
            stock_item = QTableWidgetItem(str(p['stock']))
            if p['stock'] <= 0:
                stock_item.setForeground(Qt.GlobalColor.red)
            self.table.setItem(r, 3, stock_item)

    def add_selected_to_cart(self):
        r = self.table.currentRow()
        if r < 0:
            QMessageBox.warning(self, 'Select', 'Choose a product first')
            return
        pid = int(self.table.item(r, 0).text())
        p = next((x for x in self.products if x['id'] == pid), None)
        if not p or p['stock'] <= 0:
            QMessageBox.warning(self, 'Out of Stock', 'Selected product is out of stock')
            return
        qty = 1
        self.cart.append({'name': p['name'], 'qty': qty, 'price': p['price'], 'pid': pid})
        p['stock'] -= qty
        self.refresh_products()
        self.refresh_cart()

    def refresh_cart(self):
        self.cart_table.setRowCount(0)
        total = 0.0
        for it in self.cart:
            r = self.cart_table.rowCount()
            self.cart_table.insertRow(r)
            self.cart_table.setItem(r, 0, QTableWidgetItem(it['name']))
            self.cart_table.setItem(r, 1, QTableWidgetItem(str(it['qty'])))
            self.cart_table.setItem(r, 2, QTableWidgetItem(f"{it['price']:.2f}"))
            self.cart_table.setItem(r, 3, QTableWidgetItem(f"{it['qty']*it['price']:.2f}"))
            total += it['qty'] * it['price']
        self.total = total
        self.total_lbl.setText(f'Total: {total:.2f}')

    def handle_payment(self):
        try:
            cash = float(self.cash_in.text())
        except Exception:
            QMessageBox.warning(self, 'Input', 'Enter valid cash amount')
            return
        if cash < self.total:
            QMessageBox.warning(self, 'Insufficient', 'Cash is less than total')
            return
        change = cash - self.total

        # Show receipt as QDialog modal
        from receipt_window import ReceiptWindow
        self.receipt_window = ReceiptWindow(
            store_name='CaXiPOS',
            cashier=self.cashier_name,
            items=self.cart,
            total=self.total,
            cash=cash,
            change=change
        )
        self.receipt_window.exec()  # modal, blocks until closed

        # Append to AdminReports transactions
        try:
            from PyQt6.QtWidgets import QApplication
            from admin_reports import AdminReports
            for w in QApplication.topLevelWidgets():
                if w.__class__.__name__ == 'AdminMainWindow':
                    rpt = w.findChild(AdminReports)
                    if rpt:
                        rpt.transactions.append({
                            'datetime': datetime.now().isoformat(),
                            'cashier': self.cashier_name,
                            'items': self.cart.copy(),
                            'total': self.total
                        })
        except Exception:
            pass

        # Clear cart
        self.cart = []
        self.refresh_cart()
        self.cash_in.clear()
