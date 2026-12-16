from flask import (Flask, render_template, request, redirect, url_for,

                   session, flash, jsonify, send_from_directory)

from werkzeug.security import generate_password_hash, check_password_hash

from werkzeug.utils import secure_filename

import sqlite3

import os

import uuid

from datetime import datetime, date, timedelta

from functools import wraps



app = Flask(__name__)

app.secret_key = 'ecopoints-secret-key-change-in-production-2026'

app.config['UPLOAD_FOLDER'] = 'static/uploads'

app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB

ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'gif', 'webp'}



os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)



# ---------- DB HELPERS ----------
def get_db():

    conn = sqlite3.connect('database.db')

    conn.row_factory = sqlite3.Row

    return conn



def query_db(query, args=(), one=False):

    conn = get_db()

    cur = conn.execute(query, args)

    rv = cur.fetchall()

    conn.commit()

    conn.close()

    return (rv[0] if rv else None) if one else rv



def execute_db(query, args=()):

    conn = get_db()

    cur = conn.execute(query, args)

    conn.commit()

    last_id = cur.lastrowid

    conn.close()

    return last_id



# ---------- AUTH DECORATORS ----------
def login_required(f):

    @wraps(f)

    def wrapper(*args, **kwargs):

        if 'user_id' not in session:

            flash('Please log in to continue.', 'warning')

            return redirect(url_for('login'))

        return f(*args, **kwargs)

    return wrapper



def admin_required(f):

    @wraps(f)

    def wrapper(*args, **kwargs):

        if 'user_id' not in session:

            return redirect(url_for('login'))

        user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)

        if not user or user['role'] != 'admin':

            flash('Admin access required.', 'danger')

            return redirect(url_for('dashboard'))

        return f(*args, **kwargs)

    return wrapper



def allowed_file(filename):

    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT



# ---------- CONTEXT PROCESSOR ----------
@app.context_processor

def inject_user():

    user = None

    notifications = []

    unread_count = 0

    if 'user_id' in session:

        user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)

        notifications = query_db(

            'SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 5',

            (session['user_id'],)

        )

        unread_count = query_db(

            'SELECT COUNT(*) as c FROM notifications WHERE user_id = ? AND is_read = 0',

            (session['user_id'],), one=True

        )['c']

    return dict(current_user=user, notifications=notifications, unread_count=unread_count)



# ---------- PUBLIC ROUTES ----------
@app.route('/')

def index():

    stats = query_db('''

        SELECT

            (SELECT COUNT(*) FROM users WHERE role = 'user') as total_users,

            (SELECT ROUND(SUM(total_recycled_kg), 1) FROM users) as total_recycled,

            (SELECT COUNT(*) FROM submissions WHERE status = 'Approved') as total_submissions,

            (SELECT COUNT(*) FROM collection_centers WHERE active = 1) as total_centers

    ''', one=True)

    return render_template('index.html', stats=stats)



@app.route('/about')

def about():

    return render_template('about.html')



@app.route('/contact', methods=['GET', 'POST'])

def contact():

    if request.method == 'POST':

        subject = request.form.get('subject', '').strip()

        message = request.form.get('message', '').strip()

        if subject and message:

            user_id = session.get('user_id')

            execute_db('INSERT INTO feedback (user_id, subject, message) VALUES (?, ?, ?)',

                      (user_id, subject, message))

            flash('Thank you! Your message has been sent.', 'success')

            return redirect(url_for('contact'))

        flash('Please fill all fields.', 'danger')

    return render_template('contact.html')



@app.route('/faq')

def faq():

    return render_template('faq.html')



@app.route('/privacy')

def privacy():

    return render_template('privacy.html')



# ---------- AUTH ROUTES ----------
@app.route('/register', methods=['GET', 'POST'])

