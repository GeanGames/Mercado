import streamlit as st
import sqlite3
import pandas as pd
import datetime
import os
import bcrypt
import plotly.express as px
import plotly.graph_objects as go
import time
import random
import json
import uuid
from cryptography.fernet import Fernet
import base64

# --- CONFIGURAÇÃO ---
st.set_page_config(
    page_title="Supermercado Pro",
    page_icon="🏪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- ENCRYPTION SETUP ---
def get_encryption_key():
    key_file = 'encryption.key'
    if os.path.exists(key_file):
        with open(key_file, 'rb') as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        with open(key_file, 'wb') as f:
            f.write(key)
        return key

ENCRYPTION_KEY = get_encryption_key()
cipher = Fernet(ENCRYPTION_KEY)

# --- DATABASE SETUP ---
DB_NAME = 'market.db'

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Users table with enhanced security
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE,
            full_name TEXT,
            role TEXT NOT NULL DEFAULT 'caixa',
            is_active BOOLEAN DEFAULT 1,
            login_attempts INTEGER DEFAULT 0,
            locked_until TEXT,
            last_login TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # User sessions for better session management
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            session_token TEXT UNIQUE,
            ip_address TEXT,
            user_agent TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT,
            is_active BOOLEAN DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Login attempts log
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS login_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            ip_address TEXT,
            attempted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            success BOOLEAN DEFAULT 0
        )
    ''')

    # Products table with enhanced features
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ean TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            brand TEXT,
            description TEXT,
            price REAL NOT NULL,
            cost_price REAL,
            stock INTEGER DEFAULT 0,
            min_stock INTEGER DEFAULT 0,
            max_stock INTEGER,
            unit TEXT DEFAULT 'UN',
            weight REAL,
            expiry_date TEXT,
            batch_number TEXT,
            supplier_id INTEGER,
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers (id)
        )
    ''')

    # Product prices history
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS product_price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            old_price REAL,
            new_price REAL,
            changed_by INTEGER,
            changed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            reason TEXT,
            FOREIGN KEY (product_id) REFERENCES products (id),
            FOREIGN KEY (changed_by) REFERENCES users (id)
        )
    ''')

    # Promotions and discounts
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS promotions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL, -- percentage, fixed, buy_x_get_y
            value REAL,
            min_quantity INTEGER,
            start_date TEXT,
            end_date TEXT,
            is_active BOOLEAN DEFAULT 1,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users (id)
        )
    ''')

    # Promotion products
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS promotion_products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            promotion_id INTEGER,
            product_id INTEGER,
            FOREIGN KEY (promotion_id) REFERENCES promotions (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')

    # Sales table with enhanced features
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_number TEXT UNIQUE,
            timestamp TEXT NOT NULL,
            caixa TEXT NOT NULL,
            register_id INTEGER,
            session_id INTEGER,
            total REAL NOT NULL,
            subtotal REAL NOT NULL,
            discount_amount REAL DEFAULT 0,
            tax_amount REAL DEFAULT 0,
            payment_method TEXT NOT NULL,
            payment_amount REAL,
            change_amount REAL DEFAULT 0,
            customer_id INTEGER,
            promotion_id INTEGER,
            status TEXT DEFAULT 'completed', -- completed, cancelled, refunded, pending
            transaction_id TEXT, -- for payment integration
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (register_id) REFERENCES cash_registers (id),
            FOREIGN KEY (session_id) REFERENCES cash_sessions (id),
            FOREIGN KEY (customer_id) REFERENCES customers (id),
            FOREIGN KEY (promotion_id) REFERENCES promotions (id)
        )
    ''')

    # Sale Items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            product_id INTEGER,
            product_name TEXT,
            price REAL,
            cost_price REAL,
            quantity INTEGER,
            discount_amount REAL DEFAULT 0,
            total REAL,
            promotion_applied BOOLEAN DEFAULT 0,
            FOREIGN KEY (sale_id) REFERENCES sales (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')

    # Customers table with enhanced features
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            cpf TEXT UNIQUE,
            email TEXT,
            phone TEXT,
            phone2 TEXT,
            address TEXT,
            city TEXT,
            state TEXT,
            zip_code TEXT,
            date_of_birth TEXT,
            gender TEXT,
            loyalty_points INTEGER DEFAULT 0,
            total_spent REAL DEFAULT 0,
            last_purchase TEXT,
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Suppliers table with enhanced features
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            cnpj TEXT UNIQUE,
            contact_person TEXT,
            email TEXT,
            phone TEXT,
            phone2 TEXT,
            address TEXT,
            city TEXT,
            state TEXT,
            zip_code TEXT,
            payment_terms TEXT,
            credit_limit REAL,
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Cash registers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cash_registers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Cash sessions table (abertura/fechamento de caixa)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cash_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            register_id INTEGER,
            user_id TEXT NOT NULL,
            opened_at TEXT NOT NULL,
            closed_at TEXT,
            opening_balance REAL NOT NULL,
            expected_closing_balance REAL,
            actual_closing_balance REAL,
            status TEXT DEFAULT 'open', -- open, closed
            notes TEXT,
            FOREIGN KEY (register_id) REFERENCES cash_registers (id)
        )
    ''')

    # Cash movements table (entradas/saídas durante o dia)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cash_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            type TEXT NOT NULL, -- in, out, sale, refund
            amount REAL NOT NULL,
            description TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            payment_method TEXT,
            FOREIGN KEY (session_id) REFERENCES cash_sessions (id)
        )
    ''')

    # Payment transactions table (for external payment systems)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS payment_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            transaction_id TEXT UNIQUE,
            payment_method TEXT NOT NULL,
            amount REAL NOT NULL,
            status TEXT DEFAULT 'pending', -- pending, approved, declined, cancelled
            gateway_response TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sale_id) REFERENCES sales (id)
        )
    ''')

    # Audit log table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            action TEXT NOT NULL,
            table_name TEXT,
            record_id INTEGER,
            old_values TEXT,
            new_values TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            ip_address TEXT
        )
    ''')

    # Purchase orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT UNIQUE,
            supplier_id INTEGER,
            user_id TEXT NOT NULL,
            order_date TEXT NOT NULL,
            expected_delivery_date TEXT,
            status TEXT DEFAULT 'pending', -- pending, approved, ordered, received, cancelled
            total_amount REAL DEFAULT 0,
            tax_amount REAL DEFAULT 0,
            discount_amount REAL DEFAULT 0,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (supplier_id) REFERENCES suppliers (id)
        )
    ''')

    # Purchase order items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_order_id INTEGER,
            product_id INTEGER,
            quantity_ordered INTEGER NOT NULL,
            quantity_received INTEGER DEFAULT 0,
            unit_cost REAL NOT NULL,
            total_cost REAL NOT NULL,
            FOREIGN KEY (purchase_order_id) REFERENCES purchase_orders (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')

    # Inventory adjustments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory_adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            adjustment_number TEXT UNIQUE,
            product_id INTEGER,
            user_id TEXT NOT NULL,
            adjustment_type TEXT NOT NULL, -- addition, subtraction, correction
            quantity INTEGER NOT NULL,
            reason TEXT,
            cost_impact REAL DEFAULT 0,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')

    # Loyalty programs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS loyalty_programs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            points_per_real REAL DEFAULT 1,
            minimum_points_for_redemption INTEGER DEFAULT 100,
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Customer loyalty transactions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS loyalty_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            sale_id INTEGER,
            points_earned INTEGER,
            points_redeemed INTEGER,
            transaction_type TEXT NOT NULL, -- earn, redeem
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers (id),
            FOREIGN KEY (sale_id) REFERENCES sales (id)
        )
    ''')

    # Notifications table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            type TEXT DEFAULT 'info', -- info, warning, error, success
            is_read BOOLEAN DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # System settings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            setting_key TEXT UNIQUE NOT NULL,
            setting_value TEXT,
            setting_type TEXT DEFAULT 'string', -- string, number, boolean, json
            description TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create indexes for better performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_ean ON products(ean)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_category ON products(category)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_name ON products(name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_timestamp ON sales(timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_customer ON sales(customer_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_status ON sales(status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_sale_items_product ON sale_items(product_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_cpf ON customers(cpf)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers(phone)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_suppliers_cnpj ON suppliers(cnpj)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON audit_log(timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_log_user ON audit_log(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_orders_supplier ON purchase_orders(supplier_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_orders_status ON purchase_orders(status)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_inventory_adjustments_product ON inventory_adjustments(product_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_loyalty_transactions_customer ON loyalty_transactions(customer_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_notifications_read ON notifications(is_read)')

    # Migrate existing data if needed
    cursor.execute("PRAGMA table_info(users)")
    user_columns = [col[1] for col in cursor.fetchall()]

    # Add password_hash column if it doesn't exist
    if 'password_hash' not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
        # Migrate existing passwords
        cursor.execute("SELECT username, password FROM users WHERE password IS NOT NULL")
        users = cursor.fetchall()
        for user in users:
            if user['password']:
                hashed = bcrypt.hashpw(user['password'].encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                cursor.execute("UPDATE users SET password_hash = ? WHERE username = ?", (hashed, user['username']))
        # Remove old password column
        cursor.execute("ALTER TABLE users DROP COLUMN password")

    # Initial data
    cursor.execute("SELECT count(*) FROM users")
    if cursor.fetchone()[0] == 0:
        hashed_admin = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        hashed_caixa = bcrypt.hashpw("1234".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", ("admin", hashed_admin, "admin"))
        cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", ("caixa1", hashed_caixa, "caixa"))
        cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", ("caixa2", hashed_caixa, "caixa"))

    # Initial cash registers
    cursor.execute("SELECT count(*) FROM cash_registers")
    if cursor.fetchone()[0] == 0:
        registers = [
            ("Caixa 1",),
            ("Caixa 2",),
            ("Caixa 3",)
        ]
        cursor.executemany("INSERT INTO cash_registers (name) VALUES (?)", registers)

        products = [
            ("7891000100101", "Arroz 5kg", "Grãos", "Tio João", 25.50, 18.00, 100, 10, "PCT"),
            ("7891000100202", "Feijao 1kg", "Grãos", "Camil", 8.90, 6.00, 50, 5, "PCT"),
            ("7891000100303", "Macarrao 500g", "Massas", "Adria", 4.50, 3.00, 200, 20, "UN"),
            ("7891000100404", "Oleo de Soja", "Mercearia", "Liza", 6.80, 4.50, 80, 15, "UN"),
            ("7891000100505", "Cafe 500g", "Matinais", "Pilão", 18.90, 12.00, 40, 10, "UN")
        ]
        cursor.executemany("INSERT OR IGNORE INTO products (ean, name, category, brand, price, cost_price, stock, min_stock, unit) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", products)

    # Initial system settings
    cursor.execute("SELECT count(*) FROM system_settings")
    if cursor.fetchone()[0] == 0:
        settings = [
            ("company_name", "Mercado do João", "string", "Nome da empresa"),
            ("company_cnpj", "", "string", "CNPJ da empresa"),
            ("company_address", "", "string", "Endereço da empresa"),
            ("company_phone", "", "string", "Telefone da empresa"),
            ("company_email", "", "string", "Email da empresa"),
            ("tax_rate_default", "0.0", "number", "Taxa de imposto padrão (%)"),
            ("currency", "BRL", "string", "Moeda utilizada"),
            ("timezone", "America/Sao_Paulo", "string", "Fuso horário"),
            ("session_timeout", "3600", "number", "Timeout da sessão em segundos"),
            ("max_login_attempts", "5", "number", "Máximo de tentativas de login"),
            ("lockout_duration", "900", "number", "Duração do bloqueio em segundos"),
            ("backup_frequency", "daily", "string", "Frequência de backup"),
            ("enable_loyalty_program", "true", "boolean", "Habilitar programa de fidelidade"),
            ("loyalty_points_per_real", "1", "number", "Pontos por real gasto"),
            ("min_points_redemption", "100", "number", "Pontos mínimos para resgate"),
            ("enable_promotions", "true", "boolean", "Habilitar promoções"),
            ("enable_inventory_alerts", "true", "boolean", "Habilitar alertas de estoque"),
            ("low_stock_threshold", "10", "number", "Limite para alerta de estoque baixo"),
            ("enable_audit_log", "true", "boolean", "Habilitar log de auditoria"),
            ("report_retention_days", "365", "number", "Dias para retenção de relatórios"),
            ("auto_backup_enabled", "true", "boolean", "Backup automático habilitado"),
            ("backup_path", "./backups", "string", "Caminho para backups"),
            ("theme", "light", "string", "Tema da interface"),
            ("language", "pt-BR", "string", "Idioma do sistema"),
            ("date_format", "DD/MM/YYYY", "string", "Formato de data"),
            ("time_format", "HH:mm:ss", "string", "Formato de hora"),
            ("decimal_separator", ",", "string", "Separador decimal"),
            ("thousands_separator", ".", "string", "Separador de milhares")
        ]
        cursor.executemany("INSERT INTO system_settings (setting_key, setting_value, setting_type, description) VALUES (?, ?, ?, ?)", settings)

    # Initial loyalty program
    cursor.execute("SELECT count(*) FROM loyalty_programs")
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO loyalty_programs (name, description, points_per_real, minimum_points_for_redemption)
            VALUES (?, ?, ?, ?)
        ''', ("Programa Fidelidade Básico", "Ganhe pontos a cada compra e troque por descontos", 1, 100))

    conn.commit()
    conn.close()

