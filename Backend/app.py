import os
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, jsonify, session, request, send_from_directory
from sqlalchemy import URL, text
from sqlalchemy.engine import make_url
from dotenv import load_dotenv
from flask_migrate import Migrate
from extensions import db
from auth import auth_bp
from bookings import booking_bp
from admin import admin_bp
from models import Event, Seat, User, Booking, SeatHold, Payment

load_dotenv(Path(__file__).with_name('.env'), interpolate=False)

app = Flask(__name__)
on_render = os.getenv('RENDER') == 'true'

app.config.update(
    SECRET_KEY=os.environ['SECRET_KEY'],
    SESSION_COOKIE_NAME='smartseat_session',
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=on_render,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SQLALCHEMY_ENGINE_OPTIONS={'pool_pre_ping': True},
    MAX_CONTENT_LENGTH=64 * 1024
)

database_url = os.getenv('DATABASE_URL')

if database_url:
    app.config['SQLALCHEMY_DATABASE_URI'] = make_url(
        database_url
    ).set(drivername='postgresql+psycopg')
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = URL.create(
        'postgresql+psycopg',
        username=os.environ['DB_USER'],
        password=os.environ['DB_PASSWORD'],
        host=os.environ['DB_HOST'],
        port=int(os.environ['DB_PORT']),
        database=os.environ['DB_NAME']
    )

@app.before_request
def check_origin():
    if on_render and request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
        origin = request.headers.get('Origin')
        if request.headers.get('Sec-Fetch-Site') == 'cross-site' or (
            origin and origin != os.getenv('RENDER_EXTERNAL_URL')
        ):
            return jsonify({'error': 'Invalid request origin'}), 403

db.init_app(app)
migrate = Migrate(app, db)

app.register_blueprint(auth_bp)
app.register_blueprint(booking_bp)
app.register_blueprint(admin_bp)

@app.get('/api/health')
def health():
    return jsonify({'message': 'SmartSeat backend is running'})

@app.get('/api/db-health')
def db_health():
    db.session.execute(text('SELECT 1'))
    return jsonify({'message': 'PostgreSQL connected successfully'})

@app.get('/api/events')
def get_events():
    events = db.session.scalars(
        db.select(Event).where(
            Event.starts_at > datetime.now(timezone.utc)
        ).order_by(Event.starts_at)
    ).all()

    return jsonify([
        {
            'id': event.id,
            'name': event.name,
            'description': event.description,
            'venue': event.venue,
            'starts_at': event.starts_at.isoformat()
        }
        for event in events
    ])

@app.get('/api/events/<int:event_id>/seats')
def get_seats(event_id):
    event = db.session.get(Event, event_id)
    if event is None:
        return jsonify({'error': 'Event not found'}), 404

    rows = db.session.execute(
        db.select(Seat, Booking.id, SeatHold)
        .select_from(Seat)
        .outerjoin(Booking, Booking.seat_id == Seat.id)
        .outerjoin(SeatHold, SeatHold.seat_id == Seat.id)
        .where(Seat.event_id == event_id)
        .order_by(Seat.id)
    ).all()

    now = datetime.now(timezone.utc)
    user_id = session.get('user_id')
    result = []

    for seat, booking_id, hold in rows:
        held = booking_id is None and hold is not None and hold.expires_at > now
        held_by_me = held and hold.user_id == user_id

        result.append({
            'id': seat.id,
            'label': seat.label,
            'price_paise': seat.price_paise,
            'booked': booking_id is not None,
            'held': held,
            'held_by_me': held_by_me,
            'hold_expires_at': hold.expires_at.isoformat() if held_by_me else None
        })

    return jsonify(result)

FRONTEND_DIST = Path(__file__).resolve().parent.parent / 'frontend' / 'dist'

@app.get('/')
def frontend_home():
    return send_from_directory(FRONTEND_DIST, 'index.html')

@app.get('/<path:filename>')
def frontend_files(filename):
    if filename.startswith('api/'):
        return jsonify({'error': 'Not found'}), 404
    return send_from_directory(FRONTEND_DIST, filename)