def register():

    if request.method == 'POST':

        f = request.form

        full_name = f.get('full_name', '').strip()

        reg_number = f.get('reg_number', '').strip()

        organization = f.get('organization', '').strip()

        org_type = f.get('org_type', '').strip()

        department = f.get('department', '').strip()

        designation = f.get('designation', '').strip()

        college_email = f.get('college_email', '').strip().lower()

        personal_email = f.get('personal_email', '').strip().lower()

        phone = f.get('phone', '').strip()

        password = f.get('password', '')

        confirm = f.get('confirm_password', '')



# Validation
        errors = []

        if not all([full_name, reg_number, organization, college_email, password]):

            errors.append('All required fields must be filled.')

        if password != confirm:

            errors.append('Passwords do not match.')

        if len(password) < 6:

            errors.append('Password must be at least 6 characters.')

        if query_db('SELECT id FROM users WHERE reg_number = ?', (reg_number,)):

            errors.append('Registration number already exists.')

        if query_db('SELECT id FROM users WHERE college_email = ?', (college_email,)):

            errors.append('Email already registered.')



        if errors:

            for e in errors:

                flash(e, 'danger')

            return render_template('register.html', form=f)



# Handle profile picture
        profile_pic = 'default.png'

        if 'profile_pic' in request.files:

            file = request.files['profile_pic']

            if file and file.filename and allowed_file(file.filename):

                filename = secure_filename(f"{uuid.uuid4().hex}_{file.filename}")

                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                profile_pic = filename



        password_hash = generate_password_hash(password)

        user_id = execute_db('''INSERT INTO users

            (full_name, reg_number, organization, org_type, department, designation,

             college_email, personal_email, phone, password_hash, profile_pic, email_verified)

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)''',

            (full_name, reg_number, organization, org_type, department, designation,

             college_email, personal_email, phone, password_hash, profile_pic))



        execute_db('INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)',

                   (user_id, 'Welcome to EcoPoints! 🌱',

                    'Start your recycling journey and earn EcoPoints.'))



        flash('Account created successfully! Please log in.', 'success')

        return redirect(url_for('login'))



    return render_template('register.html')



@app.route('/login', methods=['GET', 'POST'])

def login():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()

        password = request.form.get('password', '')

        user = query_db('SELECT * FROM users WHERE college_email = ?', (email,), one=True)



        if user and check_password_hash(user['password_hash'], password):

            session['user_id'] = user['id']

            session['role'] = user['role']

            flash(f"Welcome back, {user['full_name']}!", 'success')

            if user['role'] == 'admin':

                return redirect(url_for('admin_dashboard'))

            return redirect(url_for('dashboard'))

        flash('Invalid email or password.', 'danger')

    return render_template('login.html')



@app.route('/logout')

def logout():

    session.clear()

    flash('You have been logged out.', 'info')

    return redirect(url_for('index'))



@app.route('/forgot-password', methods=['GET', 'POST'])

def forgot_password():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()

        user = query_db('SELECT id FROM users WHERE college_email = ?', (email,), one=True)

# Always show success to prevent email enumeration
        flash('If an account exists with that email, a reset link has been sent.', 'info')

        if user:

# In production, send email. For demo, store token.
            token = uuid.uuid4().hex

            execute_db('UPDATE users SET password_hash = password_hash WHERE id = ?', (user['id'],))

# For demo: redirect to reset with token
            return redirect(url_for('reset_password', token='demo-token'))

    return render_template('forgot_password.html')



@app.route('/reset-password/<token>', methods=['GET', 'POST'])

def reset_password(token):

    if request.method == 'POST':

        password = request.form.get('password', '')

        confirm = request.form.get('confirm_password', '')

        if password != confirm or len(password) < 6:

            flash('Passwords must match and be at least 6 characters.', 'danger')

        else:

# For demo, reset first user found (in production, validate token)
            user = query_db('SELECT id FROM users LIMIT 1', one=True)

            if user:

                execute_db('UPDATE users SET password_hash = ? WHERE id = ?',

                          (generate_password_hash(password), user['id']))

            flash('Password reset successfully! Please log in.', 'success')

            return redirect(url_for('login'))

    return render_template('reset_password.html', token=token)



@app.route('/verify-email')