# --- UTILITY FUNCTIONS ---
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def get_user_role(username):
    conn = get_connection()
    user = conn.execute("SELECT role FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user['role'] if user else None

# --- CASH REGISTER FUNCTIONS ---
def get_available_cash_registers():
    """Retorna caixas disponíveis para abertura"""
    conn = get_connection()
    registers = conn.execute("""
        SELECT cr.* FROM cash_registers cr
        LEFT JOIN cash_sessions cs ON cr.id = cs.register_id AND cs.status = 'open'
        WHERE cs.id IS NULL AND cr.is_active = 1
    """).fetchall()
    conn.close()
    return registers

def get_current_session(user_id):
    """Retorna a sessão atual do usuário"""
    conn = get_connection()
    session = conn.execute("""
        SELECT cs.*, cr.name as register_name
        FROM cash_sessions cs
        JOIN cash_registers cr ON cs.register_id = cr.id
        WHERE cs.user_id = ? AND cs.status = 'open'
        ORDER BY cs.opened_at DESC
        LIMIT 1
    """, (user_id,)).fetchone()
    conn.close()
    return session

def open_cash_session(register_id, user_id, opening_balance):
    """Abre uma nova sessão de caixa"""
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO cash_sessions (register_id, user_id, opened_at, opening_balance, status)
        VALUES (?, ?, ?, ?, 'open')
    """, (register_id, user_id, now, opening_balance))

    session_id = cursor.lastrowid

    # Registrar movimento de abertura
    cursor.execute("""
        INSERT INTO cash_movements (session_id, type, amount, description)
        VALUES (?, 'in', ?, 'Abertura de caixa')
    """, (session_id, opening_balance))

    conn.commit()
    conn.close()
    return session_id

def close_cash_session(session_id, actual_closing_balance, notes=""):
    """Fecha uma sessão de caixa"""
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Calcular saldo esperado
    movements = cursor.execute("""
        SELECT type, amount FROM cash_movements
        WHERE session_id = ?
    """, (session_id,)).fetchall()

    opening_balance = cursor.execute("""
        SELECT opening_balance FROM cash_sessions WHERE id = ?
    """, (session_id,)).fetchone()['opening_balance']

    expected_balance = opening_balance
    for movement in movements:
        if movement['type'] in ['in', 'sale']:
            expected_balance += movement['amount']
        elif movement['type'] in ['out', 'refund']:
            expected_balance -= movement['amount']

    cursor.execute("""
        UPDATE cash_sessions
        SET closed_at = ?, expected_closing_balance = ?, actual_closing_balance = ?,
            status = 'closed', notes = ?
        WHERE id = ?
    """, (now, expected_balance, actual_closing_balance, notes, session_id))

    conn.commit()
    conn.close()
    return expected_balance

def add_cash_movement(session_id, movement_type, amount, description, payment_method=None):
    """Adiciona um movimento de caixa"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO cash_movements (session_id, type, amount, description, payment_method)
        VALUES (?, ?, ?, ?, ?)
    """, (session_id, movement_type, amount, description, payment_method))

    conn.commit()
    conn.close()

# --- PAYMENT FUNCTIONS ---
def process_payment(amount, payment_method, sale_id=None):
    """Processa pagamento (simulado)"""
    transaction_id = f"TXN{random.randint(100000, 999999)}"

    # Simular processamento
    time.sleep(0.5)  # Simular delay de processamento

    # Simular aprovação/rejeição (95% de aprovação)
    status = 'approved' if random.random() < 0.95 else 'declined'

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO payment_transactions (sale_id, transaction_id, payment_method, amount, status, gateway_response)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (sale_id, transaction_id, payment_method, amount, status, json.dumps({"simulated": True, "approved": status == 'approved'})))

    conn.commit()
    conn.close()

    # Salvar transaction_id no session_state se aprovado
    if status == 'approved':
        st.session_state.last_transaction_id = transaction_id

    return {
        'transaction_id': transaction_id,
        'status': status,
        'amount': amount,
        'payment_method': payment_method
    }

def calculate_change(total, payment_amount):
    """Calcula o troco"""
    if payment_amount >= total:
        return payment_amount - total
    return 0

# --- AUDIT FUNCTIONS ---
def log_audit_action(user_id, action, table_name=None, record_id=None, old_values=None, new_values=None):
    """Registra ação no log de auditoria"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO audit_log (user_id, action, table_name, record_id, old_values, new_values)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, action, table_name, record_id,
          json.dumps(old_values) if old_values else None,
          json.dumps(new_values) if new_values else None))

    conn.commit()
    conn.close()

