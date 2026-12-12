import sqlite3

conn = sqlite3.connect("demo.db")

conn.executescript("""
DROP VIEW IF EXISTS v_order_totals;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    email       TEXT NOT NULL,
    region      TEXT
);

CREATE TABLE orders (
    order_id    INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    ord_amt     REAL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
);

CREATE TABLE order_items (
    item_id  INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    qty      INTEGER,
    FOREIGN KEY (order_id) REFERENCES orders (order_id)
);

CREATE UNIQUE INDEX idx_customers_email ON customers (email);

CREATE VIEW v_order_totals AS
SELECT c.customer_id, SUM(o.ord_amt) AS total
FROM customers c JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id;
""")

conn.commit()
conn.close()
print("demo.db created")