from flask import Flask, render_template, request, flash, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import os
import pandas as pd

import numpy as np
import requests
from werkzeug.utils import secure_filename
from datetime import datetime

# Configuration
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SECRET_KEY'] = 'your_secret_key'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}


os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# User model
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

# Load user
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Home route
@app.route('/')
@login_required
def home():
    return render_template('index.html')

# Register route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'danger')
            return redirect(url_for('register'))
        
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('home'))
        flash('Invalid credentials!', 'danger')
    return render_template('login.html')

# Logout route
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('login'))

# Plant identification route
@app.route('/identify', methods=['POST'])
@login_required
def identify():
    if 'image' not in request.files:
        flash('No file uploaded!', 'danger')
        return redirect(url_for('home'))
    
    image = request.files['image']
    if image.filename == '':
        flash('No selected file!', 'danger')
        return redirect(url_for('home'))
    
    filename = secure_filename(image.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    image.save(filepath)
    
    api_url = "https://my-api.plantnet.org/v2/identify/all"
    api_key = "2b10AgX9LS0oGoIWZeDphXFbqO"
    files = {'images': open(filepath, 'rb')}
    params = {'api-key': api_key}
    response = requests.post(api_url, files=files, params=params)
    
    if response.status_code:
        data = response.json()
        family_name = data.get('results', [{}])[0].get('species', {}).get('family', 'Unknown')
        session['family_name'] = family_name
        print(f'Identified Family: {family_name}', 'success')
    else:
        print('Error identifying plant. Try again.', 'danger')
    
    return redirect(url_for('home'))


@app.route('/get_family_details', methods=['POST'])
def get_family_details():
    try:
        # 1. Get JSON data from request
        data = request.get_json()
        if not data or 'family' not in data:
            return jsonify({'error': 'Invalid request, missing family name'}), 400

        # 2. Extract family name
        family_name = str(data['family']).strip()

        # 3. Check if dataset exists
        dataset_path = 'new_dataset.xlsx'
        if not os.path.exists(dataset_path):
            return jsonify({'error': 'Dataset not found'}), 404

        # 4. Load dataset
        df = pd.read_excel(dataset_path)

        # 5. Ensure 'Family' column exists
        if 'Family' not in df.columns:
            return jsonify({'error': 'Missing "Family" column in dataset'}), 500

        df['Family'] = df['Family'].astype(str).str.strip()

        # 6. Filter dataset based on family name
        details = df[df['Family'].str.lower() == family_name.lower()]

        if details.empty:
            return jsonify({'family_name': family_name, 'details': [], 'message': 'No matching records found'})

        # 7. Convert to JSON (fix NaN values)
        details_json = details.fillna("N/A").to_dict(orient='records')

        return jsonify({'family_name': family_name, 'details': details_json})

    except Exception as e:
        return jsonify({'error': 'Internal server error', 'message': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