# --- MAIN APP ---
def main():
    init_db()

    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.role = ""

    if not st.session_state.logged_in:
        show_login()
    else:
        show_main_app()

def show_login():
    st.title("🏪 Login - Supermercado Pro")

    with st.container():
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("""
            <style>
            .login-container {
                background-color: #f0f2f6;
                padding: 2rem;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            }
            </style>
            """, unsafe_allow_html=True)

            with st.form("login_form"):
                username = st.text_input("👤 Usuário", placeholder="Digite seu usuário")
                password = st.text_input("🔒 Senha", type="password", placeholder="Digite sua senha")

                if st.form_submit_button("🚀 Entrar", type="primary", use_container_width=True):
                    if username and password:
                        conn = get_connection()
                        user = conn.execute("SELECT password_hash, role FROM users WHERE username = ?", (username,)).fetchone()
                        conn.close()

                        if user and check_password(password, user['password_hash']):
                            st.session_state.logged_in = True
                            st.session_state.username = username
                            st.session_state.role = user['role']
                            st.success("Login realizado com sucesso!")
                            st.rerun()
                        else:
                            st.error("Credenciais inválidas")
                    else:
                        st.error("Preencha todos os campos")

def show_main_app():
    # Sidebar
    with st.sidebar:
        st.title(f"👤 {st.session_state.username}")
        st.caption(f"Função: {st.session_state.role.title()}")

        # Navigation
        pages = {
            "🏠 Dashboard": "dashboard",
            "� Controle de Caixa": "caixa",
            "🛒 Ponto de Venda": "pdv",
            "📦 Estoque": "estoque",
            "👥 Clientes": "clientes",
            "🏢 Fornecedores": "fornecedores",
            "📊 Relatórios": "relatorios",
            "🔐 Auditoria": "auditoria",
            "⚙️ Configurações": "config"
        }

        selected_page = st.radio("Navegação", list(pages.keys()), label_visibility="collapsed")

        st.markdown("---")
        if st.button("🚪 Sair", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.role = ""
            st.rerun()

    # Main content
    page = pages[selected_page]

    if page == "dashboard":
        show_dashboard()
    elif page == "caixa":
        show_caixa()
    elif page == "pdv":
        show_pdv()
    elif page == "estoque":
        show_estoque()
    elif page == "clientes":
        show_clientes()
    elif page == "fornecedores":
        show_fornecedores()
    elif page == "relatorios":
        show_relatorios()
    elif page == "auditoria":
        show_auditoria()
    elif page == "config":
        show_config()

# --- PAGE FUNCTIONS ---
def show_dashboard():
    st.title("🏠 Dashboard")

    conn = get_connection()

    # KPIs
    col1, col2, col3, col4 = st.columns(4)

    # Total vendas hoje
    today = datetime.date.today().strftime("%Y-%m-%d")
    sales_today = pd.read_sql_query(f"SELECT SUM(total) as total FROM sales WHERE date(timestamp) = '{today}'", conn)
    total_today = sales_today['total'].iloc[0] if not sales_today.empty and sales_today['total'].iloc[0] else 0

    # Total produtos
    products_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]

    # Produtos com estoque baixo
    low_stock = conn.execute("SELECT COUNT(*) FROM products WHERE stock <= min_stock").fetchone()[0]

    # Total vendas mês
    month_start = datetime.date.today().replace(day=1).strftime("%Y-%m-%d")
    sales_month = pd.read_sql_query(f"SELECT SUM(total) as total FROM sales WHERE date(timestamp) >= '{month_start}'", conn)
    total_month = sales_month['total'].iloc[0] if not sales_month.empty and sales_month['total'].iloc[0] else 0

    conn.close()

    with col1:
        st.metric("💰 Vendas Hoje", f"R$ {total_today:.2f}")

    with col2:
        st.metric("📦 Total Produtos", products_count)

    with col3:
        st.metric("⚠️ Estoque Baixo", low_stock)

    with col4:
        st.metric("📈 Vendas Mês", f"R$ {total_month:.2f}")

    # Gráficos
    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📊 Vendas por Dia (Últimos 7 dias)")
        # Implementar gráfico de vendas por dia

    with col2:
        st.subheader("🥧 Formas de Pagamento")
        # Implementar gráfico pizza

