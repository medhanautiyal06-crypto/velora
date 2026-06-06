import os
import sqlite3
import jwt
import datetime
from functools import wraps
from flask import Flask, request, jsonify, render_template, redirect, url_for, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload and database directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)

def get_db_connection():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        db = get_db_connection()
        with open(os.path.join(os.path.dirname(__file__), 'database', 'schema.sql'), mode='r') as f:
            db.executescript(f.read())
        db.commit()
        db.close()

# Initialize DB on startup
init_db()

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# JWT Authentication Decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            parts = request.headers['Authorization'].split()
            if len(parts) == 2 and parts[0] == 'Bearer':
                token = parts[1]
        
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
            
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            conn = get_db_connection()
            current_user = conn.execute('SELECT * FROM users WHERE id = ?', (data['user_id'],)).fetchone()
            conn.close()
            if not current_user:
                return jsonify({'message': 'User not found!'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired!'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Token is invalid!'}), 401
            
        return f(current_user, *args, **kwargs)
    return decorated

# -----------------------------------------
# View Routes (Serving HTML)
# -----------------------------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/dashboard')
def student_dashboard():
    return render_template('student_dashboard.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    return render_template('admin_dashboard.html')

@app.route('/uploads/<name>')
def download_file(name):
    return send_from_directory(app.config["UPLOAD_FOLDER"], name)

# -----------------------------------------
# REST API Routes
# -----------------------------------------
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', 'student') # Default to student
    
    if not name or not email or not password:
        return jsonify({'message': 'Missing data!'}), 400
        
    hashed_password = generate_password_hash(password)
    
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)',
                     (name, email, hashed_password, role))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'message': 'User already exists!'}), 400
    conn.close()
    
    return jsonify({'message': 'Registered successfully!'}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'message': 'Missing data!'}), 400
        
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    conn.close()
    
    if user and check_password_hash(user['password'], password):
        token = jwt.encode({
            'user_id': user['id'],
            'role': user['role'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }, app.config['SECRET_KEY'], algorithm="HS256")
        
        return jsonify({
            'token': token,
            'user': {
                'id': user['id'],
                'name': user['name'],
                'email': user['email'],
                'role': user['role']
            }
        })
        
    return jsonify({'message': 'Invalid credentials!'}), 401

@app.route('/api/issue/add', methods=['POST'])
@token_required
def add_issue(current_user):
    title = request.form.get('title')
    description = request.form.get('description')
    category = request.form.get('category')
    priority = request.form.get('priority')
    location = request.form.get('location')
    
    if not all([title, description, category, priority, location]):
        return jsonify({'message': 'Missing required fields!'}), 400
        
    image_filename = None
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename != '' and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
            image_filename = f"{timestamp}_{filename}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
            
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO issues (user_id, title, description, category, priority, location, image)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (current_user['id'], title, description, category, priority, location, image_filename))
    conn.commit()
    issue_id = cursor.lastrowid
    conn.close()
    
    return jsonify({'message': 'Issue reported successfully!', 'issue_id': issue_id}), 201

@app.route('/api/issue/all', methods=['GET'])
@token_required
def get_issues(current_user):
    conn = get_db_connection()
    if current_user['role'] == 'admin':
        # Admin sees all issues
        issues = conn.execute('''
            SELECT i.*, u.name as user_name 
            FROM issues i 
            JOIN users u ON i.user_id = u.id 
            ORDER BY i.created_at DESC
        ''').fetchall()
    else:
        # Student sees only their issues
        issues = conn.execute('''
            SELECT i.*, u.name as user_name 
            FROM issues i 
            JOIN users u ON i.user_id = u.id 
            WHERE i.user_id = ? 
            ORDER BY i.created_at DESC
        ''', (current_user['id'],)).fetchall()
    conn.close()
    
    return jsonify([dict(ix) for ix in issues])

@app.route('/api/issue/update', methods=['PUT'])
@token_required
def update_issue(current_user):
    if current_user['role'] != 'admin':
        return jsonify({'message': 'Unauthorized!'}), 403
        
    data = request.get_json()
    issue_id = data.get('issue_id')
    status = data.get('status')
    
    if not issue_id or not status:
        return jsonify({'message': 'Missing data!'}), 400
        
    valid_statuses = ['Pending', 'Assigned', 'In Progress', 'Resolved']
    if status not in valid_statuses:
        return jsonify({'message': 'Invalid status!'}), 400
        
    conn = get_db_connection()
    conn.execute('UPDATE issues SET status = ? WHERE id = ?', (status, issue_id))
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Issue status updated successfully!'})

@app.route('/api/feedback/add', methods=['POST'])
@token_required
def add_feedback(current_user):
    data = request.get_json()
    issue_id = data.get('issue_id')
    rating = data.get('rating')
    comments = data.get('comments', '')
    
    if not issue_id or not rating:
        return jsonify({'message': 'Missing data!'}), 400
        
    # Verify the issue belongs to the user and is resolved (optional logic, but let's just verify ownership)
    conn = get_db_connection()
    issue = conn.execute('SELECT * FROM issues WHERE id = ? AND user_id = ?', (issue_id, current_user['id'])).fetchone()
    if not issue:
        conn.close()
        return jsonify({'message': 'Issue not found or unauthorized!'}), 404
        
    conn.execute('INSERT INTO feedback (issue_id, rating, comments) VALUES (?, ?, ?)',
                 (issue_id, rating, comments))
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Feedback submitted successfully!'}), 201

if __name__ == '__main__':
    app.run(debug=True, port=5000)
