from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import csv
import requests
from io import StringIO
import time

# ... your Flask and DB setup code ...

app = Flask(__name__)
app.config['SECRET_KEY'] = 'Maduruwa'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///NOTthePASSWORDS.db'

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login' 

# ----------------------------------------
# THE DATABASE MODEL
# ----------------------------------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, unique=True, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False) # e.g., 'admin', 'phi'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ----------------------------------------
# ROUTES (Login, Logout, and Protected)
# ----------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        # Check if user exists and password is correct
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password')
            
    return render_template('login.html')

@app.route('/dashboard')
@login_required # Keeps unauthorized users out entirely
def dashboard():
    # 1. Route for Admins
    if current_user.role == 'admin':
        return render_template('admin_homepage.html', user=current_user)
        
    # 2. Route for PHIs
    elif current_user.role == 'phi':
        return render_template('phi_homepage.html', user=current_user)
        
    # 3. Fallback/Catch-all if someone has an undefined role
    else:
        return "Access Denied: Role not recognized.", 403

@app.route('/admin/view_data')
@login_required
def view_data():
    if current_user.role != 'admin':
        return "Access Denied", 403
        
    try:
        # 1. Your Sheet ID extracted from your link
        sheet_id = "1Sg1WYeimd5MwDkgcyhfjxWl8NNyb5JBaC0eQIg1dIuk"
        
        # 2. Convert the link into a direct CSV download export URL
        csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
        
        # 3. Fetch the public data over the web safely
        response = requests.get(csv_url)
        response.raise_for_status() # Make sure the request worked
        
        # 4. Parse the CSV data text into a list of row dictionaries
        csv_data = StringIO(response.text)
        reader = csv.DictReader(csv_data)
        sheet_rows = list(reader)
        
        return render_template('view_data.html', rows=sheet_rows)
        
    except Exception as e:
        return f"Error downloading Google Sheet data: {e}"

@app.route('/admin/add_user')  # Note the hyphen and /admin/ prefix
def add_user():
    return render_template('add_user.html')


# --- PHI ONLY: SEARCH PATIENTS BY POSTAL CODE ---
@app.route('/phi/search', methods=['GET', 'POST'])
@login_required
def phi_search():
    if current_user.role != 'phi':
        return "Access Denied", 403
        
    filtered_rows = []
    search_query = request.form.get('postal_code', '').strip()
    
    if request.method == 'POST' and search_query:
        try:
            sheet_id = "1Sg1WYeimd5MwDkgcyhfjxWl8NNyb5JBaC0eQIg1dIuk"
            csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
            response = requests.get(csv_url)
            response.raise_for_status()
            
            reader = csv.DictReader(StringIO(response.text))
            # Filter rows where the 'Postal Code' matches the search query
            filtered_rows = [row for row in reader if row.get('Postal Code', '').strip() == search_query]
        except Exception as e:
            flash(f"Error fetching data: {e}")
            
    return render_template('phi_search.html', rows=filtered_rows, search_query=search_query)


@app.route('/phi/map')
@login_required
def phi_map():
    if current_user.role != 'phi':
        return "Access Denied", 403
    try:
        sheet_id = "1Sg1WYeimd5MwDkgcyhfjxWl8NNyb5JBaC0eQIg1dIuk"
        csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
        response = requests.get(csv_url)
        response.raise_for_status()
        
        reader = csv.DictReader(StringIO(response.text))
        sheet_rows = list(reader)
        
        return render_template('phi_map.html', rows=sheet_rows)
    except Exception as e:
        return f"Error: {e}"

        
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
def hello_world():
    # Flask automatically looks inside the 'templates' folder for this file
    return render_template('index.html')



if __name__ == '__main__':
    # Automatically creates the database.db file if it doesn't exist
    with app.app_context():
        db.create_all()
        
        # Optional: Create a default admin user if the DB is brand new/empty
        if not User.query.filter_by(username='admin').first():
            hashed_pw = generate_password_hash('admin123')
            admin_user = User(username='admin', password_hash=hashed_pw, role='admin')
            db.session.add(admin_user)
            db.session.commit()
            print("Default admin account created: admin / admin123")

        if not User.query.filter_by(username='phi_user').first():
            db.session.add(User(username='phi_user', password_hash=generate_password_hash('phi123'), role='phi'))
            db.session.commit()

    app.run(debug=True)