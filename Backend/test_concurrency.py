import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from http.cookiejar import CookieJar
from urllib.request import Request, build_opener, HTTPCookieProcessor
from urllib.error import HTTPError

BASE_URL = 'http://127.0.0.1:5001'


def api(client, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = Request(
        BASE_URL + path,
        data=data,
        headers={'Content-Type': 'application/json'}
    )
    try:
        with client.open(request, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def login(email, name):
    client = build_opener(HTTPCookieProcessor(CookieJar()))
    password = 'SmartSeatRace123!'
    status, result = api(client, '/api/auth/register', {
        'name': name, 'email': email, 'password': password
    })
    assert status in (201, 409), result
    status, result = api(client, '/api/auth/login', {
        'email': email, 'password': password
    })
    assert status == 200, result
    return client


if __name__ == '__main__':
    first = login('race-a@example.test', 'Race User A')
    second = login('race-b@example.test', 'Race User B')

    status, seats = api(first, '/api/events/1/seats')
    assert status == 200
    seat = next((s for s in seats if not s['booked']), None)
    assert seat is not None, 'No free seats left for testing'

    print(f"Testing seat {seat['label']} (ID {seat['id']})")
    barrier = Barrier(2, timeout=10)

    def attempt(client):
        barrier.wait()
        return api(client, f"/api/events/1/seats/{seat['id']}/book", {})

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(attempt, first)
        b = pool.submit(attempt, second)
        results = [a.result(), b.result()]

    print('User A:', results[0])
    print('User B:', results[1])

    assert sorted(status for status, _ in results) == [201, 409]
    booking_id = next(data['booking_id'] for status, data in results if status == 201)

    histories = [api(client, '/api/bookings/me') for client in (first, second)]
    assert all(status == 200 for status, _ in histories)
    matches = sum(
        booking['booking_id'] == booking_id
        for _, history in histories
        for booking in history
    )
    assert matches == 1
    print('PASS: Only one user could book the seat.')