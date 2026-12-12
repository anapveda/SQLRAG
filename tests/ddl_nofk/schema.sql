CREATE TABLE shop.customers (customer_id INT PRIMARY KEY, email TEXT);
CREATE TABLE shop.products  (id INT PRIMARY KEY, title TEXT);
CREATE TABLE shop.orders (
    order_id INT PRIMARY KEY,
    customer_id INT,
    region_id INT
);
CREATE TABLE shop.order_items (
    item_id INT PRIMARY KEY,
    order_id INT,
    product_id INT
);