from datetime import datetime, timedelta, timezone
from app import app
from extensions import db
from models import Event, Seat

sample_events = [
    ('Tech Connect', 'Technology and innovation conference', 'Hyderabad Convention Centre'),
    ('Comedy Night', 'An evening of stand-up comedy', 'City Auditorium'),
    ('The Grand Theatre', 'Live theatre performance', 'Royal Theatre')
]

with app.app_context():
    now = datetime.now(timezone.utc)

    for index, (name, description, venue) in enumerate(sample_events):
        existing = db.session.execute(
            db.select(Event).where(
                Event.name == name,
                Event.venue == venue,
                Event.starts_at > now
            )
        ).scalars().first()

        if existing:
            continue

        event = Event(
            name=name,
            description=description,
            venue=venue,
            starts_at=now + timedelta(days=7 + index * 3)
        )

        db.session.add(event)
        db.session.flush()

        for row, price in [('A', 75000), ('B', 50000), ('C', 35000)]:
            for number in range(1, 11):
                seat = Seat(
                    event_id=event.id,
                    label=f'{row}{number}',
                    price_paise=price
                )
                db.session.add(seat)

    db.session.commit()
    print('Sample data added successfully')