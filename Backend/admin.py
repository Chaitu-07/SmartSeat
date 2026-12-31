from flask import Blueprint, jsonify, session
from extensions import db
from models import User, Event, Seat, Booking, Payment
from datetime import datetime, timezone
from flask import request

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


@admin_bp.before_request
def require_admin():
    user_id = session.get('user_id')
    user = db.session.get(User, user_id) if user_id else None

    if user is None:
        return jsonify({'error': 'Please log in first'}), 401
    if user.role != 'admin':
        return jsonify({'error': 'Admin access required'}), 403


@admin_bp.get('/summary')
def summary():
    rows = db.session.execute(
        db.select(
            Event.id,
            Event.name,
            db.func.count(Seat.id).label('total_seats'),
            db.func.count(Booking.id).label('confirmed_bookings'),
            db.func.count(Payment.id).label('mock_payments'),
            db.func.coalesce(db.func.sum(Payment.amount_paise), 0).label('mock_total_paise')
        )
        .select_from(Event)
        .outerjoin(Seat, Seat.event_id == Event.id)
        .outerjoin(Booking, Booking.seat_id == Seat.id)
        .outerjoin(Payment, Payment.booking_id == Booking.id)
        .group_by(Event.id, Event.name, Event.starts_at)
        .order_by(Event.starts_at)
    ).all()

    events = [
        {
            'id': row.id,
            'name': row.name,
            'total_seats': row.total_seats,
            'confirmed_bookings': row.confirmed_bookings,
            'mock_payments': row.mock_payments,
            'mock_total_paise': row.mock_total_paise
        }
        for row in rows
    ]

    return jsonify({
        'total_events': len(events),
        'total_seats': sum(event['total_seats'] for event in events),
        'total_bookings': sum(event['confirmed_bookings'] for event in events),
        'total_mock_payments': sum(event['mock_payments'] for event in events),
        'mock_total_paise': sum(event['mock_total_paise'] for event in events),
        'events': events
    })

@admin_bp.post('/events')
def create_event():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'JSON body required'}), 400

    name = data.get('name', '')
    description = data.get('description', '')
    venue = data.get('venue', '')
    starts_at = data.get('starts_at')
    prices = data.get('prices')

    if not all(isinstance(value, str) for value in (name, description, venue)):
        return jsonify({'error': 'Invalid event details'}), 400

    name, description, venue = name.strip(), description.strip(), venue.strip()
    if not 2 <= len(name) <= 150 or not 2 <= len(venue) <= 150 or len(description) > 1000:
        return jsonify({'error': 'Enter valid event details'}), 400

    try:
        event_time = datetime.fromisoformat(starts_at)
        if event_time.utcoffset() is None or event_time <= datetime.now(timezone.utc):
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({'error': 'Choose a future event date and time'}), 400

    if not isinstance(prices, dict) or any(
        type(prices.get(row)) is not int or not 1 <= prices[row] <= 100000
        for row in ('A', 'B', 'C')
    ):
        return jsonify({'error': 'Enter valid whole-rupee prices for all rows'}), 400

    event = Event(
        name=name,
        description=description,
        venue=venue,
        starts_at=event_time
    )
    db.session.add(event)
    db.session.flush()
    event_id = event.id

    for row in ('A', 'B', 'C'):
        for number in range(1, 11):
            db.session.add(Seat(
                event_id=event_id,
                label=f'{row}{number}',
                price_paise=prices[row] * 100
            ))

    db.session.commit()
    return jsonify({
        'message': 'Event created with 30 seats',
        'event_id': event_id
    }), 201