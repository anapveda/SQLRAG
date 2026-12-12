CREATE TABLE shop.customers (customer_id INT PRIMARY KEY, email TEXT);
CREATE TABLE shop.orders (
    order_id INT PRIMARY KEY,
    cust_id INT,
    region_id INT
);
CREATE TABLE shop.order_items (
    item_id INT PRIMARY KEY,
    ord_id INT,
    productId INT
);
CREATE TABLE shop.products (id INT PRIMARY KEY, title TEXT);