def verify_email():

    return render_template('verify_email.html')



@app.route('/change-password', methods=['GET', 'POST'])

@login_required

def change_password():

    if request.method == 'POST':

        current = request.form.get('current_password', '')

        new_pass = request.form.get('new_password', '')

        confirm = request.form.get('confirm_password', '')

        user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)



        if not check_password_hash(user['password_hash'], current):

            flash('Current password is incorrect.', 'danger')

        elif new_pass != confirm or len(new_pass) < 6:

            flash('New passwords must match and be at least 6 characters.', 'danger')

        else:

            execute_db('UPDATE users SET password_hash = ? WHERE id = ?',

                      (generate_password_hash(new_pass), session['user_id']))

            flash('Password changed successfully!', 'success')

            return redirect(url_for('dashboard'))

    return render_template('change_password.html')



# ---------- USER DASHBOARD ----------
@app.route('/dashboard')

@login_required

def dashboard():

    user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)

    recent = query_db('''

        SELECT s.*, c.name as category_name, c.icon as category_icon

        FROM submissions s JOIN categories c ON s.category_id = c.id

        WHERE s.user_id = ? ORDER BY s.created_at DESC LIMIT 5

    ''', (session['user_id'],))



# Monthly stats (last 6 months)
    monthly = query_db('''

        SELECT strftime('%Y-%m', created_at) as month,

               ROUND(SUM(weight_kg), 1) as total_kg,

               COUNT(*) as count

        FROM submissions

        WHERE user_id = ? AND status = 'Approved'

        GROUP BY month ORDER BY month DESC LIMIT 6

    ''', (session['user_id'],))

    monthly = list(reversed(monthly))



# Category breakdown
    breakdown = query_db('''

        SELECT c.name, c.icon, ROUND(SUM(s.weight_kg), 1) as total_kg

        FROM submissions s JOIN categories c ON s.category_id = c.id

        WHERE s.user_id = ? AND s.status = 'Approved'

        GROUP BY c.id

    ''', (session['user_id'],))



# Available rewards
    rewards = query_db('SELECT * FROM rewards WHERE active = 1 AND stock > 0 ORDER BY points_cost LIMIT 6')



# Achievements
    achievements = query_db('SELECT * FROM achievements WHERE user_id = ?', (session['user_id'],))



# Environmental impact
    co2_saved = round(user['total_recycled_kg'] * 2.5, 1)

    trees_saved = round(user['paper_kg'] * 0.04, 1)

    energy_saved = round(user['total_recycled_kg'] * 5.8, 1)



    return render_template('dashboard.html',

                          user=user, recent=recent, monthly=monthly,

                          breakdown=breakdown, rewards=rewards,

                          achievements=achievements,

                          co2_saved=co2_saved, trees_saved=trees_saved,

                          energy_saved=energy_saved)



# ---------- SUBMIT RECYCLING ----------
@app.route('/submit', methods=['GET', 'POST'])

@login_required

def submit_recycling():

    if request.method == 'POST':

        category_id = int(request.form.get('category_id'))

        quantity = int(request.form.get('quantity', 1))

        weight = float(request.form.get('weight_kg', 0))

        location = request.form.get('location', '').strip()

        description = request.form.get('description', '').strip()



        if weight <= 0 or not location:

            flash('Please provide valid weight and location.', 'danger')

            return redirect(url_for('submit_recycling'))



