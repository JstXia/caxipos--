from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QListWidget,
    QPushButton, QHBoxLayout, QInputDialog, QMessageBox
)
import bcrypt


class AdminCashiers(QWidget):
    def __init__(self, db_conn, current_role):
        super().__init__()
        self.db = db_conn
        self.current_role = current_role
        self.cashiers = []

        if self.current_role != 'admin':
            QMessageBox.warning(self, 'Access Denied', 'Admins only')
            self.close()
            return

        self.setup_ui()
        self.refresh()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel('Manage Cashier Accounts')
        layout.addWidget(title)

        self.listw = QListWidget()
        layout.addWidget(self.listw)

        btn_layout = QHBoxLayout()

        btn_add = QPushButton('Add Cashier')
        btn_edit = QPushButton('Edit Cashier')
        btn_delete = QPushButton('Delete Cashier')

        btn_add.clicked.connect(self.add_cashier)
        btn_edit.clicked.connect(self.edit_cashier)
        btn_delete.clicked.connect(self.delete_cashier)

        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_edit)
        btn_layout.addWidget(btn_delete)

        layout.addLayout(btn_layout)

    def refresh(self):
        cur = self.db.cursor()
        cur.execute("SELECT username FROM users WHERE role='cashier'")
        self.cashiers = [r[0] for r in cur.fetchall()]
        self.listw.clear()
        self.listw.addItems(self.cashiers)

    def add_cashier(self):
        username, ok = QInputDialog.getText(self, 'Add Cashier', 'Username:')
        if not ok or not username:
            return

        password, ok = QInputDialog.getText(self, 'Password', 'Password:')
        if not ok or not password:
            return

        cur = self.db.cursor()
        cur.execute("SELECT id FROM users WHERE username=%s", (username,))
        if cur.fetchone():
            QMessageBox.warning(self, 'Error', 'Username already exists')
            return

        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'cashier')",
            (username, hashed)
        )
        self.db.commit()
        self.refresh()

        QMessageBox.information(self, 'Success', 'Cashier created')

    def edit_cashier(self):
        r = self.listw.currentRow()
        if r < 0:
            return

        old = self.cashiers[r]

        new, ok = QInputDialog.getText(self, 'Edit Cashier', 'New username:', text=old)
        if not ok or not new or new == old:
            return

        cur = self.db.cursor()
        cur.execute(
            "SELECT id FROM users WHERE username=%s AND username!=%s",
            (new, old)
        )
        if cur.fetchone():
            QMessageBox.warning(self, 'Error', 'Username already exists')
            return

        cur.execute(
            "UPDATE users SET username=%s WHERE username=%s AND role='cashier'",
            (new, old)
        )
        self.db.commit()
        self.refresh()

        QMessageBox.information(self, 'Updated', 'Cashier updated')

    def delete_cashier(self):
        r = self.listw.currentRow()
        if r < 0:
            return

        username = self.cashiers[r]

        confirm = QMessageBox.question(
            self, 'Delete',
            f'Delete cashier "{username}"?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if confirm != QMessageBox.StandardButton.Yes:
            return

        cur = self.db.cursor()
        cur.execute(
            "DELETE FROM users WHERE username=%s AND role='cashier'",
            (username,)
        )
        self.db.commit()
        self.refresh()

        QMessageBox.information(self, 'Deleted', 'Cashier deleted')
