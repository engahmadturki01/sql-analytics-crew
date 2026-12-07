import sqlite3

def init_db():
    conn = sqlite3.connect("company.db")
    cursor = conn.cursor()

    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS categories (
        category_id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_name TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        category_id INTEGER,
        price REAL NOT NULL,
        stock_quantity INTEGER DEFAULT 0,
        FOREIGN KEY (category_id) REFERENCES categories(category_id)
    );

    CREATE TABLE IF NOT EXISTS customers (
        customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_name TEXT NOT NULL,
        country TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        order_date TEXT NOT NULL,
        total_amount REAL NOT NULL,
        order_status TEXT CHECK(order_status IN ('Completed', 'Pending', 'Cancelled')),
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );

    DELETE FROM categories;
    DELETE FROM products;
    DELETE FROM customers;
    DELETE FROM orders;

    INSERT INTO categories (category_name) VALUES 
    ('Electronics'), ('Industrial Hardware'), ('Software Licenses');

    INSERT INTO products (product_name, category_id, price, stock_quantity) VALUES 
    ('PLC Controller S7-1200', 2, 450.00, 15),
    ('Digital Multimeter Pro', 2, 85.50, 40),
    ('Embedded Vision Sensor', 1, 210.00, 25),
    ('Modbus Gateway Hub', 1, 130.00, 10),
    ('SCADA Runtime License', 3, 900.00, 5);

    INSERT INTO customers (customer_name, country) VALUES 
    ('Ahmad Engineering', 'UAE'),
    ('Damascus Tech Lab', 'Syria'),
    ('Nordic Automation', 'Germany'),
    ('Gulf Robotics', 'Saudi Arabia');

    INSERT INTO orders (customer_id, order_date, total_amount, order_status) VALUES 
    (1, '2026-01-05', 1350.00, 'Completed'),
    (2, '2026-01-12', 450.00,  'Completed'),
    (3, '2026-02-01', 1800.00, 'Completed'),
    (4, '2026-02-10', 210.00,  'Pending'),
    (2, '2026-02-18', 215.50,  'Completed'),
    (1, '2026-03-02', 900.00,  'Cancelled');
    """)

    conn.commit()
    conn.close()
    print("Database company.db created successfully.")

if __name__ == "__main__":
    init_db()