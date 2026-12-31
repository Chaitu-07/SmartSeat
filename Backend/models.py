from extensions import db

class Event(db.Model):
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    venue = db.Column(db.String(150), nullable=False)
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False)

class Seat(db.Model):
    __tablename__ = 'seats'

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    label = db.Column(db.String(10), nullable=False)
    price_paise = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        db.UniqueConstraint('event_id', 'label', name='uq_event_seat'),
        db.CheckConstraint('price_paise >= 0', name='ck_seat_price')
    )

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(254), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')

    __table_args__ = (
        db.UniqueConstraint('email', name='uq_users_email'),
        db.CheckConstraint("role IN ('user', 'admin')", name='ck_user_role')
    )

class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    seat_id = db.Column(db.Integer, db.ForeignKey('seats.id'), nullable=False)
    price_paise = db.Column(db.Integer, nullable=False)
    booked_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    __table_args__ = (
        db.UniqueConstraint('seat_id', name='uq_booking_seat'),
        db.CheckConstraint('price_paise >= 0', name='ck_booking_price')
    )

class SeatHold(db.Model):
    __tablename__ = 'seat_holds'

    seat_id = db.Column(
        db.Integer,
        db.ForeignKey('seats.id'),
        primary_key=True
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False,
        index=True
    )
    expires_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False
    )

class Payment(db.Model):
    __tablename__ = 'payments'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=False)
    reference = db.Column(db.String(40), nullable=False)
    amount_paise = db.Column(db.Integer, nullable=False)
    method = db.Column(db.String(20), nullable=False, default='mock')
    paid_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    __table_args__ = (
        db.UniqueConstraint('booking_id', name='uq_payment_booking'),
        db.UniqueConstraint('reference', name='uq_payment_reference'),
        db.CheckConstraint('amount_paise >= 0', name='ck_payment_amount')
    )