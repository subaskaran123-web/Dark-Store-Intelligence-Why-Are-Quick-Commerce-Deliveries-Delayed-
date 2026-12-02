-- Dark Store Intelligence: schema (MySQL / SQLite compatible)
CREATE TABLE stores   (store_id INT PRIMARY KEY, store_name VARCHAR(50), pickers_capacity_per_hr INT);
CREATE TABLE partners (partner_id INT PRIMARY KEY, partner_name VARCHAR(50));
CREATE TABLE products (product_id INT PRIMARY KEY, product_name VARCHAR(60), category VARCHAR(40));
CREATE TABLE orders (
  order_id INT PRIMARY KEY, order_date DATE, order_hour INT, order_minute INT,
  store_id INT, partner_id INT, items_count INT, distance_km DECIMAL(5,2),
  is_weekend INT, is_peak_hour INT, store_load_ratio DECIMAL(5,2),
  has_oos_item INT, oos_product_id INT,
  prep_time_min DECIMAL(5,1), partner_wait_min DECIMAL(5,1), travel_time_min DECIMAL(5,1),
  delivery_time_min DECIMAL(5,1), promised_min INT, is_delayed INT, delay_min DECIMAL(5,1),
  order_value_inr DECIMAL(8,0),
  FOREIGN KEY (store_id) REFERENCES stores(store_id),
  FOREIGN KEY (partner_id) REFERENCES partners(partner_id)
);
-- MySQL load example:
-- LOAD DATA LOCAL INFILE 'data/orders.csv' INTO TABLE orders FIELDS TERMINATED BY ',' IGNORE 1 LINES;
