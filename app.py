
import streamlit as st
import sqlite3
from datetime import datetime

st.set_page_config(
    page_title="Restaurant Saleh POS",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB = "restaurant_saleh.db"

st.markdown("""
<style>
.stApp {
    direction: rtl;
}
.block-container {
    max-width: 100%;
    padding: 1rem 1.5rem;
}
html, body, p, label, div {
    font-size: 17px;
}
h1 {font-size: 34px !important;}
h2 {font-size: 27px !important;}
h3 {font-size: 22px !important;}
.stButton button {
    min-height: 85px;
    font-size: 19px;
    font-weight: bold;
    border-radius: 12px;
    width: 100%;
}
[data-testid="stMetric"] {
    padding: 16px;
    border-radius: 12px;
}
section[data-testid="stSidebar"] {
    min-width: 230px;
}
</style>
""", unsafe_allow_html=True)


def connect():
    return sqlite3.connect(DB)


def initialize():
    con = connect()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        category TEXT,
        price REAL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer TEXT,
        total REAL,
        payment TEXT,
        created TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS items(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        name TEXT,
        price REAL,
        qty INTEGER,
        subtotal REAL
    )
    """)

    con.commit()
    con.close()


initialize()

if "cart" not in st.session_state:
    st.session_state.cart = {}

if "page" not in st.session_state:
    st.session_state.page = "الرئيسية"

if "currency" not in st.session_state:
    st.session_state.currency = "USD"


def products():
    con = connect()
    rows = con.execute(
        "SELECT id,name,category,price FROM products ORDER BY name"
    ).fetchall()
    con.close()
    return rows


def fmt(value):
    if st.session_state.currency == "LBP":
        return f"{value:,.0f} ل.ل"
    return f"{value:,.2f} $"


def go(page):
    st.session_state.page = page


# SIDEBAR

st.sidebar.title("🍽️ SALEH POS")
st.sidebar.caption("Restaurant Management")

st.sidebar.divider()

for name, icon in [
    ("الرئيسية", "🏠"),
    ("الطلبات", "🛒"),
    ("الأصناف", "🍔"),
    ("الفواتير", "🧾"),
    ("المبيعات", "💰"),
    ("الإعدادات", "⚙️")
]:
    if st.sidebar.button(
        f"{icon}  {name}",
        key=f"nav_{name}"
    ):
        go(name)
        st.rerun()

st.sidebar.divider()

st.sidebar.selectbox(
    "العملة",
    ["USD", "LBP"],
    key="currency"
)

# HEADER

st.markdown("# 🍽️ RESTAURANT SALEH")
st.caption("نظام إدارة المطعم ونقاط البيع")
st.divider()


# HOME

if st.session_state.page == "الرئيسية":

    st.subheader("لوحة التحكم")

    con = connect()
    count = con.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    sales = con.execute(
        "SELECT COALESCE(SUM(total),0) FROM orders"
    ).fetchone()[0]

    con.close()

    a, b, c = st.columns(3)
    a.metric("إجمالي الطلبات", count)
    b.metric("إجمالي المبيعات", fmt(sales))
    c.metric("عدد الأصناف", len(products()))

    st.divider()
    st.subheader("القائمة الرئيسية")

    pages = [
        ("🛒", "الطلبات"),
        ("🍔", "الأصناف"),
        ("🧾", "الفواتير"),
        ("💰", "المبيعات"),
        ("⚙️", "الإعدادات"),
    ]

    cols = st.columns(5)

    for col, (icon, label) in zip(cols, pages):
        with col:
            if st.button(
                f"{icon}\n\n{label}",
                key=f"home_{label}"
            ):
                go(label)
                st.rerun()


# PRODUCTS

elif st.session_state.page == "الأصناف":

    st.subheader("🍔 إدارة الأصناف")

    with st.form("new_product"):
        name = st.text_input("اسم الصنف")
        category = st.selectbox(
            "القسم",
            ["وجبات", "مشاوي", "مقبلات",
             "سلطات", "مشروبات", "حلويات"]
        )
        price = st.number_input(
            "السعر",
            min_value=0.0,
            step=0.5
        )

        if st.form_submit_button("➕ إضافة الصنف"):
            if name.strip() and price > 0:
                con = connect()
                con.execute(
                    "INSERT INTO products(name,category,price) VALUES(?,?,?)",
                    (name, category, price)
                )
                con.commit()
                con.close()
                st.success("تمت إضافة الصنف")
                st.rerun()
            else:
                st.error("أدخل الاسم والسعر الصحيح")

    st.divider()

    for p in products():
        st.write(f"🍽️ {p[1]} | {p[2]} | {fmt(p[3])}")


# ORDERS

elif st.session_state.page == "الطلبات":

    st.subheader("🛒 شاشة الطلبات")

    menu = products()

    if not menu:
        st.warning("أضف الأصناف أولاً")

    else:
        categories = sorted(set(p[2] for p in menu))

        category = st.selectbox(
            "اختر القسم",
            categories
        )

        selected = [p for p in menu if p[2] == category]

        st.markdown("### اختر الطعام")

        cols = st.columns(4)

        for i, p in enumerate(selected):
            with cols[i % 4]:
                if st.button(
                    f"🍽️ {p[1]}\n\n{fmt(p[3])}",
                    key=f"food_{p[0]}"
                ):
                    st.session_state.cart[p[0]] = (
                        st.session_state.cart.get(p[0], 0) + 1
                    )
                    st.rerun()

    st.divider()
    st.subheader("🧾 الطلب الحالي")

    total = 0

    for pid in list(st.session_state.cart.keys()):
        p = next((x for x in products() if x[0] == pid), None)

        if p:
            qty = st.session_state.cart[pid]
            subtotal = p[3] * qty
            total += subtotal

            c1, c2, c3 = st.columns([3, 2, 1])

            c1.write(p[1])
            c2.write(f"الكمية: {qty}")
            c3.write(fmt(subtotal))

            x, y = st.columns(2)

            with x:
                if st.button("➕", key=f"plus_{pid}"):
                    st.session_state.cart[pid] += 1
                    st.rerun()

            with y:
                if st.button("➖", key=f"minus_{pid}"):
                    st.session_state.cart[pid] -= 1
                    if st.session_state.cart[pid] <= 0:
                        del st.session_state.cart[pid]
                    st.rerun()

    st.metric("المجموع", fmt(total))

    customer = st.text_input("اسم الزبون")

    payment = st.selectbox(
        "طريقة الدفع",
        ["نقداً", "بطاقة", "أخرى"]
    )

    if st.button("✅ تأكيد وحفظ الطلب"):

        if not st.session_state.cart:
            st.error("الطلب فارغ")
        else:
            con = connect()
            cur = con.cursor()

            cur.execute(
                "INSERT INTO orders(customer,total,payment,created) VALUES(?,?,?,?)",
                (
                    customer,
                    total,
                    payment,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
            )

            order_id = cur.lastrowid

            for pid, qty in st.session_state.cart.items():
                p = next(x for x in products() if x[0] == pid)

                cur.execute(
                    "INSERT INTO items(order_id,name,price,qty,subtotal) VALUES(?,?,?,?,?)",
                    (order_id, p[1], p[3], qty, p[3] * qty)
                )

            con.commit()
            con.close()

            st.session_state.cart = {}
            st.success(f"تم حفظ الطلب رقم {order_id}")
            st.rerun()


# INVOICES

elif st.session_state.page == "الفواتير":

    st.subheader("🧾 الفواتير")

    con = connect()
    orders = con.execute(
        "SELECT id,customer,total,payment,created FROM orders ORDER BY id DESC"
    ).fetchall()
    con.close()

    for o in orders:
        with st.expander(f"فاتورة #{o[0]} | {fmt(o[2])}"):
            st.write("الزبون:", o[1] or "زبون")
            st.write("التاريخ:", o[4])
            st.write("الدفع:", o[3])

            con = connect()
            items = con.execute(
                "SELECT name,qty,subtotal FROM items WHERE order_id=?",
                (o[0],)
            ).fetchall()
            con.close()

            for item in items:
                st.write(f"{item[0]} × {item[1]} = {fmt(item[2])}")

            st.write("الإجمالي:", fmt(o[2]))


# SALES

elif st.session_state.page == "المبيعات":

    st.subheader("💰 المبيعات")

    con = connect()

    orders = con.execute(
        "SELECT total,created FROM orders"
    ).fetchall()

    con.close()

    today = datetime.now().strftime("%Y-%m-%d")

    today_sales = sum(
        x[0] for x in orders if x[1].startswith(today)
    )

    total_sales = sum(x[0] for x in orders)

    a, b = st.columns(2)

    a.metric("مبيعات اليوم", fmt(today_sales))
    b.metric("إجمالي المبيعات", fmt(total_sales))

    st.divider()

    st.write("عدد الفواتير:", len(orders))


# SETTINGS

elif st.session_state.page == "الإعدادات":

    st.subheader("⚙️ إعدادات النظام")

    st.info("Restaurant Saleh POS")

    st.write("إصدار النظام: 2.0")
    st.write("قاعدة البيانات: SQLite")
    st.write("العملة الحالية:", st.session_state.currency)

    st.divider()

    st.subheader("إدارة البيانات")

    if st.button("🗑️ حذف جميع الطلبات", type="secondary"):
        st.session_state.confirm_delete = True

    if st.session_state.get("confirm_delete", False):
        st.warning("هل أنت متأكد؟ لا يمكن استرجاع الطلبات المحذوفة.")

        if st.button("تأكيد الحذف النهائي"):
            con = connect()
            con.execute("DELETE FROM items")
            con.execute("DELETE FROM orders")
            con.commit()
            con.close()

            st.session_state.confirm_delete = False
            st.success("تم حذف الطلبات")
            st.rerun()

        if st.button("إلغاء"):
            st.session_state.confirm_delete = False
            st.rerun()

st.divider()
st.caption("RESTAURANT SALEH | POS SYSTEM")
