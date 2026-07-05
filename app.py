from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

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

            if 
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password')
            
    return render_template('login.html')

@app.route('/dashboard')
@login_required # This protects the route! Only logged-in users get in.
def dashboard():
    # You can now check roles to restrict access to certain Google Sheet features
    if current_user.role == 'admin':
        role_message = "You have Admin rights. You can edit the Google Sheet!"
    else:
        role_message = "You have Viewer rights. You can only view the Google Sheet."
        
    return f"Hello, {current_user.username}! {role_message} <a href='/logout'>Logout</a>"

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

    app.run(debug=True)