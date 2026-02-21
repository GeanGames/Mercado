import streamlit as st
import sqlite3
import pandas as pd
import datetime
import os

# --- DATABASE SETUP ---
DB_NAME = 'market.db'

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # Products table with more details
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ean TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            brand TEXT,
            price REAL NOT NULL,
            cost_price REAL,
            stock INTEGER DEFAULT 0,
            min_stock INTEGER DEFAULT 0,
            unit TEXT DEFAULT 'UN'
        )
    ''')
    
    # Sales table with payment method
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            caixa TEXT NOT NULL,
            total REAL NOT NULL,
            payment_method TEXT NOT NULL,
            discount REAL DEFAULT 0
        )
    ''')
    
    # Sale Items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER,
            product_name TEXT,
            price REAL,
            quantity INTEGER,
            total REAL,
            FOREIGN KEY (sale_id) REFERENCES sales (id)
        )
    ''')
    
    # Check if we need to migrate columns (simple check)
    cursor.execute("PRAGMA table_info(products)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'category' not in columns:
        cursor.execute("ALTER TABLE products ADD COLUMN category TEXT")
        cursor.execute("ALTER TABLE products ADD COLUMN brand TEXT")
        cursor.execute("ALTER TABLE products ADD COLUMN cost_price REAL")
        cursor.execute("ALTER TABLE products ADD COLUMN min_stock INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE products ADD COLUMN unit TEXT DEFAULT 'UN'")
    
    cursor.execute("PRAGMA table_info(sales)")
    sales_columns = [col[1] for col in cursor.fetchall()]
    if 'payment_method' not in sales_columns:
        cursor.execute("ALTER TABLE sales ADD COLUMN payment_method TEXT DEFAULT 'Dinheiro'")
        cursor.execute("ALTER TABLE sales ADD COLUMN discount REAL DEFAULT 0")

    # Initial data if empty
    cursor.execute("SELECT count(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO users VALUES (?, ?, ?)", ("admin", "admin123", "admin"))
        cursor.execute("INSERT INTO users VALUES (?, ?, ?)", ("caixa1", "1234", "caixa"))
        
        products = [
            ("7891000100101", "Arroz 5kg", "Grãos", "Tio João", 25.50, 18.00, 100, 10, "PCT"),
            ("7891000100202", "Feijao 1kg", "Grãos", "Camil", 8.90, 6.00, 50, 5, "PCT"),
            ("7891000100303", "Macarrao 500g", "Massas", "Adria", 4.50, 3.00, 200, 20, "UN"),
            ("7891000100404", "Oleo de Soja", "Mercearia", "Liza", 6.80, 4.50, 80, 15, "UN"),
            ("7891000100505", "Cafe 500g", "Matinais", "Pilão", 18.90, 12.00, 40, 10, "UN")
        ]
        cursor.executemany("INSERT OR IGNORE INTO products (ean, name, category, brand, price, cost_price, stock, min_stock, unit) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", products)
        
    conn.commit()
    conn.close()

# --- APP LOGIC ---
st.set_page_config(page_title="Supermercado Pro", layout="wide")
init_db()

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""

if not st.session_state.logged_in:
    st.title("🏪 Login - Supermercado Pro")
    username = st.text_input("Usuário")
    password = st.text_input("Senha", type="password")
    
    if st.button("Entrar", type="primary"):
        conn = get_connection()
        user = conn.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password)).fetchone()
        conn.close()
        
        if user:
            st.session_state.logged_in = True
            st.session_state.username = username
            st.rerun()
        else:
            st.error("Credenciais inválidas")
else:
    st.sidebar.title(f"👤 Operador: {st.session_state.username}")
    if st.sidebar.button("Sair"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()
    
    menu = st.sidebar.radio("Navegação", ["🛒 Caixa (PDV)", "📦 Estoque/Cadastro", "📊 Histórico/Vendas"])
    
    if menu == "🛒 Caixa (PDV)":
        st.title("Ponto de Venda")
        
        if 'cart' not in st.session_state:
            st.session_state.cart = []
            
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Bipar Produto (EAN)")
            ean_input = st.text_input("EAN / Código de Barras", placeholder="Ex: 7891000100101", key="ean_field")
            
            if ean_input:
                conn = get_connection()
                prod = conn.execute("SELECT * FROM products WHERE ean = ?", (ean_input,)).fetchone()
                conn.close()
                
                if prod:
                    st.info(f"**{prod['name']}** - {prod['brand']} | R$ {prod['price']:.2f}")
                    qty = st.number_input("Qtd", min_value=1, value=1, step=1)
                    if st.button("Adicionar ao Carrinho"):
                        found = False
                        for item in st.session_state.cart:
                            if item['ean'] == prod['ean']:
                                item['qty'] += qty
                                item['total'] = item['qty'] * item['price']
                                found = True
                                break
                        if not found:
                            st.session_state.cart.append({
                                "ean": prod['ean'],
                                "name": prod['name'],
                                "price": prod['price'],
                                "qty": qty,
                                "total": prod['price'] * qty
                            })
                        st.success("Adicionado!")
                        st.rerun()
                else:
                    st.error("Produto não encontrado")

        with col2:
            st.subheader("🛒 Carrinho")
            total_venda = 0
            if not st.session_state.cart:
                st.write("Carrinho vazio")
            else:
                for idx, item in enumerate(st.session_state.cart):
                    c1, c2 = st.columns([4, 1])
                    c1.write(f"**{item['qty']}x** {item['name']} - R$ {item['total']:.2f}")
                    if c2.button("❌", key=f"del_{idx}"):
                        st.session_state.cart.pop(idx)
                        st.rerun()
                    total_venda += item['total']
                
                st.markdown("---")
                
                discount = st.number_input("Desconto (R$)", min_value=0.0, max_value=float(total_venda), value=0.0, step=0.50)
                final_total = total_venda - discount
                
                st.markdown(f"### TOTAL: R$ {final_total:.2f}")
                
                payment_method = st.selectbox("Forma de Pagamento", ["Dinheiro", "Cartão de Crédito", "Cartão de Débito", "PIX", "Vale Refeição"])
                
                if st.button("Finalizar Venda", type="primary", use_container_width=True):
                    conn = get_connection()
                    cursor = conn.cursor()
                    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    cursor.execute("INSERT INTO sales (timestamp, caixa, total, payment_method, discount) VALUES (?, ?, ?, ?, ?)", 
                                   (now, st.session_state.username, final_total, payment_method, discount))
                    sale_id = cursor.lastrowid
                    
                    receipt_text = f"======= SUPERMERCADO PRO =======\n"
                    receipt_text += f"Data: {now}\nCaixa: {st.session_state.username}\nID Venda: {sale_id}\n"
                    receipt_text += f"Pagamento: {payment_method}\n"
                    receipt_text += f"--------------------------------\n"
                    receipt_text += f"QTD  PRODUTO           TOTAL\n"
                    
                    for item in st.session_state.cart:
                        cursor.execute("INSERT INTO sale_items (sale_id, product_name, price, quantity, total) VALUES (?, ?, ?, ?, ?)",
                                       (sale_id, item['name'], item['price'], item['qty'], item['total']))
                        cursor.execute("UPDATE products SET stock = stock - ? WHERE ean = ?", (item['qty'], item['ean']))
                        receipt_text += f"{item['qty']:<4} {item['name'][:15]:<17} R$ {item['total']:.2f}\n"
                    
                    receipt_text += f"--------------------------------\n"
                    if discount > 0:
                        receipt_text += f"SUBTOTAL: R$ {total_venda:.2f}\n"
                        receipt_text += f"DESCONTO: R$ {discount:.2f}\n"
                    receipt_text += f"TOTAL PAGO: R$ {final_total:.2f}\n"
                    receipt_text += f"================================\n"
                    
                    conn.commit()
                    conn.close()
                    
                    st.session_state.cart = []
                    st.session_state.last_receipt = receipt_text
                    st.success("Venda Finalizada!")
                    st.rerun()
            
            if 'last_receipt' in st.session_state:
                st.download_button("Baixar Cupom", st.session_state.last_receipt, file_name=f"cupom_{datetime.datetime.now().strftime('%H%M%S')}.txt")

    elif menu == "📦 Estoque/Cadastro":
        st.title("Gerenciamento de Itens")
        
        tab1, tab2 = st.tabs(["Novo / Editar", "Visualizar Estoque"])
        
        with tab1:
            with st.form("cadastro_prod"):
                col_a, col_b = st.columns(2)
                ean = col_a.text_input("EAN (Código de Barras)")
                nome = col_b.text_input("Nome do Produto")
                
                col_c, col_d, col_e = st.columns(3)
                categoria = col_c.text_input("Categoria")
                marca = col_d.text_input("Marca")
                unidade = col_e.selectbox("Unidade", ["UN", "KG", "LT", "PCT", "CX"])
                
                col_f, col_g = st.columns(2)
                preco_custo = col_f.number_input("Preço de Custo (R$)", min_value=0.0, format="%.2f")
                preco_venda = col_g.number_input("Preço de Venda (R$)", min_value=0.0, format="%.2f")
                
                col_h, col_i = st.columns(2)
                estoque_atual = col_h.number_input("Estoque Atual", min_value=0, step=1)
                estoque_minimo = col_i.number_input("Estoque Mínimo (Alerta)", min_value=0, step=1)
                
                if st.form_submit_button("Salvar Produto"):
                    if not ean or not nome:
                        st.error("EAN e Nome são obrigatórios")
                    else:
                        conn = get_connection()
                        try:
                            conn.execute('''
                                INSERT INTO products (ean, name, category, brand, price, cost_price, stock, min_stock, unit) 
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                                ON CONFLICT(ean) DO UPDATE SET 
                                    name=excluded.name, category=excluded.category, brand=excluded.brand, 
                                    price=excluded.price, cost_price=excluded.cost_price, 
                                    stock=excluded.stock, min_stock=excluded.min_stock, unit=excluded.unit
                            ''', (ean, nome, categoria, marca, preco_venda, preco_custo, estoque_atual, estoque_minimo, unidade))
                            conn.commit()
                            st.success(f"Produto {nome} salvo!")
                        except Exception as e:
                            st.error(f"Erro ao salvar: {e}")
                        finally:
                            conn.close()

        with tab2:
            st.subheader("Filtros")
            search = st.text_input("Buscar por nome ou marca")
            
            conn = get_connection()
            query = "SELECT ean, name, brand, category, price, stock, min_stock, unit FROM products"
            if search:
                query += f" WHERE name LIKE '%{search}%' OR brand LIKE '%{search}%'"
            
            prods_df = pd.read_sql_query(query, conn)
            conn.close()
            
            # Highlight low stock
            def highlight_stock(s):
                return ['background-color: #ff4b4b; color: white' if s.stock <= s.min_stock else '' for _ in s]
            
            st.dataframe(prods_df, use_container_width=True)
            
            low_stock = prods_df[prods_df['stock'] <= prods_df['min_stock']]
            if not low_stock.empty:
                st.warning(f"⚠️ {len(low_stock)} itens com estoque baixo ou crítico!")

    elif menu == "📊 Histórico/Vendas":
        st.title("Relatórios e Dashboards")
        
        conn = get_connection()
        sales_df = pd.read_sql_query("SELECT * FROM sales ORDER BY id DESC", conn)
        
        if not sales_df.empty:
            st.write("### Resumo Geral")
            c1, c2, c3 = st.columns(3)
            c1.metric("Vendas Totais", f"R$ {sales_df['total'].sum():.2f}")
            c2.metric("Nº de Vendas", len(sales_df))
            c3.metric("Ticket Médio", f"R$ {(sales_df['total'].mean()):.2f}")
            
            st.write("### Vendas por Forma de Pagamento")
            pay_dist = sales_df['payment_method'].value_counts()
            st.bar_chart(pay_dist)
            
            st.write("### Últimas Transações")
            st.dataframe(sales_df, use_container_width=True)
        else:
            st.info("Nenhuma venda registrada.")
        conn.close()
