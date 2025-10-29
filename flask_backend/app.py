import os
from flask import Flask, request, jsonify, session, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ---------------- UPLOAD CONFIG ----------------
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ---------------- INIT ----------------
CORS(app, supports_credentials=True)
bcrypt = Bcrypt(app)
db = SQLAlchemy(app)

# ---------------- MODELS ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(255))
    profile_image = db.Column(db.String(255), nullable=True)  # store filename

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    quantity = db.Column(db.Integer)

with app.app_context():
    db.create_all()

# ---------------- ROUTES ----------------
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    hashed_pw = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    user = User(username=data['username'], password=hashed_pw)
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "User registered successfully"}), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(username=data['username']).first()
    if user and bcrypt.check_password_hash(user.password, data['password']):
        session['user'] = user.username
        return jsonify({"message": "Login successful"}), 200
    return jsonify({"message": "Invalid credentials"}), 401

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('user', None)
    return jsonify({"message": "Logged out"}), 200

@app.route('/items', methods=['GET', 'POST'])
def items():
    if request.method == 'POST':
        data = request.get_json()
        item = Item(name=data['name'], quantity=data['quantity'])
        db.session.add(item)
        db.session.commit()
        return jsonify({"message": "Item added"}), 201
    else:
        items = Item.query.all()
        return jsonify([{"id": i.id, "name": i.name, "quantity": i.quantity} for i in items])

# ---------------- PROFILE UPLOAD ----------------
@app.route('/upload_profile', methods=['POST'])
def upload_profile():
    if 'file' not in request.files or 'username' not in request.form:
        return jsonify({"message": "No file or username"}), 400

    file = request.files['file']
    username = request.form['username']

    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({"message": "Invalid file"}), 400

    filename = secure_filename(f"{username}_{file.filename}")
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    # Save filename in User table
    user = User.query.filter_by(username=username).first()
    if user:
        user.profile_image = filename
        db.session.commit()

    return jsonify({"message": "Profile uploaded", "filename": filename})

# Serve uploaded images
@app.route('/uploads/<filename>')
def get_upload(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
