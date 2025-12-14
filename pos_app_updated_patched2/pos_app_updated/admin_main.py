# admin_main.py

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QListWidget, QStackedWidget, QFrame, QVBoxLayout, QSizePolicy
)
from PyQt6.QtCore import Qt
from theme import LogoLabel
from admin_dashboard import AdminDashboard
from admin_products import AdminProducts
from admin_cashiers import AdminCashiers
from admin_reports import AdminReports


class AdminMainWindow(QMainWindow):
    def __init__(self, username='admin', logo_path=None, db_conn=None):
        super().__init__()

        self.username = username  # logged-in user role/username
        self.logo_path = logo_path
        self.db_conn = db_conn  # database connection

        self.setWindowTitle('CaXiPOS - Admin Dashboard')
        self.setMinimumSize(1100, 700)

        self.setup_ui()

    def setup_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)

        # Sidebar
        sidebar = QFrame()
        sidebar.setMinimumWidth(220)
        sidebar.setObjectName('sidebar')
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(12, 12, 12, 12)
        sb_layout.setSpacing(8)

        # Logo at top-left inside sidebar
        logo = LogoLabel(logo_path=self.logo_path, max_width=160)
        logo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        sb_layout.addWidget(logo)

        # Menu
        self.menu = QListWidget()
        self.menu.addItems(['Dashboard', 'Products', 'Cashiers', 'Sales Report', 'Logout'])
        self.menu.currentRowChanged.connect(self.switch_page)
        sb_layout.addWidget(self.menu)
        sb_layout.addStretch()

        # Main stack for pages
        self.stack = QStackedWidget()
        self.dashboard = AdminDashboard()
        self.products = AdminProducts(db_conn=self.db_conn)
        self.cashiers = AdminCashiers(current_role=self.username, db_conn=self.db_conn)
        self.reports = AdminReports(db_conn=self.db_conn)

        self.stack.addWidget(self.dashboard)
        self.stack.addWidget(self.products)
        self.stack.addWidget(self.cashiers)
        self.stack.addWidget(self.reports)

        layout.addWidget(sidebar)
        layout.addWidget(self.stack, 1)

        self.menu.setCurrentRow(0)

    def switch_page(self, index):
        if index == 4:  # Logout
            self.close()
        else:
            self.stack.setCurrentIndex(index)
