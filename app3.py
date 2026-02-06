import sqlite3
import functools
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, render_template_string, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = 'servo_heat_secure_key'
DB_NAME = "servoheat.db"
ADMIN_PASSWORD = "servo" 

# ==========================================
# 📧 EMAIL CONFIGURATION (FILL THIS OUT)
# ==========================================
# 1. Your Gmail address
SENDER_EMAIL = "your-email@gmail.com" 
# 2. Your Google App Password (NOT your normal login password)
SENDER_PASSWORD = "xxxx xxxx xxxx xxxx" 
# ==========================================

# --- 1. Database Setup ---
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            address TEXT,
            service_type TEXT NOT NULL,
            date TEXT NOT NULL,
            time_slot TEXT NOT NULL,
            status TEXT DEFAULT 'Pending'
        )
    ''')
    # Auto-add columns if missing (for upgrades)
    c.execute("PRAGMA table_info(bookings)")
    cols = [info[1] for info in c.fetchall()]
    if 'email' not in cols: c.execute("ALTER TABLE bookings ADD COLUMN email TEXT")
    if 'address' not in cols: c.execute("ALTER TABLE bookings ADD COLUMN address TEXT")
    conn.commit()
    conn.close()

# --- 2. Email Sending Function ---
def send_email_notification(to_email, customer_name, status, service, date):
    if "your-email" in SENDER_EMAIL:
        print("⚠️ Email not configured. Skipping email send.")
        return

    subject = f"Booking Update: {status} - ServoHeat"
    
    if status == "Confirmed":
        body = f"""
        Hello {customer_name},
        
        Good news! Your booking for '{service}' on {date} has been ACCEPTED.
        
        We look forward to seeing you.
        Location: Near Power House, Cheeni Chowk, Anantnag.
        
        Regards,
        ServoHeat Team
        """
    else:
        body = f"""
        Hello {customer_name},
        
        Regarding your request for '{service}' on {date}.
        
        Unfortunately, we cannot accept this booking at this time (the slot may be full). 
        Please contact us at 9622712271 to reschedule.
        
        Regards,
        ServoHeat Team
        """

    msg = MIMEMultipart()
    msg['From'] = SENDER_EMAIL
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, to_email, msg.as_string())
        server.quit()
        print(f"✅ Email sent to {to_email}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# --- 3. Login Security Decorator ---
def login_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- 4. Templates (Styles & HTML) ---
CSS = """
<style>
    body { font-family: 'Segoe UI', sans-serif; background: #f4f4f4; margin: 0; }
    .header { background: #111; color: #D4AF37; padding: 20px; text-align: center; }
    .container { max-width: 800px; margin: 30px auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }
    .btn { padding: 10px 15px; text-decoration: none; color: white; border-radius: 4px; border: none; cursor: pointer; display: inline-block; margin: 2px;}
    .btn-gold { background: #D4AF37; color: black; font-weight: bold; }
    .btn-green { background: #28a745; }
    .btn-red { background: #dc3545; }
    input, select, textarea { width: 100%; padding: 10px; margin: 5px 0; border: 1px solid #ddd; box-sizing: border-box; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 0.9em; }
    th { background: #333; color: #D4AF37; padding: 10px; }
    td { padding: 10px; border-bottom: 1px solid #ddd; }
    .badge { padding: 4px 8px; border-radius: 4px; font-size: 0.85em; }
    .status-Pending { background: #fff3cd; color: #856404; }
    .status-Confirmed { background: #d4edda; color: #155724; }
    .status-Rejected { background: #f8d7da; color: #721c24; }
</style>
"""

HOME_HTML = CSS + """
<div class="header"><h1>🔥 ServoHeat Experience Center</h1></div>
<div class="container" style="text-align: center;">
    <h2>Welcome</h2>
    <div style="display: flex; gap: 20px; justify-content: center; margin-top: 30px;">
        <div style="border: 1px solid #ddd; padding: 20px; width: 45%;">
            <h3>For Customers</h3>
            <p>Book Hamam or Consultation</p>
            <a href="/book" class="btn btn-gold" style="width:100%">Book Now</a>
        </div>
        <div style="border: 1px solid #ddd; padding: 20px; width: 45%; background: #fafafa;">
            <h3>For Staff</h3>
            <p>Manage Requests</p>
            <a href="/admin" class="btn btn-gold" style="width:100%; background:#555; color:white;">Admin Login</a>
        </div>
    </div>
</div>
"""

BOOK_HTML = CSS + """
<div class="header"><h2>Book Appointment</h2></div>
<div class="container">
    <form method="POST">
        <label>Name</label><input name="name" required>
        <label>Phone</label><input name="phone" required>
        <label>Email (For status updates)</label><input type="email" name="email" required>
        <label>Address</label><textarea name="address"></textarea>
        <label>Service</label>
        <select name="service">
            <option>European Hamam (Spa)</option>
            <option>Home Heating Consult</option>
            <option>Maintenance</option>
        </select>
        <label>Date</label><input type="date" name="date" required>
        <label>Time</label>
        <select name="time">
            <option>10:00 AM</option><option>12:00 PM</option><option>02:00 PM</option><option>04:00 PM</option>
        </select>
        <br><br>
        <button class="btn btn-gold" style="width:100%">Submit Booking</button>
    </form>
    <br><a href="/">Back</a>
</div>
"""

ADMIN_HTML = CSS + """
<div class="header" style="display:flex; justify-content:space-between; align-items:center;">
    <span>Admin Panel</span> <a href="/logout" class="btn btn-red">Logout</a>
</div>
<div class="container" style="max-width:95%">
    <h3>Bookings</h3>
    <table>
        <tr><th>Status</th><th>Name</th><th>Contact</th><th>Service</th><th>Action</th></tr>
        {% for row in bookings %}
        <tr>
            <td><span class="badge status-{{ row['status'] }}">{{ row['status'] }}</span></td>
            <td>{{ row['customer_name'] }}</td>
            <td>{{ row['phone'] }}<br><small>{{ row['email'] }}</small></td>
            <td>{{ row['service_type'] }}<br><small>{{ row['date'] }} @ {{ row['time_slot'] }}</small></td>
            <td>
                {% if row['status'] == 'Pending' %}
                <a href="/admin/action/{{ row['id'] }}/Confirmed" class="btn btn-green">Accept</a>
                <a href="/admin/action/{{ row['id'] }}/Rejected" class="btn btn-red">Reject</a>
                {% else %}
                <a href="/admin/delete/{{ row['id'] }}" class="btn btn-red" onclick="return confirm('Delete?');">Delete</a>
                {% endif %}
            </td>
        </tr>
        {% endfor %}
    </table>
    <div style="text-align:center; margin-top:20px;"><a href="/">Back Home</a></div>
</div>
"""

LOGIN_HTML = CSS + """<div class="container" style="text-align:center; margin-top:100px;"><h2>Login</h2><form method="POST"><input type="password" name="password" placeholder="Password" style="width:50%"><br><br><button class="btn btn-gold">Login</button></form></div>"""
SUCCESS_HTML = CSS + """<div class="container" style="text-align:center; margin-top:100px;"><h1 style="color:green">✅ Sent!</h1><p>Check your email for updates.</p><a href="/" class="btn btn-gold">Home</a></div>"""

# --- 5. Routes ---

@app.route('/')
def home(): return render_template_string(HOME_HTML)

@app.route('/book', methods=['GET', 'POST'])
def book():
    if request.method == 'POST':
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO bookings (customer_name, phone, email, address, service_type, date, time_slot) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (request.form['name'], request.form['phone'], request.form['email'], request.form['address'], request.form['service'], request.form['date'], request.form['time']))
        conn.commit()
        conn.close()
        return render_template_string(SUCCESS_HTML)
    return render_template_string(BOOK_HTML)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST' and request.form['password'] == ADMIN_PASSWORD:
        session['logged_in'] = True
        return redirect(url_for('admin_dashboard'))
    return render_template_string(LOGIN_HTML)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/admin')
@login_required
def admin_dashboard():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    bookings = conn.execute("SELECT * FROM bookings ORDER BY id DESC").fetchall()
    conn.close()
    return render_template_string(ADMIN_HTML, bookings=bookings)

@app.route('/admin/action/<int:id>/<action>')
@login_required
def admin_action(id, action):
    # 1. Update Database Status
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("UPDATE bookings SET status = ? WHERE id = ?", (action, id))
    conn.commit()
    
    # 2. Get Booking Details (to send email)
    c.execute("SELECT * FROM bookings WHERE id = ?", (id,))
    booking = c.fetchone()
    conn.close()
    
    # 3. Send Email Notification
    if booking and booking['email']:
        print(f"Attempting to send email to {booking['email']}...")
        send_email_notification(booking['email'], booking['customer_name'], action, booking['service_type'], booking['date'])
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete/<int:id>')
@login_required
def delete_booking(id):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("DELETE FROM bookings WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)