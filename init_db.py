import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = 'database.db'

def init_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # ---------- USERS ----------
    c.execute('''CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        reg_number TEXT UNIQUE,
        organization TEXT,
        org_type TEXT,
        department TEXT,
        designation TEXT,
        college_email TEXT UNIQUE,
        personal_email TEXT,
        phone TEXT,
        password_hash TEXT NOT NULL,
        profile_pic TEXT DEFAULT 'default.png',
        role TEXT DEFAULT 'user',
        email_verified INTEGER DEFAULT 0,
        eco_points REAL DEFAULT 0,
        total_recycled_kg REAL DEFAULT 0,
        plastic_kg REAL DEFAULT 0,
        paper_kg REAL DEFAULT 0,
        ewaste_kg REAL DEFAULT 0,
        streak INTEGER DEFAULT 0,
        last_activity DATE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ---------- ORGANIZATIONS ----------
    c.execute('''CREATE TABLE organizations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT,
        address TEXT,
        contact_email TEXT,
        contact_phone TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ---------- RECYCLING CATEGORIES ----------
    c.execute('''CREATE TABLE categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        points_per_kg REAL,
        description TEXT,
        icon TEXT
    )''')

    # ---------- SUBMISSIONS ----------
    c.execute('''CREATE TABLE submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        category_id INTEGER,
        quantity INTEGER,
        weight_kg REAL,
        location TEXT,
        description TEXT,
        image_path TEXT,
        status TEXT DEFAULT 'Pending',
        verified_by INTEGER,
        qr_code TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        verified_at TIMESTAMP,
        points_awarded REAL DEFAULT 0,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(category_id) REFERENCES categories(id)
    )''')

    # ---------- POINTS TRANSACTIONS ----------
    c.execute('''CREATE TABLE points_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        points REAL,
        type TEXT,
        description TEXT,
        submission_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ---------- REWARDS ----------
    c.execute('''CREATE TABLE rewards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        description TEXT,
        points_cost INTEGER,
        category TEXT,
        image TEXT,
        stock INTEGER,
        active INTEGER DEFAULT 1
    )''')

    # ---------- REWARD REDEMPTIONS ----------
    c.execute('''CREATE TABLE reward_redemptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        reward_id INTEGER,
        points_spent INTEGER,
        status TEXT DEFAULT 'Pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ---------- CHALLENGES ----------
    c.execute('''CREATE TABLE challenges (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        type TEXT,
        target_kg REAL,
        reward_points INTEGER,
        start_date DATE,
        end_date DATE,
        active INTEGER DEFAULT 1
    )''')

    # ---------- ACHIEVEMENTS ----------
    c.execute('''CREATE TABLE achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        badge_name TEXT,
        description TEXT,
        earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ---------- NOTIFICATIONS ----------
    c.execute('''CREATE TABLE notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        title TEXT,
        message TEXT,
        is_read INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ---------- COLLECTION CENTERS ----------
    c.execute('''CREATE TABLE collection_centers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        address TEXT,
        city TEXT,
        latitude REAL,
        longitude REAL,
        contact TEXT,
        operating_hours TEXT,
        active INTEGER DEFAULT 1
    )''')

    # ---------- FEEDBACK ----------
    c.execute('''CREATE TABLE feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        subject TEXT,
        message TEXT,
        status TEXT DEFAULT 'Open',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ---------- SAMPLE DATA ----------

    # Categories
    categories = [
        ('Plastic', 10, 'Plastic bottles, containers, packaging', '🧴'),
        ('Paper', 8, 'Newspapers, books, office paper', '📄'),
        ('Cardboard', 6, 'Boxes, packaging cardboard', '📦'),
        ('Glass', 5, 'Bottles, jars', '🫙'),
        ('Metal', 15, 'Aluminum cans, tin', '🥫'),
        ('E-Waste', 25, 'Old phones, computers, cables', '💻'),
        ('Batteries', 20, 'All battery types', '🔋'),
        ('Textile', 12, 'Old clothes, fabrics', '👕')
    ]
    c.executemany('INSERT INTO categories (name, points_per_kg, description, icon) VALUES (?, ?, ?, ?)', categories)

    # Organizations
    orgs = [
        ('Green Valley College', 'College', '123 Eco Street', 'info@gvc.edu', '555-0101'),
        ('TechCorp Industries', 'Company', '456 Innovation Ave', 'hr@techcorp.com', '555-0202'),
        ('Sunrise School', 'School', '789 Learning Lane', 'admin@sunrise.edu', '555-0303'),
        ('Eco Apartments', 'Apartment', '321 Green Road', 'contact@ecoapt.com', '555-0404'),
        ('CleanTech Factory', 'Industry', '654 Industrial Park', 'ops@cleantech.com', '555-0505')
    ]
    c.executemany('INSERT INTO organizations (name, type, address, contact_email, contact_phone) VALUES (?, ?, ?, ?, ?)', orgs)

    # Users
    users = [
        ('Admin User', 'ADMIN001', 'EcoPoints HQ', 'HQ', 'Admin', 'Administrator',
         'admin@ecopoints.com', 'admin@ecopoints.com', '555-0000',
         generate_password_hash('admin123'), 'default.png', 'admin', 1, 0, 0, 0, 0, 0, 0, None),
        ('Arjun Sharma', 'GVC2024001', 'Green Valley College', 'College', 'Computer Science', 'Student - 3rd Year',
         'arjun@gvc.edu', 'arjun.sharma@gmail.com', '9876543210',
         generate_password_hash('user123'), 'default.png', 'user', 1, 1250, 45.5, 18.2, 12.5, 3.8, 7, '2026-12-15'),
        ('Priya Patel', 'GVC2024002', 'Green Valley College', 'College', 'Environmental Science', 'Student - 2nd Year',
         'priya@gvc.edu', 'priya.patel@gmail.com', '9876543211',
         generate_password_hash('user123'), 'default.png', 'user', 1, 980, 38.2, 15.0, 10.8, 2.4, 5, '2026-12-14'),
        ('Rahul Kumar', 'TC2024001', 'TechCorp Industries', 'Company', 'Engineering', 'Software Engineer',
         'rahul@techcorp.com', 'rahul.k@gmail.com', '9876543212',
         generate_password_hash('user123'), 'default.png', 'user', 1, 1580, 52.0, 20.5, 15.2, 6.3, 12, '2026-12-16'),
        ('Sneha Reddy', 'GVC2024003', 'Green Valley College', 'College', 'Mechanical', 'Student - 4th Year',
         'sneha@gvc.edu', 'sneha.r@gmail.com', '9876543213',
         generate_password_hash('user123'), 'default.png', 'user', 1, 720, 28.5, 11.0, 9.5, 1.8, 3, '2026-12-13'),
        ('Vikram Singh', 'TC2024002', 'TechCorp Industries', 'Company', 'HR', 'HR Manager',
         'vikram@techcorp.com', 'vikram.s@gmail.com', '9876543214',
         generate_password_hash('user123'), 'default.png', 'user', 1, 2100, 78.5, 30.0, 22.5, 8.0, 15, '2026-12-16')
    ]
    c.executemany('''INSERT INTO users (full_name, reg_number, organization, org_type, department, designation,
        college_email, personal_email, phone, password_hash, profile_pic, role, email_verified,
        eco_points, total_recycled_kg, plastic_kg, paper_kg, ewaste_kg, streak, last_activity)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', users)

    # Submissions
    submissions = [
        (2, 1, 12, 3.5, 'Campus Bin A', 'Plastic bottles collected', None, 'Approved', 1, 'QR-001', '2026-12-10 10:30:00', '2026-12-10 14:00:00', 35),
        (2, 2, 8, 2.0, 'Library', 'Old newspapers', None, 'Approved', 1, 'QR-002', '2026-12-11 11:00:00', '2026-12-11 15:00:00', 16),
        (3, 6, 3, 1.2, 'Hostel', 'Old mobile phones', None, 'Approved', 1, 'QR-003', '2026-12-12 09:00:00', '2026-12-12 16:00:00', 30),
        (4, 1, 15, 5.0, 'Office Block A', 'Plastic packaging', None, 'Approved', 1, 'QR-004', '2026-12-13 14:00:00', '2026-12-13 17:00:00', 50),
        (5, 3, 10, 4.0, 'Apartment Lobby', 'Cardboard boxes', None, 'Pending', None, 'QR-005', '2026-12-15 10:00:00', None, 0),
        (6, 5, 6, 2.5, 'Factory Floor', 'Metal scraps', None, 'Approved', 1, 'QR-006', '2026-12-14 08:00:00', '2026-12-14 12:00:00', 37.5),
        (2, 7, 5, 0.8, 'Lab', 'Used batteries', None, 'Rejected', 1, 'QR-007', '2026-12-09 16:00:00', '2026-12-09 18:00:00', 0),
        (3, 8, 4, 1.5, 'Dormitory', 'Old clothes', None, 'Approved', 1, 'QR-008', '2026-12-15 12:00:00', '2026-12-15 16:00:00', 18)
    ]
    c.executemany('''INSERT INTO submissions (user_id, category_id, quantity, weight_kg, location, description,
        image_path, status, verified_by, qr_code, created_at, verified_at, points_awarded)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', submissions)

    # Points transactions
    transactions = [
        (2, 35, 'earning', 'Plastic recycling', 1),
        (2, 16, 'earning', 'Paper recycling', 2),
        (3, 30, 'earning', 'E-Waste recycling', 3),
        (4, 50, 'earning', 'Plastic recycling', 4),
        (6, 37.5, 'earning', 'Metal recycling', 6),
        (3, 18, 'earning', 'Textile recycling', 8),
        (2, 50, 'bonus', 'Weekly challenge completed', None),
        (4, 100, 'bonus', 'Monthly top performer', None),
        (6, 75, 'bonus', '10-day streak bonus', None)
    ]
    c.executemany('INSERT INTO points_transactions (user_id, points, type, description, submission_id) VALUES (?, ?, ?, ?, ?)', transactions)

    # Rewards
    rewards = [
        ('Reusable Water Bottle', 'Stainless steel eco-friendly bottle', 200, 'Eco-Products', 'bottle.png', 50),
        ('Bamboo Plant', 'Small indoor bamboo plant', 150, 'Plants', 'plant.png', 30),
        ('Eco Tote Bag', 'Reusable cotton tote bag', 100, 'Eco-Products', 'bag.png', 100),
        ('$10 Shopping Voucher', 'Digital shopping voucher', 500, 'Vouchers', 'voucher.png', 25),
        ('Recycled Notebook Set', 'Set of 3 recycled paper notebooks', 250, 'Stationery', 'notebook.png', 40),
        ('Digital Certificate', 'Eco-Warrior certificate', 300, 'Certificates', 'cert.png', 999),
        ('Seed Kit', 'Variety of plant seeds', 180, 'Plants', 'seeds.png', 60),
        ('Solar Power Bank', 'Solar-powered phone charger', 800, 'Eco-Products', 'powerbank.png', 20)
    ]
    c.executemany('INSERT INTO rewards (name, description, points_cost, category, image, stock) VALUES (?, ?, ?, ?, ?, ?)', rewards)

    # Challenges
    challenges = [
        ('Plastic-Free Week', 'Recycle 5kg of plastic in 7 days', 'weekly', 5.0, 200, '2026-12-10', '2026-12-17', 1),
        ('Paper Saver', 'Collect 10kg of paper this month', 'monthly', 10.0, 500, '2026-12-01', '2026-12-31', 1),
        ('E-Waste Warrior', 'Recycle 2kg of e-waste', 'daily', 2.0, 150, '2026-12-16', '2026-12-16', 1),
        ('Campus Cleanup', 'Collect 20kg of mixed recyclables', 'monthly', 20.0, 1000, '2026-12-01', '2026-12-31', 1)
    ]
    c.executemany('INSERT INTO challenges (title, description, type, target_kg, reward_points, start_date, end_date, active) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', challenges)

    # Collection Centers
    centers = [
        ('Green Drop Center', '123 Main Street', 'Bangalore', 12.9716, 77.5946, '555-1001', '9 AM - 7 PM'),
        ('Eco Hub', '456 Park Avenue', 'Bangalore', 12.9352, 77.6245, '555-1002', '10 AM - 8 PM'),
        ('Recycle Point', '789 Green Road', 'Mysore', 12.2958, 76.6394, '555-1003', '8 AM - 6 PM'),
        ('Clean City Center', '321 Eco Lane', 'Bangalore', 13.0276, 77.5869, '555-1004', '9 AM - 9 PM')
    ]
    c.executemany('INSERT INTO collection_centers (name, address, city, latitude, longitude, contact, operating_hours) VALUES (?, ?, ?, ?, ?, ?, ?)', centers)

    # Achievements
    achievements = [
        (2, 'First Recycler', 'Completed first recycling submission'),
        (2, 'Plastic Champion', 'Recycled 10kg+ of plastic'),
        (3, 'E-Waste Hero', 'Recycled 2kg+ of e-waste'),
        (4, 'Streak Master', 'Maintained 10-day recycling streak'),
        (6, 'Top Performer', 'Monthly top recycler')
    ]
    c.executemany('INSERT INTO achievements (user_id, badge_name, description) VALUES (?, ?, ?)', achievements)

    # Notifications
    notifications = [
        (2, 'Welcome!', 'Welcome to EcoPoints. Start recycling to earn points.'),
        (2, 'Submission Approved', 'Your plastic recycling submission has been approved.'),
        (3, 'Challenge Complete', 'You completed the E-Waste Warrior challenge!'),
        (4, 'New Reward Available', 'Check out the new Solar Power Bank in the rewards store.'),
        (6, 'Leaderboard Update', 'You are now #1 on the monthly leaderboard!')
    ]
    c.executemany('INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)', notifications)

    conn.commit()
    conn.close()
    print('✅ Database initialized with sample data.')

if __name__ == '__main__':
    init_db()