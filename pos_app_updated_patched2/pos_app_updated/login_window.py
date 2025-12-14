from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout,
    QMessageBox, QFrame, QSizePolicy
)
from PyQt6.QtGui import QFont
import bcrypt
import pymysql

from theme import LogoLabel
from admin_main import AdminMainWindow
from cashier_pos import CashierPOSWindow


class LoginWindow(QWidget):
    def __init__(self, logo_path=None, db_conn=None):
        super().__init__()

        # DB fallback (no main.py change)
        self.db = db_conn or pymysql.connect(
            host="localhost",
            user="root",
            password="",
            database="caxipos"
        )

        self.logo_path = logo_path
        self.main_window = None

        self.setWindowTitle('CaXiPOS - Login')
        self.setMinimumSize(900, 520)
        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)

        # LEFT: Logo sidebar (ORIGINAL STYLE)
        left = QFrame()
        left.setObjectName('sidebar')
        left.setMinimumWidth(320)

        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(18, 18, 18, 18)
        left_layout.setSpacing(12)

        logo = LogoLabel(logo_path=self.logo_path, max_width=260)
        logo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        left_layout.addStretch()
        left_layout.addWidget(logo)
        left_layout.addStretch()

        # RIGHT: Login form (ORIGINAL STYLE)
        right = QFrame()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(60, 40, 60, 40)
        right_layout.setSpacing(12)

        lbl = QLabel('Sign in to CaXiPOS')
        lbl.setFont(QFont('Arial', 16))
        lbl.setStyleSheet('color: #032f4b;')

        user_lbl = QLabel('Username')
        user_lbl.setStyleSheet('color: #032f4b;')
        self.user_in = QLineEdit()

        pass_lbl = QLabel('Password')
        pass_lbl.setStyleSheet('color: #032f4b;')
        self.pass_in = QLineEdit()
        self.pass_in.setEchoMode(QLineEdit.EchoMode.Password)

        btn_login = QPushButton('Login')
        btn_exit = QPushButton('Exit')

        btn_login.clicked.connect(self.handle_login)
        btn_exit.clicked.connect(self.close)

        right_layout.addWidget(lbl)
        right_layout.addSpacing(10)
        right_layout.addWidget(user_lbl)
        right_layout.addWidget(self.user_in)
        right_layout.addWidget(pass_lbl)
        right_layout.addWidget(self.pass_in)
        right_layout.addSpacing(20)
        right_layout.addWidget(btn_login)
        right_layout.addWidget(btn_exit)
        right_layout.addStretch()

        main_layout.addWidget(left)
        main_layout.addWidget(right, 1)

    def handle_login(self):
        username = self.user_in.text().strip()
        password = self.pass_in.text().strip()

        if not username or not password:
            QMessageBox.warning(self, 'Input Required', 'Enter username and password')
            return

        try:
            # === Admin login (hardcoded) ===
            if username == 'admin':
                if password != 'admin123':
                    QMessageBox.warning(self, 'Login Failed', 'Incorrect password')
                    return

                self.main_window = AdminMainWindow(
                    db_conn=self.db,
                    username='admin',
                    logo_path=self.logo_path
                )

            # === Cashier login (DB check) ===
            else:
                cur = self.db.cursor()
                cur.execute(
                    "SELECT password_hash FROM users WHERE username=%s AND role='cashier'",
                    (username,)
                )
                user = cur.fetchone()

                if not user:
                    QMessageBox.warning(self, 'Login Failed', 'Account does not exist')
                    return

                stored_hash = user[0]

                if not bcrypt.checkpw(password.encode(), stored_hash.encode()):
                    QMessageBox.warning(self, 'Login Failed', 'Incorrect password')
                    return

                # Open Cashier POS
                self.main_window = CashierPOSWindow(
                    db_conn=self.db,
                    cashier_name=username,
                    logo_path=self.logo_path
                )

            # Show main window and hide login window
            self.main_window.show()
            self.hide()  # important: hide instead of close to prevent app exit

            # Optional: notify main.py via callback
            if self.login_success_callback:
                self.login_success_callback(self.main_window)

        except Exception as e:
            QMessageBox.critical(self, 'Database Error', str(e))