def show_pdv():
    st.title("🛒 Ponto de Venda")

    if 'cart' not in st.session_state:
        st.session_state.cart = []

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("🔍 Buscar Produto")
        search_method = st.radio("Método de busca", ["Código de Barras", "Nome do Produto"], horizontal=True, label_visibility="collapsed")

        if search_method == "Código de Barras":
            ean_input = st.text_input("Código de Barras", placeholder="Ex: 7891000100101", key="ean_field")
            search_value = ean_input
            search_field = "ean"
        else:
            name_input = st.text_input("Nome do Produto", placeholder="Digite o nome", key="name_field")
            search_value = f"%{name_input}%" if name_input else ""
            search_field = "name LIKE ?"

        if search_value:
            conn = get_connection()
            if search_method == "Código de Barras":
                prod = conn.execute(f"SELECT * FROM products WHERE {search_field} = ?", (search_value,)).fetchone()
            else:
                prod = conn.execute(f"SELECT * FROM products WHERE {search_field}", (search_value,)).fetchone()
            conn.close()

            if prod:
                st.success(f"**{prod['name']}** - {prod['brand']} | R$ {prod['price']:.2f} | Estoque: {prod['stock']}")

                col_a, col_b = st.columns([1, 3])
                qty = col_a.number_input("Quantidade", min_value=1, value=1, step=1, max_value=prod['stock'])

                if col_b.button("➕ Adicionar ao Carrinho", type="primary", use_container_width=True):
                    if qty > prod['stock']:
                        st.error("Quantidade maior que o estoque disponível!")
                    else:
                        found = False
                        for item in st.session_state.cart:
                            if item['id'] == prod['id']:
                                item['qty'] += qty
                                item['total'] = item['qty'] * item['price']
                                found = True
                                break
                        if not found:
                            st.session_state.cart.append({
                                "id": prod['id'],
                                "ean": prod['ean'],
                                "name": prod['name'],
                                "price": prod['price'],
                                "qty": qty,
                                "total": prod['price'] * qty
                            })
                        st.success("Produto adicionado!")
                        st.rerun()
            elif search_value:
                st.error("Produto não encontrado")

    with col2:
        st.subheader("🛒 Carrinho")

        if not st.session_state.cart:
            st.info("Carrinho vazio")
        else:
            total_venda = 0
            for idx, item in enumerate(st.session_state.cart):
                col_a, col_b = st.columns([4, 1])
                col_a.write(f"**{item['qty']}x** {item['name']} - R$ {item['total']:.2f}")
                if col_b.button("❌", key=f"del_{idx}"):
                    st.session_state.cart.pop(idx)
                    st.rerun()
                total_venda += item['total']

            st.markdown("---")

            discount = st.number_input("Desconto (R$)", min_value=0.0, max_value=float(total_venda), value=0.0, step=0.50)
            final_total = total_venda - discount

            st.markdown(f"### 💰 TOTAL: R$ {final_total:.2f}")

            payment_method = st.selectbox("💳 Forma de Pagamento", ["Dinheiro", "Cartão de Crédito", "Cartão de Débito", "PIX", "Vale Refeição"])

            # Verificar se caixa está aberto
            current_session = get_current_session(st.session_state.username)
            if not current_session:
                st.error("❌ Abra um caixa antes de realizar vendas!")
                st.stop()

            # Cálculo de troco para dinheiro
            payment_amount = 0.0
            change_amount = 0.0

            if payment_method == "Dinheiro":
                payment_amount = st.number_input("💵 Valor Recebido (R$)", min_value=final_total, step=0.01, value=final_total)
                change_amount = calculate_change(final_total, payment_amount)
                if change_amount > 0:
                    st.info(f"🪙 Troco: R$ {change_amount:.2f}")
            else:
                payment_amount = final_total
                with st.expander("💳 Processar Pagamento"):
                    if st.button("🔄 Processar Pagamento", type="secondary"):
                        with st.spinner("Processando pagamento..."):
                            payment_result = process_payment(final_total, payment_method)
                            if payment_result['status'] == 'approved':
                                st.success(f"✅ Pagamento aprovado! TXN: {payment_result['transaction_id']}")
                                st.session_state.payment_approved = True
                            else:
                                st.error("❌ Pagamento rejeitado!")
                                st.session_state.payment_approved = False

            # Cliente (opcional)
            conn = get_connection()
            customers = conn.execute("SELECT id, name FROM customers").fetchall()
            conn.close()
            customer_options = [""] + [f"{c['id']} - {c['name']}" for c in customers]
            selected_customer = st.selectbox("👤 Cliente (opcional)", customer_options)
            customer_id = int(selected_customer.split(" - ")[0]) if selected_customer else None

            # Botão de finalizar venda
            finalize_disabled = (payment_method != "Dinheiro" and not st.session_state.get('payment_approved', False))
            if st.button("✅ Finalizar Venda", type="primary", use_container_width=True, disabled=finalize_disabled):
                if not st.session_state.cart:
                    st.error("Carrinho vazio!")
                elif payment_method != "Dinheiro" and not st.session_state.get('payment_approved', False):
                    st.error("Processar o pagamento antes de finalizar!")
                else:
                    conn = get_connection()
                    cursor = conn.cursor()
                    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    # Inserir venda com dados do caixa
                    cursor.execute("""
                        INSERT INTO sales (timestamp, caixa, register_id, session_id, total, payment_method,
                                         payment_amount, change_amount, discount, customer_id, transaction_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (now, st.session_state.username, current_session['register_id'], current_session['id'],
                          final_total, payment_method, payment_amount, change_amount, discount, customer_id,
                          st.session_state.get('last_transaction_id')))

                    sale_id = cursor.lastrowid

                    # Registrar movimento no caixa
                    if payment_method == "Dinheiro":
                        add_cash_movement(current_session['id'], 'sale', final_total, f'Venda #{sale_id}', payment_method)
                        if change_amount > 0:
                            add_cash_movement(current_session['id'], 'out', change_amount, f'Troco venda #{sale_id}', 'Dinheiro')

                    receipt_text = f"======= SUPERMERCADO PRO =======\n"
                    receipt_text += f"Data: {now}\nCaixa: {st.session_state.username}\nID Venda: {sale_id}\n"
                    if customer_id:
                        customer_name = [c['name'] for c in customers if c['id'] == customer_id][0]
                        receipt_text += f"Cliente: {customer_name}\n"
                    receipt_text += f"Pagamento: {payment_method}\n"
                    if payment_method != "Dinheiro":
                        receipt_text += f"TXN: {st.session_state.get('last_transaction_id', 'N/A')}\n"
                    receipt_text += f"--------------------------------\n"
                    receipt_text += f"QTD  PRODUTO           TOTAL\n"

                    for item in st.session_state.cart:
                        cursor.execute("""
                            INSERT INTO sale_items (sale_id, product_id, product_name, price, quantity, total)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (sale_id, item['id'], item['name'], item['price'], item['qty'], item['total']))
                        cursor.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (item['qty'], item['id']))
                        receipt_text += f"{item['qty']:<4} {item['name'][:15]:<17} R$ {item['total']:.2f}\n"

                    receipt_text += f"--------------------------------\n"
                    if discount > 0:
                        receipt_text += f"SUBTOTAL: R$ {total_venda:.2f}\n"
                        receipt_text += f"DESCONTO: R$ {discount:.2f}\n"
                    receipt_text += f"TOTAL: R$ {final_total:.2f}\n"
                    if payment_method == "Dinheiro":
                        receipt_text += f"RECEBIDO: R$ {payment_amount:.2f}\n"
                        receipt_text += f"TROCO: R$ {change_amount:.2f}\n"
                    receipt_text += f"================================\n"

                    # Log de auditoria
                    log_audit_action(st.session_state.username, "sale_completed", "sales", sale_id)

                    conn.commit()
                    conn.close()

                    # Limpar estado
                    st.session_state.cart = []
                    st.session_state.last_receipt = receipt_text
                    if 'payment_approved' in st.session_state:
                        del st.session_state.payment_approved
                    if 'last_transaction_id' in st.session_state:
                        del st.session_state.last_transaction_id

                    st.success("✅ Venda finalizada com sucesso!")
                    st.rerun()

        if 'last_receipt' in st.session_state:
            st.download_button("📄 Baixar Cupom", st.session_state.last_receipt, file_name=f"cupom_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")