# Handle image
        image_path = None

        if 'image' in request.files:

            file = request.files['image']

            if file and file.filename and allowed_file(file.filename):

                filename = secure_filename(f"{uuid.uuid4().hex}_{file.filename}")

                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                image_path = filename



        qr_code = f"QR-{uuid.uuid4().hex[:8].upper()}"

        execute_db('''INSERT INTO submissions

            (user_id, category_id, quantity, weight_kg, location, description, image_path, qr_code)

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',

            (session['user_id'], category_id, quantity, weight, location, description, image_path, qr_code))



        execute_db('INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)',

                   (session['user_id'], 'Submission Received',

                    f'Your {weight}kg recycling submission is pending verification.'))



        flash('Recycling submitted successfully! Awaiting verification.', 'success')

        return redirect(url_for('my_submissions'))



    categories = query_db('SELECT * FROM categories')

    return render_template('submit_recycling.html', categories=categories)



@app.route('/my-submissions')

@login_required

def my_submissions():

    submissions = query_db('''

        SELECT s.*, c.name as category_name, c.icon as category_icon

        FROM submissions s JOIN categories c ON s.category_id = c.id

        WHERE s.user_id = ? ORDER BY s.created_at DESC

    ''', (session['user_id'],))

    return render_template('my_submissions.html', submissions=submissions)



# ---------- POINTS & REWARDS ----------
@app.route('/points')

@login_required

def points_history():

    transactions = query_db('''

        SELECT * FROM points_transactions

        WHERE user_id = ? ORDER BY created_at DESC

    ''', (session['user_id'],))

    user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)

    return render_template('points_history.html', transactions=transactions, user=user)



@app.route('/rewards')

@login_required

def rewards_store():

    rewards = query_db('SELECT * FROM rewards WHERE active = 1 AND stock > 0 ORDER BY points_cost')

    user = query_db('SELECT eco_points FROM users WHERE id = ?', (session['user_id'],), one=True)

    return render_template('rewards.html', rewards=rewards, user_points=user['eco_points'])



@app.route('/redeem/<int:reward_id>', methods=['POST'])

@login_required

def redeem_reward(reward_id):

    reward = query_db('SELECT * FROM rewards WHERE id = ?', (reward_id,), one=True)

    user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)



    if not reward or reward['stock'] <= 0:

        flash('Reward not available.', 'danger')

    elif user['eco_points'] < reward['points_cost']:

        flash('Insufficient EcoPoints.', 'warning')

    else:

        execute_db('UPDATE users SET eco_points = eco_points - ? WHERE id = ?',

                   (reward['points_cost'], session['user_id']))

        execute_db('UPDATE rewards SET stock = stock - 1 WHERE id = ?', (reward_id,))

        execute_db('''INSERT INTO reward_redemptions (user_id, reward_id, points_spent)

                      VALUES (?, ?, ?)''',

                   (session['user_id'], reward_id, reward['points_cost']))

        execute_db('''INSERT INTO points_transactions (user_id, points, type, description)

                      VALUES (?, ?, 'redemption', ?)''',

                   (session['user_id'], -reward['points_cost'], f"Redeemed: {reward['name']}"))

        execute_db('INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)',

                   (session['user_id'], 'Reward Redeemed! 🎁',

                    f"You redeemed {reward['name']} for {reward['points_cost']} points."))

        flash(f'Successfully redeemed {reward["name"]}!', 'success')

    return redirect(url_for('rewards_store'))



# ---------- LEADERBOARD ----------
@app.route('/leaderboard')

@login_required

def leaderboard():

    overall = query_db('''

        SELECT u.*, o.name as org_name

        FROM users u LEFT JOIN organizations o ON u.organization = o.name

        WHERE u.role = 'user'

        ORDER BY u.eco_points DESC LIMIT 50

    ''')



# By organization
    org_ranking = query_db('''

        SELECT organization, org_type,

               SUM(total_recycled_kg) as total_kg,

               SUM(eco_points) as total_points,

               COUNT(*) as user_count

        FROM users WHERE role = 'user' AND organization IS NOT NULL

        GROUP BY organization ORDER BY total_points DESC

    ''')



# By department
    dept_ranking = query_db('''

        SELECT department, organization,

               SUM(total_recycled_kg) as total_kg,

               SUM(eco_points) as total_points

        FROM users WHERE role = 'user' AND department IS NOT NULL

        GROUP BY department ORDER BY total_points DESC LIMIT 20

    ''')



# Monthly top
    monthly_top = query_db('''

        SELECT u.full_name, u.profile_pic, u.organization,

               ROUND(SUM(s.weight_kg), 1) as month_kg,

               SUM(s.points_awarded) as month_points

        FROM submissions s JOIN users u ON s.user_id = u.id

        WHERE s.status = 'Approved'

          AND s.created_at >= date('now', '-30 days')

        GROUP BY s.user_id ORDER BY month_points DESC LIMIT 10

    ''')



    return render_template('leaderboard.html',

                          overall=overall, org_ranking=org_ranking,

                          dept_ranking=dept_ranking, monthly_top=monthly_top)



# ---------- CHALLENGES ----------
@app.route('/challenges')

@login_required

def challenges():

    active = query_db('SELECT * FROM challenges WHERE active = 1 ORDER BY end_date')

    return render_template('challenges.html', challenges=active)



# ---------- PROFILE ----------
@app.route('/profile', methods=['GET', 'POST'])

@login_required

def profile():

    user = query_db('SELECT * FROM users WHERE id = ?', (session['user_id'],), one=True)

    if request.method == 'POST':

        full_name = request.form.get('full_name', '').strip()

        phone = request.form.get('phone', '').strip()

        personal_email = request.form.get('personal_email', '').strip()



        profile_pic = user['profile_pic']

        if 'profile_pic' in request.files:

            file = request.files['profile_pic']

            if file and file.filename and allowed_file(file.filename):

                filename = secure_filename(f"{uuid.uuid4().hex}_{file.filename}")

                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                profile_pic = filename



        execute_db('''UPDATE users SET full_name = ?, phone = ?,

                      personal_email = ?, profile_pic = ? WHERE id = ?''',

                   (full_name, phone, personal_email, profile_pic, session['user_id']))

        flash('Profile updated successfully!', 'success')

        return redirect(url_for('profile'))



    achievements = query_db('SELECT * FROM achievements WHERE user_id = ?', (session['user_id'],))

    return render_template('profile.html', user=user, achievements=achievements)



# ---------- ADMIN ROUTES ----------
@app.route('/admin')

@admin_required

def admin_dashboard():

    stats = query_db('''

        SELECT

            (SELECT COUNT(*) FROM users WHERE role = 'user') as total_users,

            (SELECT COUNT(*) FROM submissions) as total_submissions,

            (SELECT COUNT(*) FROM submissions WHERE status = 'Pending') as pending,

            (SELECT COUNT(*) FROM submissions WHERE status = 'Approved') as approved,

            (SELECT ROUND(SUM(total_recycled_kg), 1) FROM users) as total_recycled,

            (SELECT COUNT(*) FROM reward_redemptions) as total_redemptions,

            (SELECT COUNT(*) FROM organizations) as total_orgs,

            (SELECT COUNT(*) FROM collection_centers WHERE active = 1) as total_centers

    ''', one=True)



# Recent submissions
    recent = query_db('''

        SELECT s.*, u.full_name, c.name as category_name

        FROM submissions s

        JOIN users u ON s.user_id = u.id

        JOIN categories c ON s.category_id = c.id

        ORDER BY s.created_at DESC LIMIT 10

    ''')



# Monthly analytics
    monthly = query_db('''

        SELECT strftime('%Y-%m', created_at) as month,

               ROUND(SUM(weight_kg), 1) as total_kg,

               COUNT(*) as count,

               SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) as approved

        FROM submissions

        GROUP BY month ORDER BY month DESC LIMIT 12

    ''')

    monthly = list(reversed(monthly))



# Category distribution
    category_dist = query_db('''

        SELECT c.name, c.icon, ROUND(SUM(s.weight_kg), 1) as total_kg, COUNT(*) as count

        FROM submissions s JOIN categories c ON s.category_id = c.id

        WHERE s.status = 'Approved'

        GROUP BY c.id

    ''')



    return render_template('admin/dashboard.html',

                          stats=stats, recent=recent,

                          monthly=monthly, category_dist=category_dist)



@app.route('/admin/users')

@admin_required

def admin_users():

    users = query_db('''

        SELECT u.*, o.name as org_name

        FROM users u LEFT JOIN organizations o ON u.organization = o.name

        ORDER BY u.created_at DESC

    ''')

    return render_template('admin/users.html', users=users)



@app.route('/admin/users/toggle/<int:user_id>')

@admin_required

def toggle_user(user_id):

    user = query_db('SELECT * FROM users WHERE id = ?', (user_id,), one=True)

    if user and user['role'] != 'admin':

        new_role = 'suspended' if user['role'] == 'user' else 'user'

        execute_db('UPDATE users SET role = ? WHERE id = ?', (new_role, user_id))

        flash(f'User status updated to {new_role}.', 'success')

    return redirect(url_for('admin_users'))



@app.route('/admin/submissions')

@admin_required

def admin_submissions():

    submissions = query_db('''

        SELECT s.*, u.full_name, u.reg_number, c.name as category_name, c.points_per_kg

        FROM submissions s

        JOIN users u ON s.user_id = u.id

        JOIN categories c ON s.category_id = c.id

        ORDER BY s.created_at DESC

    ''')

    return render_template('admin/submissions.html', submissions=submissions)



@app.route('/admin/submissions/<action>/<int:sub_id>')

@admin_required

def moderate_submission(action, sub_id):

    sub = query_db('''

        SELECT s.*, c.points_per_kg FROM submissions s

        JOIN categories c ON s.category_id = c.id

        WHERE s.id = ?

    ''', (sub_id,), one=True)



    if not sub:

        flash('Submission not found.', 'danger')

        return redirect(url_for('admin_submissions'))



    if action == 'approve' and sub['status'] == 'Pending':

# Calculate points using operators
        points_per_kg = sub['points_per_kg']

        weight = sub['weight_kg']

        points = points_per_kg * weight



# Bonus for large submissions
        if weight >= 10:

            points = points * 1.2  # 20% bonus

        elif weight >= 5:

            points = points * 1.1  # 10% bonus



        points = round(points, 1)



        execute_db('''UPDATE submissions SET status = 'Approved', verified_by = ?,

                      verified_at = CURRENT_TIMESTAMP, points_awarded = ?

                      WHERE id = ?''', (session['user_id'], points, sub_id))



# Update user stats
        cat = query_db('SELECT name FROM categories WHERE id = ?', (sub['category_id'],), one=True)

        update_sql = 'UPDATE users SET eco_points = eco_points + ?, total_recycled_kg = total_recycled_kg + ?'

        params = [points, weight]

        if cat['name'] == 'Plastic':

            update_sql += ', plastic_kg = plastic_kg + ?'

            params.append(weight)

        elif cat['name'] == 'Paper':

            update_sql += ', paper_kg = paper_kg + ?'

            params.append(weight)

        elif cat['name'] == 'E-Waste':

            update_sql += ', ewaste_kg = ewaste_kg + ?'

            params.append(weight)

        update_sql += ', streak = streak + 1, last_activity = ? WHERE id = ?'

        params.extend([date.today().isoformat(), sub['user_id']])

        execute_db(update_sql, params)



        execute_db('''INSERT INTO points_transactions (user_id, points, type, description, submission_id)

                      VALUES (?, ?, 'earning', ?, ?)''',

                   (sub['user_id'], points, f"{cat['name']} recycling ({weight}kg)", sub_id))



        execute_db('INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)',

                   (sub['user_id'], 'Submission Approved ✅',

                    f"Your submission was approved. You earned {points} EcoPoints!"))



        flash(f'Submission approved. {points} points awarded.', 'success')



    elif action == 'reject' and sub['status'] == 'Pending':

        execute_db('''UPDATE submissions SET status = 'Rejected', verified_by = ?,

                      verified_at = CURRENT_TIMESTAMP WHERE id = ?''',

                   (session['user_id'], sub_id))

        execute_db('INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)',

                   (sub['user_id'], 'Submission Rejected ❌',

                    'Your submission was rejected. Please check the requirements.'))

        flash('Submission rejected.', 'info')



    return redirect(url_for('admin_submissions'))



@app.route('/admin/rewards', methods=['GET', 'POST'])

@admin_required

def admin_rewards():

    if request.method == 'POST':

        name = request.form.get('name', '').strip()

        description = request.form.get('description', '').strip()

        points_cost = int(request.form.get('points_cost', 0))

        category = request.form.get('category', '').strip()

        stock = int(request.form.get('stock', 0))

        if name and points_cost > 0:

            execute_db('''INSERT INTO rewards (name, description, points_cost, category, stock)

                          VALUES (?, ?, ?, ?, ?)''',

                       (name, description, points_cost, category, stock))

            flash('Reward added successfully.', 'success')

        return redirect(url_for('admin_rewards'))

    rewards = query_db('SELECT * FROM rewards ORDER BY points_cost')

    return render_template('admin/rewards.html', rewards=rewards)



@app.route('/admin/organizations', methods=['GET', 'POST'])

@admin_required

def admin_organizations():

    if request.method == 'POST':

        name = request.form.get('name', '').strip()

        org_type = request.form.get('type', '').strip()

        address = request.form.get('address', '').strip()

        email = request.form.get('contact_email', '').strip()

        phone = request.form.get('contact_phone', '').strip()

        if name:

            execute_db('''INSERT INTO organizations (name, type, address, contact_email, contact_phone)

                          VALUES (?, ?, ?, ?, ?)''', (name, org_type, address, email, phone))

            flash('Organization added.', 'success')

        return redirect(url_for('admin_organizations'))

    orgs = query_db('SELECT * FROM organizations ORDER BY name')

    return render_template('admin/organizations.html', orgs=orgs)



@app.route('/admin/centers', methods=['GET', 'POST'])

@admin_required

def admin_centers():

    if request.method == 'POST':

        name = request.form.get('name', '').strip()

        address = request.form.get('address', '').strip()

        city = request.form.get('city', '').strip()

        lat = float(request.form.get('latitude', 0))

        lng = float(request.form.get('longitude', 0))

        contact = request.form.get('contact', '').strip()

        hours = request.form.get('operating_hours', '').strip()

        if name and address:

            execute_db('''INSERT INTO collection_centers

                (name, address, city, latitude, longitude, contact, operating_hours)

                VALUES (?, ?, ?, ?, ?, ?, ?)''',

                (name, address, city, lat, lng, contact, hours))

            flash('Collection center added.', 'success')

        return redirect(url_for('admin_centers'))

    centers = query_db('SELECT * FROM collection_centers ORDER BY name')

    return render_template('admin/centers.html', centers=centers)



@app.route('/admin/reports')

@admin_required

def admin_reports():

    org_stats = query_db('''

        SELECT u.organization, u.org_type,

               COUNT(DISTINCT u.id) as users,

               ROUND(SUM(u.total_recycled_kg), 1) as total_kg,

               SUM(u.eco_points) as total_points

        FROM users u WHERE u.role = 'user'

        GROUP BY u.organization ORDER BY total_kg DESC

    ''')

    return render_template('admin/reports.html', org_stats=org_stats)



# ---------- QR VERIFICATION ----------
@app.route('/verify/<qr_code>')

def verify_qr(qr_code):

    sub = query_db('''

        SELECT s.*, u.full_name, c.name as category_name

        FROM submissions s

        JOIN users u ON s.user_id = u.id

        JOIN categories c ON s.category_id = c.id

        WHERE s.qr_code = ?

    ''', (qr_code,), one=True)

    return render_template('verify_qr.html', sub=sub, qr_code=qr_code)



# ---------- ERROR HANDLERS ----------
@app.errorhandler(404)

def not_found(e):

    return render_template('errors/404.html'), 404



@app.errorhandler(500)

def server_error(e):

    return render_template('errors/500.html'), 500



if __name__ == '__main__':

    if not os.path.exists('database.db'):

        from init_db import init_db

        init_db()

    app.run(debug=True, host='0.0.0.0', port=5000)