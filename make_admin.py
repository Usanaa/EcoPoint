import sqlite3

email = input("Enter the email of user to make admin: ").strip().lower()

conn = sqlite3.connect('database.db')
c = conn.cursor()

# Check if user exists
c.execute('SELECT id, full_name, role FROM users WHERE college_email = ?', (email,))
user = c.fetchone()

if not user:
    print(f"❌ No user found with email: {email}")
else:
    user_id, name, current_role = user
    if current_role == 'admin':
        print(f"✅ {name} is already an admin!")
    else:
        c.execute('UPDATE users SET role = "admin" WHERE id = ?', (user_id,))
        conn.commit()
        print(f"✅ SUCCESS! {name} is now an ADMIN!")

conn.close()
