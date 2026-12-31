from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from test_concurrency import api, login

first = login('race-a@example.test', 'Race User A')
second = login('race-b@example.test', 'Race User B')
clients = [first, second]

status, events = api(first, '/api/events')
assert status == 200

chosen = None
for event in events:
    if datetime.fromisoformat(event['starts_at']) <= datetime.now(timezone.utc):
        continue
    status, seats = api(first, f"/api/events/{event['id']}/seats")
    assert status == 200
    seat = next((s for s in reversed(seats) if not s['booked'] and not s['held']), None)
    if seat:
        chosen = (event, seat)
        break

assert chosen is not None, 'No available seat for testing'
event, seat = chosen
base = f"/api/events/{event['id']}/seats/{seat['id']}"
print('Testing:', event['name'], seat['label'])


def race(path, body):
    barrier = Barrier(2, timeout=10)

    def attempt(client):
        barrier.wait()
        return api(client, path, body)

    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(attempt, client) for client in clients]
        return [task.result() for task in tasks]


holds = race(base + '/hold', {})
print('Reservation race:', holds)
assert sorted(code for code, _ in holds) == [200, 409]
winner = holds.index(next(result for result in holds if result[0] == 200))

status, before = api(clients[winner], '/api/bookings/me')
assert status == 200
status, decline = api(clients[winner], base + '/book', {
    'require_hold': True, 'payment_result': 'failure'
})
print('Simulated decline:', status, decline)
assert status == 402
status, after = api(clients[winner], '/api/bookings/me')
assert status == 200 and after == before

results = race(base + '/book', {
    'require_hold': True, 'payment_result': 'success'
})
print('Booking race:', results)
assert sorted(code for code, _ in results) == [201, 409]
assert results[winner][0] == 201

booking = results[winner][1]
assert booking['payment_reference'].startswith('mock-')

for i, client in enumerate(clients):
    status, history = api(client, '/api/bookings/me')
    assert status == 200
    matches = [item for item in history if item['booking_id'] == booking['booking_id']]
    assert len(matches) == (1 if i == winner else 0)
    if matches:
        assert matches[0]['payment_reference'] == booking['payment_reference']

print('PASS: One hold, no booking on decline, one successful booking and mock payment.')