def show_estoque():
    st.title("📦 Gerenciamento de Estoque")

    tab1, tab2, tab3 = st.tabs(["➕ Cadastro/Edição", "📋 Visualizar Estoque", "📊 Relatórios de Estoque"])

    with tab1:
        with st.form("cadastro_prod"):
            st.subheader("Produto")

            col1, col2 = st.columns(2)
            ean = col1.text_input("📱 EAN/Código de Barras", placeholder="7891000100101")
            nome = col2.text_input("📦 Nome do Produto", placeholder="Nome completo")

            col3, col4, col5 = st.columns(3)
            categoria = col3.text_input("🏷️ Categoria", placeholder="Grãos, Massas, etc.")
            marca = col4.text_input("🏢 Marca", placeholder="Tio João")
            unidade = col5.selectbox("⚖️ Unidade", ["UN", "KG", "LT", "PCT", "CX"])

            col6, col7 = st.columns(2)
            preco_custo = col6.number_input("💰 Preço de Custo (R$)", min_value=0.0, format="%.2f")
            preco_venda = col7.number_input("💵 Preço de Venda (R$)", min_value=0.0, format="%.2f")

            col8, col9 = st.columns(2)
            estoque_atual = col8.number_input("📊 Estoque Atual", min_value=0, step=1)
            estoque_minimo = col9.number_input("⚠️ Estoque Mínimo", min_value=0, step=1)

            if st.form_submit_button("💾 Salvar Produto", type="primary"):
                if not ean or not nome:
                    st.error("EAN e Nome são obrigatórios!")
                elif preco_venda <= 0:
                    st.error("Preço de venda deve ser maior que zero!")
                else:
                    conn = get_connection()
                    try:
                        conn.execute('''
                            INSERT INTO products (ean, name, category, brand, price, cost_price, stock, min_stock, unit, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                            ON CONFLICT(ean) DO UPDATE SET
                                name=excluded.name, category=excluded.category, brand=excluded.brand,
                                price=excluded.price, cost_price=excluded.cost_price,
                                stock=excluded.stock, min_stock=excluded.min_stock, unit=excluded.unit,
                                updated_at=CURRENT_TIMESTAMP
                        ''', (ean, nome, categoria, marca, preco_venda, preco_custo, estoque_atual, estoque_minimo, unidade))
                        conn.commit()
                        st.success(f"✅ Produto '{nome}' salvo com sucesso!")
                    except Exception as e:
                        st.error(f"❌ Erro ao salvar: {e}")
                    finally:
                        conn.close()

    with tab2:
        st.subheader("🔍 Filtros e Busca")

        col1, col2, col3 = st.columns(3)
        search_name = col1.text_input("Buscar por nome", placeholder="Nome do produto")
        search_category = col2.selectbox("Categoria", ["Todas"] + get_categories(), index=0)
        search_brand = col3.text_input("Marca", placeholder="Nome da marca")

        # Build query
        query = "SELECT id, ean, name, brand, category, price, cost_price, stock, min_stock, unit FROM products WHERE 1=1"
        params = []

        if search_name:
            query += " AND name LIKE ?"
            params.append(f"%{search_name}%")

        if search_category != "Todas":
            query += " AND category = ?"
            params.append(search_category)

        if search_brand:
            query += " AND brand LIKE ?"
            params.append(f"%{search_brand}%")

        conn = get_connection()
        prods_df = pd.read_sql_query(query, conn, params=params)
        conn.close()

        if not prods_df.empty:
            # Highlight low stock
            def highlight_stock(row):
                if row['stock'] <= row['min_stock']:
                    return ['background-color: #ff4b4b; color: white'] * len(row)
                elif row['stock'] <= row['min_stock'] * 1.5:
                    return ['background-color: #ffa500; color: black'] * len(row)
                else:
                    return [''] * len(row)

            styled_df = prods_df.style.apply(highlight_stock, axis=1)
            st.dataframe(styled_df, use_container_width=True)

            # Export button
            csv = prods_df.to_csv(index=False)
            st.download_button("📥 Exportar CSV", csv, "estoque.csv", "text/csv", use_container_width=True)

            # Low stock alert
            low_stock = prods_df[prods_df['stock'] <= prods_df['min_stock']]
            if not low_stock.empty:
                st.warning(f"⚠️ {len(low_stock)} produtos com estoque crítico!")
                with st.expander("Ver produtos com estoque baixo"):
                    st.dataframe(low_stock[['name', 'stock', 'min_stock']], use_container_width=True)
        else:
            st.info("Nenhum produto encontrado.")

    with tab3:
        st.subheader("📊 Análises de Estoque")

        conn = get_connection()
        prods_df = pd.read_sql_query("SELECT category, COUNT(*) as count, SUM(stock) as total_stock, AVG(price) as avg_price FROM products GROUP BY category", conn)
        conn.close()

        if not prods_df.empty:
            col1, col2 = st.columns(2)

            with col1:
                fig = px.pie(prods_df, values='count', names='category', title='Produtos por Categoria')
                st.plotly_chart(fig, use_container_width=True)

            with col2:
                fig = px.bar(prods_df, x='category', y='total_stock', title='Estoque Total por Categoria')
                st.plotly_chart(fig, use_container_width=True)

def show_clientes():
    st.title("👥 Gerenciamento de Clientes")

    tab1, tab2 = st.tabs(["➕ Novo Cliente", "📋 Lista de Clientes"])

    with tab1:
        with st.form("novo_cliente"):
            st.subheader("Informações do Cliente")

            col1, col2 = st.columns(2)
            nome = col1.text_input("👤 Nome Completo", placeholder="Nome do cliente")
            telefone = col2.text_input("📞 Telefone", placeholder="(11) 99999-9999")

            col3, col4 = st.columns(2)
            email = col3.text_input("📧 Email", placeholder="cliente@email.com")
            endereco = col4.text_input("🏠 Endereço", placeholder="Rua, número, bairro")

            if st.form_submit_button("💾 Salvar Cliente", type="primary"):
                if not nome:
                    st.error("Nome é obrigatório!")
                else:
                    conn = get_connection()
                    try:
                        conn.execute("INSERT INTO customers (name, phone, email, address) VALUES (?, ?, ?, ?)",
                                   (nome, telefone, email, endereco))
                        conn.commit()
                        st.success(f"✅ Cliente '{nome}' cadastrado com sucesso!")
                    except Exception as e:
                        st.error(f"❌ Erro ao salvar: {e}")
                    finally:
                        conn.close()

    with tab2:
        st.subheader("🔍 Buscar Clientes")
        search = st.text_input("Buscar por nome ou telefone", placeholder="Digite para buscar")

        conn = get_connection()
        query = "SELECT * FROM customers"
        if search:
            query += f" WHERE name LIKE '%{search}%' OR phone LIKE '%{search}%'"
        query += " ORDER BY name"

        clientes_df = pd.read_sql_query(query, conn)
        conn.close()

        if not clientes_df.empty:
            st.dataframe(clientes_df, use_container_width=True)
        else:
            st.info("Nenhum cliente encontrado.")

def show_fornecedores():
    st.title("🏢 Gerenciamento de Fornecedores")

    tab1, tab2 = st.tabs(["➕ Novo Fornecedor", "📋 Lista de Fornecedores"])

    with tab1:
        with st.form("novo_fornecedor"):
            st.subheader("Informações do Fornecedor")

            col1, col2 = st.columns(2)
            nome = col1.text_input("🏢 Nome da Empresa", placeholder="Nome do fornecedor")
            contato = col2.text_input("👤 Contato", placeholder="Nome do responsável")

            col3, col4 = st.columns(2)
            telefone = col3.text_input("📞 Telefone", placeholder="(11) 99999-9999")
            email = col4.text_input("📧 Email", placeholder="fornecedor@email.com")

            endereco = st.text_input("🏠 Endereço", placeholder="Endereço completo")

            if st.form_submit_button("💾 Salvar Fornecedor", type="primary"):
                if not nome:
                    st.error("Nome é obrigatório!")
                else:
                    conn = get_connection()
                    try:
                        conn.execute("INSERT INTO suppliers (name, contact, phone, email, address) VALUES (?, ?, ?, ?, ?)",
                                   (nome, contato, telefone, email, endereco))
                        conn.commit()
                        st.success(f"✅ Fornecedor '{nome}' cadastrado com sucesso!")
                    except Exception as e:
                        st.error(f"❌ Erro ao salvar: {e}")
                    finally:
                        conn.close()

    with tab2:
        st.subheader("🔍 Buscar Fornecedores")
        search = st.text_input("Buscar por nome ou contato", placeholder="Digite para buscar")

        conn = get_connection()
        query = "SELECT * FROM suppliers"
        if search:
            query += f" WHERE name LIKE '%{search}%' OR contact LIKE '%{search}%'"
        query += " ORDER BY name"

        fornecedores_df = pd.read_sql_query(query, conn)
        conn.close()

        if not fornecedores_df.empty:
            st.dataframe(fornecedores_df, use_container_width=True)
        else:
            st.info("Nenhum fornecedor encontrado.")

