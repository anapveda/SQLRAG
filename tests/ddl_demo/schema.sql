CREATE TABLE sales.customers (
    customer_id INTEGER PRIMARY KEY,
    email TEXT NOT NULL,
    region TEXT
);

CREATE TABLE sales.orders (
    order_id INT,
    customer_id INT NOT NULL REFERENCES sales.customers (customer_id),
    ord_amt NUMERIC(10,2),
    PRIMARY KEY (order_id)
);

CREATE TABLE sales.order_items (
    item_id INT PRIMARY KEY,
    order_id INT NOT NULL,
    qty INT,
    FOREIGN KEY (order_id) REFERENCES sales.orders (order_id)
);

CREATE UNIQUE INDEX idx_customers_email ON sales.customers (email);

CREATE VIEW sales.v_order_totals AS
SELECT c.customer_id, SUM(o.ord_amt) AS total
FROM sales.customers c JOIN sales.orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id;