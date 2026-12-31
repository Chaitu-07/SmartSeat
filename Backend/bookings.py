from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify, session
from sqlalchemy.dialects.postgresql import insert
from extensions import db
from uuid import uuid4
from models import User, Event, Seat, Booking, SeatHold, Payment

booking_bp = Blueprint('bookings', __name__, url_prefix='/api')
HOLD_MINUTES = 2


def current_user_id():
    user_id = session.get('user_id')
    return user_id if user_id and db.session.get(User, user_id) else None


def locked_seat(event_id, seat_id):
    return db.session.scalar(
        db.select(Seat)
        .where(Seat.id == seat_id, Seat.event_id == event_id)
        .with_for_update()
    )


@booking_bp.post('/events/<int:event_id>/seats/<int:seat_id>/hold')
def hold_seat(event_id, seat_id):
    if not request.is_json:
        return jsonify({'error': 'JSON body required'}), 400

    user_id = current_user_id()
    if not user_id:
        return jsonify({'error': 'Please log in first'}), 401

    seat = locked_seat(event_id, seat_id)
    if seat is None:
        return jsonify({'error': 'Seat not found'}), 404

    now = datetime.now(timezone.utc)
    event = db.session.get(Event, event_id)
    if event.starts_at <= now:
        return jsonify({'error': 'This event has already started'}), 409

    existing_booking = db.session.scalar(
        db.select(Booking.id).where(Booking.seat_id == seat_id)
    )
    if existing_booking is not None:
        return jsonify({'error': 'This seat is already booked'}), 409

    hold = db.session.get(SeatHold, seat_id)

    if hold and hold.expires_at > now:
        if hold.user_id != user_id:
            return jsonify({'error': 'Another user has reserved this seat'}), 409
        expires_at = hold.expires_at
    else:
        expires_at = min(now + timedelta(minutes=HOLD_MINUTES), event.starts_at)
        if hold:
            hold.user_id = user_id
            hold.expires_at = expires_at
        else:
            db.session.add(SeatHold(
                seat_id=seat_id, user_id=user_id, expires_at=expires_at
            ))

    db.session.commit()
    return jsonify({'message': 'Seat reserved', 'expires_at': expires_at.isoformat()}), 200


@booking_bp.post('/events/<int:event_id>/seats/<int:seat_id>/release')
def release_seat(event_id, seat_id):
    if not request.is_json:
        return jsonify({'error': 'JSON body required'}), 400

    user_id = current_user_id()
    if not user_id:
        return jsonify({'error': 'Please log in first'}), 401

    seat = locked_seat(event_id, seat_id)
    if seat is None:
        return jsonify({'error': 'Seat not found'}), 404

    hold = db.session.get(SeatHold, seat_id)
    if hold:
        if hold.user_id != user_id:
            return jsonify({'error': 'This reservation belongs to another user'}), 403
        db.session.delete(hold)

    db.session.commit()
    return jsonify({'message': 'Reservation released'})


@booking_bp.post('/events/<int:event_id>/seats/<int:seat_id>/book')
def book_seat(event_id, seat_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'JSON body required'}), 400

    user_id = current_user_id()
    if not user_id:
        return jsonify({'error': 'Please log in first'}), 401

    seat = locked_seat(event_id, seat_id)
    if seat is None:
        return jsonify({'error': 'Seat not found'}), 404

    now = datetime.now(timezone.utc)
    event = db.session.get(Event, event_id)
    if event.starts_at <= now:
        return jsonify({'error': 'This event has already started'}), 409

    hold = db.session.get(SeatHold, seat_id)
    active_hold = hold is not None and hold.expires_at > now

    if active_hold and hold.user_id != user_id:
        return jsonify({'error': 'Another user has reserved this seat'}), 409

    if data.get('require_hold') is True and not active_hold:
        return jsonify({'error': 'Your reservation has expired. Reserve the seat again.'}), 409

    payment_result = data.get('payment_result', 'success')
    if payment_result not in ('success', 'failure'):
        return jsonify({'error': 'Invalid simulated payment result'}), 400

    if payment_result == 'failure':
        return jsonify({'error': 'Simulated payment declined. You can retry before your reservation expires.'}), 402

    price = seat.price_paise
    label = seat.label

    statement = (
        insert(Booking.__table__)
        .values(user_id=user_id, seat_id=seat_id, price_paise=price)
        .on_conflict_do_nothing(constraint='uq_booking_seat')
        .returning(Booking.__table__.c.id)
    )

    booking_id = db.session.execute(statement).scalar_one_or_none()
    if booking_id is None:
        db.session.rollback()
        return jsonify({'error': 'This seat is already booked'}), 409

    reference = 'mock-' + uuid4().hex
    db.session.add(Payment(
        booking_id=booking_id,
        reference=reference,
        amount_paise=price,
        method='mock'
    ))

    if hold:
        db.session.delete(hold)

    db.session.commit()
    return jsonify({
        'message': 'Simulated payment successful. Booking confirmed!',
        'booking_id': booking_id,
        'payment_reference': reference,
        'seat': label,
        'price_paise': price
    }), 201


@booking_bp.get('/bookings/me')
def my_bookings():
    user_id = current_user_id()
    if not user_id:
        return jsonify({'error': 'Please log in first'}), 401

    rows = db.session.execute(
        db.select(Booking, Seat, Event, Payment)
        .select_from(Booking)
        .join(Seat, Seat.id == Booking.seat_id)
        .join(Event, Event.id == Seat.event_id)
        .outerjoin(Payment, Payment.booking_id == Booking.id)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc())
    ).all()

    return jsonify([
        {
            'booking_id': booking.id,
            'event_name': event.name,
            'venue': event.venue,
            'seat': seat.label,
            'price_paise': booking.price_paise,
            'booked_at': booking.booked_at.isoformat(),
            'starts_at': event.starts_at.isoformat(),
            'payment_reference': payment.reference if payment else None
        }
        for booking, seat, event, payment in rows
    ])