def show_relatorios():
    st.title("📊 Relatórios e Análises")

    tab1, tab2, tab3, tab4 = st.tabs(["💰 Vendas", "📦 Estoque", "👥 Clientes", "📈 Financeiro"])

    with tab1:
        st.subheader("Relatórios de Vendas")

        # Filtros
        col1, col2, col3 = st.columns(3)
        start_date = col1.date_input("Data Inicial", datetime.date.today() - datetime.timedelta(days=30))
        end_date = col2.date_input("Data Final", datetime.date.today())
        payment_filter = col3.selectbox("Forma de Pagamento", ["Todas", "Dinheiro", "Cartão de Crédito", "Cartão de Débito", "PIX", "Vale Refeição"])

        conn = get_connection()
        query = f"SELECT * FROM sales WHERE date(timestamp) BETWEEN '{start_date}' AND '{end_date}'"
        if payment_filter != "Todas":
            query += f" AND payment_method = '{payment_filter}'"
        query += " ORDER BY timestamp DESC"

        sales_df = pd.read_sql_query(query, conn)
        conn.close()

        if not sales_df.empty:
            # Métricas
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Vendas", f"R$ {sales_df['total'].sum():.2f}")
            col2.metric("Nº de Vendas", len(sales_df))
            col3.metric("Ticket Médio", f"R$ {sales_df['total'].mean():.2f}")
            col4.metric("Maior Venda", f"R$ {sales_df['total'].max():.2f}")

            # Gráfico de vendas por dia
            sales_df['date'] = pd.to_datetime(sales_df['timestamp']).dt.date
            daily_sales = sales_df.groupby('date')['total'].sum().reset_index()

            fig = px.line(daily_sales, x='date', y='total', title='Vendas Diárias')
            fig.update_xaxes(title="Data")
            fig.update_yaxes(title="Valor (R$)")
            st.plotly_chart(fig, use_container_width=True)

            # Vendas por forma de pagamento
            payment_dist = sales_df['payment_method'].value_counts()
            fig = px.pie(values=payment_dist.values, names=payment_dist.index, title='Vendas por Forma de Pagamento')
            st.plotly_chart(fig, use_container_width=True)

            # Tabela detalhada
            st.subheader("Detalhes das Vendas")
            st.dataframe(sales_df, use_container_width=True)

            # Export
            csv = sales_df.to_csv(index=False)
            st.download_button("📥 Exportar Vendas", csv, "vendas.csv", "text/csv", use_container_width=True)
        else:
            st.info("Nenhuma venda encontrada no período.")

    with tab2:
        st.subheader("Relatórios de Estoque")

        conn = get_connection()
        prods_df = pd.read_sql_query("SELECT * FROM products", conn)
        conn.close()

        if not prods_df.empty:
            # Métricas
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Produtos", len(prods_df))
            col2.metric("Valor Total Estoque", f"R$ {(prods_df['price'] * prods_df['stock']).sum():.2f}")
            col3.metric("Produtos Baixo Estoque", len(prods_df[prods_df['stock'] <= prods_df['min_stock']]))

            # Gráfico por categoria
            cat_summary = prods_df.groupby('category').agg({
                'id': 'count',
                'stock': 'sum',
                'price': lambda x: (x * prods_df.loc[x.index, 'stock']).sum()
            }).reset_index()
            cat_summary.columns = ['Categoria', 'Produtos', 'Estoque Total', 'Valor Total']

            fig = px.bar(cat_summary, x='Categoria', y='Valor Total', title='Valor em Estoque por Categoria')
            st.plotly_chart(fig, use_container_width=True)

            # Produtos mais vendidos (último mês)
            conn = get_connection()
            top_products = pd.read_sql_query("""
                SELECT p.name, SUM(si.quantity) as total_sold, SUM(si.total) as revenue
                FROM sale_items si
                JOIN sales s ON si.sale_id = s.id
                JOIN products p ON si.product_id = p.id
                WHERE date(s.timestamp) >= date('now', '-30 days')
                GROUP BY p.id, p.name
                ORDER BY total_sold DESC
                LIMIT 10
            """, conn)
            conn.close()

            if not top_products.empty:
                fig = px.bar(top_products, x='name', y='total_sold', title='Produtos Mais Vendidos (30 dias)')
                fig.update_xaxes(title="Produto")
                fig.update_yaxes(title="Quantidade Vendida")
                st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.subheader("Relatórios de Clientes")

        conn = get_connection()
        # Clientes com mais compras
        top_customers = pd.read_sql_query("""
            SELECT c.name, COUNT(s.id) as purchases, SUM(s.total) as total_spent
            FROM customers c
            LEFT JOIN sales s ON c.id = s.customer_id
            GROUP BY c.id, c.name
            ORDER BY total_spent DESC
            LIMIT 10
        """, conn)
        conn.close()

        if not top_customers.empty:
            fig = px.bar(top_customers, x='name', y='total_spent', title='Clientes por Valor Gasto')
            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(top_customers, use_container_width=True)

    with tab4:
        st.subheader("Análise Financeira")

        conn = get_connection()
        sales_df = pd.read_sql_query("SELECT * FROM sales", conn)
        prods_df = pd.read_sql_query("SELECT * FROM products", conn)
        conn.close()

        if not sales_df.empty and not prods_df.empty:
            # Receita total
            total_revenue = sales_df['total'].sum()

            # Custo total dos produtos vendidos
            sold_items = pd.read_sql_query("""
                SELECT si.product_id, SUM(si.quantity) as qty_sold
                FROM sale_items si
                GROUP BY si.product_id
            """, conn)

            total_cost = 0
            for _, row in sold_items.iterrows():
                prod = prods_df[prods_df['id'] == row['product_id']]
                if not prod.empty:
                    cost = prod['cost_price'].iloc[0] * row['qty_sold']
                    total_cost += cost

            profit = total_revenue - total_cost

            col1, col2, col3 = st.columns(3)
            col1.metric("💰 Receita Total", f"R$ {total_revenue:.2f}")
            col2.metric("💸 Custo Total", f"R$ {total_cost:.2f}")
            col3.metric("📈 Lucro", f"R$ {profit:.2f}")

