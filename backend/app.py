from flask import Flask, request, jsonify, make_response
from flask_cors import CORS
import json
import os
import jwt
import datetime
from functools import wraps

app = Flask(__name__, static_folder='../frontend')
CORS(app)

# Secret key for JWT - in production, use a secure random key and store it in environment variables
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Path to the users JSON file
USERS_FILE = 'users.json'

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        if 'x-access-token' in request.headers:
            token = request.headers['x-access-token']
        
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
            
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = data['username']
        except:
            return jsonify({'message': 'Token is invalid!'}), 401
            
        return f(current_user, *args, **kwargs)
    
    return decorated

@app.route('/')
def serve():
    return app.send_static_file('login.html')

@app.route('/<path:path>')
def serve_static(path):
    return app.send_static_file(path)

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password') or not data.get('email'):
        return jsonify({'message': 'Missing required fields'}), 400
    
    users = load_users()
    
    if data['username'] in users:
        return jsonify({'message': 'Username already exists'}), 400
    
    # In a real application, you should hash the password before storing it
    users[data['username']] = {
        'email': data['email'],
        'password': data['password']  # In production, use password hashing like bcrypt
    }
    
    save_users(users)
    
    return jsonify({'message': 'User registered successfully'}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'message': 'Missing username or password'}), 400
    
    users = load_users()
    
    if data['username'] not in users or users[data['username']]['password'] != data['password']:
        return jsonify({'message': 'Invalid username or password'}), 401
    
    # Create JWT token
    token = jwt.encode(
        {
            'username': data['username'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        },
        app.config['SECRET_KEY'],
        algorithm="HS256"
    )
    
    return jsonify({
        'message': 'Login successful',
        'token': token,
        'username': data['username']
    }), 200

@app.route('/api/user', methods=['GET'])
@token_required
def get_user(current_user):
    users = load_users()
    if current_user not in users:
        return jsonify({'message': 'User not found'}), 404
        
    user_data = users[current_user].copy()
    # Don't return the password hash in the response
    if 'password' in user_data:
        del user_data['password']
        
    return jsonify({
        'username': current_user,
        **user_data
    }), 200

if __name__ == '__main__':
    # Create users file if it doesn't exist
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w') as f:
            json.dump({}, f)
    
    # For development
    app.run(debug=True, host='0.0.0.0', port=5000)
