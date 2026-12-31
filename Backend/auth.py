import re
from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from extensions import db
from models import User

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def public_user(user):
    return {
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'role': user.role
    }


@auth_bp.post('/register')
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'JSON body required'}), 400

    name = data.get('name', '')
    email = data.get('email', '')
    password = data.get('password', '')

    if not all(isinstance(v, str) for v in (name, email, password)):
        return jsonify({'error': 'Invalid input'}), 400

    name = name.strip()
    email = email.strip().lower()

    if not 2 <= len(name) <= 100:
        return jsonify({'error': 'Enter a valid name'}), 400
    if len(email) > 254 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        return jsonify({'error': 'Enter a valid email'}), 400
    if not 12 <= len(password) <= 128:
        return jsonify({'error': 'Password must have 12–128 characters'}), 400

    user = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role='user'
    )

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Email already registered'}), 409

    return jsonify({'message': 'Registration successful'}), 201


@auth_bp.post('/login')
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'JSON body required'}), 400

    email = data.get('email', '')
    password = data.get('password', '')
    if not isinstance(email, str) or not isinstance(password, str) or len(password) > 128:
        return jsonify({'error': 'Invalid credentials'}), 401

    user = db.session.scalar(
        db.select(User).where(User.email == email.strip().lower())
    )

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'error': 'Invalid email or password'}), 401

    session.clear()
    session['user_id'] = user.id
    return jsonify(public_user(user))


@auth_bp.get('/me')
def me():
    user_id = session.get('user_id')
    user = db.session.get(User, user_id) if user_id else None

    if user is None:
        return jsonify({'error': 'Not logged in'}), 401

    return jsonify(public_user(user))


@auth_bp.post('/logout')
def logout():
    if not request.is_json:
        return jsonify({'error': 'JSON body required'}), 400
    session.clear()
    return jsonify({'message': 'Logged out successfully'})