def show_config():
    st.title("⚙️ Configurações")

    tab1, tab2, tab3 = st.tabs(["👤 Usuários", "💾 Backup", "🗑️ Limpeza"])

    with tab1:
        st.subheader("Gerenciamento de Usuários")

        if st.session_state.role == "admin":
            # Listar usuários
            conn = get_connection()
            users_df = pd.read_sql_query("SELECT username, role, created_at FROM users", conn)
            conn.close()

            st.dataframe(users_df, use_container_width=True)

            # Adicionar novo usuário
            with st.expander("➕ Adicionar Novo Usuário"):
                with st.form("novo_usuario"):
                    col1, col2, col3 = st.columns(3)
                    new_username = col1.text_input("Usuário")
                    new_password = col2.text_input("Senha", type="password")
                    new_role = col3.selectbox("Função", ["caixa", "admin"])

                    if st.form_submit_button("Criar Usuário"):
                        if new_username and new_password:
                            hashed = hash_password(new_password)
                            conn = get_connection()
                            try:
                                conn.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                                           (new_username, hashed, new_role))
                                conn.commit()
                                st.success("Usuário criado!")
                            except sqlite3.IntegrityError:
                                st.error("Usuário já existe!")
                            finally:
                                conn.close()
                        else:
                            st.error("Preencha todos os campos")
        else:
            st.warning("Apenas administradores podem gerenciar usuários.")

    with tab2:
        st.subheader("Backup e Restauração")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("📤 Fazer Backup", type="primary"):
                # Criar backup do banco
                backup_name = f"backup_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                import shutil
                shutil.copy(DB_NAME, backup_name)
                st.success(f"Backup criado: {backup_name}")

                # Download do backup
                with open(backup_name, "rb") as f:
                    st.download_button("📥 Baixar Backup", f, backup_name)

        with col2:
            uploaded_file = st.file_uploader("📁 Restaurar Backup", type=['db'])
            if uploaded_file is not None and st.button("🔄 Restaurar"):
                with open(DB_NAME, "wb") as f:
                    f.write(uploaded_file.getvalue())
                st.success("Backup restaurado! Reinicie o aplicativo.")

    with tab3:
        st.subheader("Limpeza de Dados")

        st.warning("⚠️ Operações irreversíveis!")

        if st.session_state.role == "admin":
            col1, col2 = st.columns(2)

            with col1:
                if st.button("🗑️ Limpar Vendas Antigas (90+ dias)", type="secondary"):
                    conn = get_connection()
                    cutoff = (datetime.datetime.now() - datetime.timedelta(days=90)).strftime("%Y-%m-%d")
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM sale_items WHERE sale_id IN (SELECT id FROM sales WHERE date(timestamp) < ?)", (cutoff,))
                    deleted_sales = cursor.execute("DELETE FROM sales WHERE date(timestamp) < ?", (cutoff,)).rowcount
                    conn.commit()
                    conn.close()
                    st.success(f"{deleted_sales} vendas antigas removidas.")

            with col2:
                if st.button("🗑️ Limpar Clientes Inativos", type="secondary"):
                    # Clientes sem vendas nos últimos 6 meses
                    conn = get_connection()
                    cutoff = (datetime.datetime.now() - datetime.timedelta(days=180)).strftime("%Y-%m-%d")
                    cursor = conn.cursor()
                    deleted = cursor.execute("""
                        DELETE FROM customers
                        WHERE id NOT IN (
                            SELECT DISTINCT customer_id FROM sales
                            WHERE customer_id IS NOT NULL AND date(timestamp) >= ?
                        )
                    """, (cutoff,)).rowcount
                    conn.commit()
                    conn.close()
                    st.success(f"{deleted} clientes inativos removidos.")
        else:
            st.warning("Apenas administradores podem fazer limpeza de dados.")

