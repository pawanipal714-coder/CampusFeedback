import os
from flask import Flask, render_template, request, redirect, url_for, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, User, Complaint
from ml_priority import get_priority

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey_campusfeedback'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///campusfeedback.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.before_request
def before_request():
    g.user = current_user

# ==========================================
# AUTHENTICATION ROUTES
# ==========================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('dashboard_admin'))
        return redirect(url_for('dashboard_student'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            if user.role == 'admin':
                return redirect(url_for('dashboard_admin'))
            return redirect(url_for('dashboard_student'))
        else:
            flash('Invalid email or password. Please try again.', 'error')
            
    return render_template('index.html', show_login=True)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Email address already exists', 'error')
            return redirect(url_for('register'))
            
        new_user = User(
            username=username, 
            email=email, 
            password_hash=generate_password_hash(password, method='pbkdf2:sha256'),
            role='student'
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('login'))
        
    return render_template('index.html', show_register=True)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# ==========================================
# MAIN APP ROUTES
# ==========================================
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('dashboard_admin'))
        return redirect(url_for('dashboard_student'))
    return render_template('index.html')

@app.route('/student/dashboard')
@login_required
def dashboard_student():
    if current_user.role != 'student':
        return redirect(url_for('dashboard_admin'))
        
    complaints = Complaint.query.filter_by(user_id=current_user.id).order_by(Complaint.created_at.desc()).all()
    return render_template('dashboard_student.html', complaints=complaints)

@app.route('/student/submit', methods=['GET', 'POST'])
@login_required
def submit_complaint():
    if current_user.role != 'student':
        return redirect(url_for('dashboard_admin'))
        
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        
        # Predict priority using ML
        priority = get_priority(title, description)
        
        new_complaint = Complaint(
            title=title,
            description=description,
            category=category,
            priority=priority,
            user_id=current_user.id
        )
        db.session.add(new_complaint)
        db.session.commit()
        
        flash('Complaint submitted successfully! Priority assigned: ' + priority, 'success')
        return redirect(url_for('dashboard_student'))
        
    return render_template('submit_complaint.html')

@app.route('/admin/dashboard')
@login_required
def dashboard_admin():
    if current_user.role != 'admin':
        return redirect(url_for('dashboard_student'))
    
    # Filter by status if provided
    status_filter = request.args.get('status')
    if status_filter and status_filter != 'All':
        complaints = Complaint.query.filter_by(status=status_filter).order_by(Complaint.created_at.desc()).all()
    else:
        complaints = Complaint.query.order_by(Complaint.created_at.desc()).all()
        
    # Calculate stats
    total = Complaint.query.count()
    pending = Complaint.query.filter_by(status='Pending').count()
    resolved = Complaint.query.filter_by(status='Resolved').count()
    
    return render_template('dashboard_admin.html', complaints=complaints, total=total, pending=pending, resolved=resolved, status_filter=status_filter)

@app.route('/admin/update_status/<int:complaint_id>', methods=['POST'])
@login_required
def update_status(complaint_id):
    if current_user.role != 'admin':
        return redirect(url_for('dashboard_student'))
        
    complaint = Complaint.query.get_or_404(complaint_id)
    new_status = request.form.get('status')
    resolution_notes = request.form.get('resolution_notes')
    
    if new_status in ['Pending', 'In Progress', 'Resolved']:
        complaint.status = new_status
        if resolution_notes:
            complaint.resolution_notes = resolution_notes
        db.session.commit()
        flash(f'Complaint #{complaint.id} status updated to {new_status}.', 'success')
        
    return redirect(url_for('dashboard_admin'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