def show_caixa():
    st.title("💰 Controle de Caixa")

    tab1, tab2, tab3, tab4 = st.tabs(["🔓 Abertura/Fechamento", "📈 Movimentações", "💵 Balanço", "📋 Histórico"])

    with tab1:
        st.subheader("Abertura e Fechamento de Caixa")

        # Verificar se usuário já tem sessão aberta
        current_session = get_current_session(st.session_state.username)

        if current_session:
            st.success(f"✅ Caixa {current_session['register_name']} aberto desde {current_session['opened_at']}")

            # Mostrar saldo atual
            conn = get_connection()
            movements = pd.read_sql_query("""
                SELECT type, amount FROM cash_movements WHERE session_id = ?
            """, conn, params=(current_session['id'],))
            conn.close()

            current_balance = current_session['opening_balance']
            for _, movement in movements.iterrows():
                if movement['type'] in ['in', 'sale']:
                    current_balance += movement['amount']
                elif movement['type'] in ['out', 'refund']:
                    current_balance -= movement['amount']

            st.metric("💰 Saldo Atual", f"R$ {current_balance:.2f}")

            # Fechar caixa
            with st.expander("🔒 Fechar Caixa"):
                actual_balance = st.number_input("Saldo Real Contado (R$)", min_value=0.0, step=0.01)
                notes = st.text_area("Observações", placeholder="Observações sobre o fechamento...")

                if st.button("🔒 Fechar Caixa", type="primary"):
                    expected_balance = close_cash_session(current_session['id'], actual_balance, notes)
                    difference = actual_balance - expected_balance

                    if abs(difference) < 0.01:  # Tolerância de 1 centavo
                        st.success("✅ Caixa fechado com sucesso!")
                        log_audit_action(st.session_state.username, "close_cash_register",
                                       "cash_sessions", current_session['id'],
                                       {"status": "open"}, {"status": "closed"})
                    else:
                        st.warning(f"⚠️ Diferença de R$ {difference:.2f} entre saldo esperado e real")
                        st.info("Caixa fechado, mas verifique a diferença.")

                    st.rerun()
        else:
            # Abrir caixa
            available_registers = get_available_cash_registers()

            if not available_registers:
                st.warning("❌ Nenhum caixa disponível para abertura")
            else:
                st.subheader("🔓 Abrir Novo Caixa")

                selected_register = st.selectbox("Selecione o Caixa",
                                               [f"{r['id']} - {r['name']}" for r in available_registers])
                opening_balance = st.number_input("Fundo de Caixa (R$)", min_value=0.0, step=0.01)

                if st.button("🔓 Abrir Caixa", type="primary"):
                    register_id = int(selected_register.split(" - ")[0])
                    session_id = open_cash_session(register_id, st.session_state.username, opening_balance)
                    log_audit_action(st.session_state.username, "open_cash_register",
                                   "cash_sessions", session_id)
                    st.success("✅ Caixa aberto com sucesso!")
                    st.rerun()

    with tab2:
        st.subheader("Movimentações do Dia")

        current_session = get_current_session(st.session_state.username)
        if current_session:
            # Adicionar movimentação
            with st.expander("➕ Nova Movimentação"):
                col1, col2 = st.columns(2)
                movement_type = col1.selectbox("Tipo", ["in", "out"], format_func=lambda x: "Entrada" if x == "in" else "Saída")
                amount = col2.number_input("Valor (R$)", min_value=0.01, step=0.01)
                description = st.text_input("Descrição", placeholder="Motivo da movimentação")
                payment_method = st.selectbox("Forma de Pagamento", ["Dinheiro", "Cartão", "PIX", "Outros"])

                if st.button("💾 Registrar Movimentação"):
                    add_cash_movement(current_session['id'], movement_type, amount, description, payment_method)
                    log_audit_action(st.session_state.username, f"cash_movement_{movement_type}",
                                   "cash_movements", None, None, {"amount": amount, "description": description})
                    st.success("✅ Movimentação registrada!")
                    st.rerun()

            # Listar movimentações
            conn = get_connection()
            movements_df = pd.read_sql_query("""
                SELECT type, amount, description, payment_method, timestamp
                FROM cash_movements
                WHERE session_id = ?
                ORDER BY timestamp DESC
            """, conn, params=(current_session['id'],))
            conn.close()

            if not movements_df.empty:
                movements_df['type'] = movements_df['type'].map({'in': 'Entrada', 'out': 'Saída', 'sale': 'Venda', 'refund': 'Reembolso'})
                st.dataframe(movements_df, use_container_width=True)
            else:
                st.info("Nenhuma movimentação registrada hoje.")
        else:
            st.warning("Abra um caixa primeiro para ver as movimentações.")

    with tab3:
        st.subheader("Balanço de Caixa")

        # Filtros
        col1, col2 = st.columns(2)
        start_date = col1.date_input("Data Inicial", datetime.date.today() - datetime.timedelta(days=30))
        end_date = col2.date_input("Data Final", datetime.date.today())

        conn = get_connection()
        balance_df = pd.read_sql_query("""
            SELECT cs.*, cr.name as register_name, u.username
            FROM cash_sessions cs
            JOIN cash_registers cr ON cs.register_id = cr.id
            LEFT JOIN users u ON cs.user_id = u.username
            WHERE date(cs.opened_at) BETWEEN ? AND ?
            ORDER BY cs.opened_at DESC
        """, conn, params=(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")))
        conn.close()

        if not balance_df.empty:
            # Calcular diferenças
            balance_df['difference'] = balance_df['actual_closing_balance'] - balance_df['expected_closing_balance']
            balance_df['status_icon'] = balance_df['difference'].apply(
                lambda x: "✅" if abs(x) < 0.01 else "⚠️"
            )

            st.dataframe(balance_df[['register_name', 'username', 'opened_at', 'closed_at',
                                   'opening_balance', 'expected_closing_balance', 'actual_closing_balance',
                                   'difference', 'status_icon']], use_container_width=True)

            # Resumo
            total_sessions = len(balance_df)
            balanced_sessions = len(balance_df[abs(balance_df['difference']) < 0.01])
            total_difference = balance_df['difference'].sum()

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Sessões", total_sessions)
            col2.metric("Sessões Corretas", balanced_sessions)
            col3.metric("Diferença Total", f"R$ {total_difference:.2f}")
            col4.metric("Taxa de Acerto", f"{(balanced_sessions/total_sessions*100):.1f}%")
        else:
            st.info("Nenhuma sessão de caixa encontrada no período.")

    with tab4:
        st.subheader("Histórico de Sessões")

        conn = get_connection()
        history_df = pd.read_sql_query("""
            SELECT cs.*, cr.name as register_name
            FROM cash_sessions cs
            JOIN cash_registers cr ON cs.register_id = cr.id
            ORDER BY cs.opened_at DESC
            LIMIT 100
        """, conn)
        conn.close()

        if not history_df.empty:
            st.dataframe(history_df, use_container_width=True)
        else:
            st.info("Nenhuma sessão registrada.")

def show_auditoria():
    st.title("🔐 Auditoria e Logs")

    if st.session_state.role != "admin":
        st.warning("Apenas administradores podem acessar auditoria.")
        return

    tab1, tab2, tab3 = st.tabs(["📋 Log de Ações", "💳 Transações de Pagamento", "📊 Estatísticas"])

    with tab1:
        st.subheader("Log de Auditoria")

        # Filtros
        col1, col2, col3 = st.columns(3)
        user_filter = col1.selectbox("Usuário", ["Todos"] + get_all_users())
        action_filter = col2.selectbox("Ação", ["Todas", "login", "logout", "open_cash_register", "close_cash_register",
                                              "cash_movement_in", "cash_movement_out", "sale_completed", "product_updated"])
        days = col3.selectbox("Período", [7, 30, 90, 365], format_func=lambda x: f"Últimos {x} dias")

        # Query
        query = "SELECT * FROM audit_log WHERE 1=1"
        params = []

        if user_filter != "Todos":
            query += " AND user_id = ?"
            params.append(user_filter)

        if action_filter != "Todas":
            query += " AND action = ?"
            params.append(action_filter)

        query += " AND date(timestamp) >= date('now', '-{} days')".format(days)
        query += " ORDER BY timestamp DESC LIMIT 1000"

        conn = get_connection()
        audit_df = pd.read_sql_query(query, conn, params=params)
        conn.close()

        if not audit_df.empty:
            # Formatar dados
            audit_df['timestamp'] = pd.to_datetime(audit_df['timestamp']).dt.strftime('%d/%m/%Y %H:%M:%S')
            audit_df['action'] = audit_df['action'].map({
                'login': 'Login',
                'logout': 'Logout',
                'open_cash_register': 'Abertura de Caixa',
                'close_cash_register': 'Fechamento de Caixa',
                'cash_movement_in': 'Entrada de Dinheiro',
                'cash_movement_out': 'Saída de Dinheiro',
                'sale_completed': 'Venda Realizada',
                'product_updated': 'Produto Atualizado'
            }).fillna(audit_df['action'])

            st.dataframe(audit_df[['timestamp', 'user_id', 'action', 'table_name', 'record_id']], use_container_width=True)

            # Export
            csv = audit_df.to_csv(index=False)
            st.download_button("📥 Exportar Logs", csv, "audit_log.csv", "text/csv", use_container_width=True)
        else:
            st.info("Nenhum registro encontrado.")

    with tab2:
        st.subheader("Transações de Pagamento")

        # Filtros
        col1, col2 = st.columns(2)
        status_filter = col1.selectbox("Status", ["Todos", "approved", "declined", "pending", "cancelled"])
        payment_filter = col2.selectbox("Método", ["Todos", "Dinheiro", "Cartão de Crédito", "Cartão de Débito", "PIX", "Vale Refeição"])

        conn = get_connection()
        query = "SELECT pt.*, s.timestamp as sale_timestamp FROM payment_transactions pt LEFT JOIN sales s ON pt.sale_id = s.id WHERE 1=1"
        params = []

        if status_filter != "Todos":
            query += " AND pt.status = ?"
            params.append(status_filter)

        if payment_filter != "Todos":
            query += " AND pt.payment_method = ?"
            params.append(payment_filter)

        query += " ORDER BY pt.timestamp DESC LIMIT 500"

        transactions_df = pd.read_sql_query(query, conn, params=params)
        conn.close()

        if not transactions_df.empty:
            transactions_df['status'] = transactions_df['status'].map({
                'approved': 'Aprovado',
                'declined': 'Rejeitado',
                'pending': 'Pendente',
                'cancelled': 'Cancelado'
            })

            st.dataframe(transactions_df[['transaction_id', 'payment_method', 'amount', 'status', 'timestamp', 'sale_timestamp']], use_container_width=True)

            # Estatísticas
            approved_count = len(transactions_df[transactions_df['status'] == 'Aprovado'])
            total_amount = transactions_df[transactions_df['status'] == 'Aprovado']['amount'].sum()

            col1, col2, col3 = st.columns(3)
            col1.metric("Transações Aprovadas", approved_count)
            col2.metric("Valor Total Aprovado", f"R$ {total_amount:.2f}")
            col3.metric("Taxa de Aprovação", f"{(approved_count/len(transactions_df)*100):.1f}%")
        else:
            st.info("Nenhuma transação encontrada.")

    with tab3:
        st.subheader("Estatísticas de Auditoria")

        conn = get_connection()

        # Estatísticas gerais
        total_actions = conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
        total_transactions = conn.execute("SELECT COUNT(*) FROM payment_transactions").fetchone()[0]
        approved_transactions = conn.execute("SELECT COUNT(*) FROM payment_transactions WHERE status = 'approved'").fetchone()[0]

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Ações Auditadas", total_actions)
        col2.metric("Transações Processadas", total_transactions)
        col3.metric("Transações Aprovadas", approved_transactions)
        col4.metric("Taxa de Aprovação", f"{(approved_transactions/total_transactions*100 if total_transactions > 0 else 0):.1f}%")

        # Ações por usuário
        user_actions = pd.read_sql_query("""
            SELECT user_id, action, COUNT(*) as count
            FROM audit_log
            GROUP BY user_id, action
            ORDER BY count DESC
            LIMIT 20
        """, conn)

        if not user_actions.empty:
            fig = px.bar(user_actions, x='user_id', y='count', color='action', title='Ações por Usuário')
            st.plotly_chart(fig, use_container_width=True)

        conn.close()

# --- UTILITY FUNCTIONS ---
def get_all_users():
    conn = get_connection()
    users = conn.execute("SELECT username FROM users ORDER BY username").fetchall()
    conn.close()
    return [user['username'] for user in users]

if __name__ == "__main__":
    main()
