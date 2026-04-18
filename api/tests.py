from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from datetime import timedelta
from .models import Airplane, Flight, Reservation


def make_airplane(**kwargs):
    defaults = {
        'tail_number': 'TC-TEST',
        'model': 'Boeing 737',
        'capacity': 10,
        'production_year': 2010,
    }
    defaults.update(kwargs)
    return Airplane.objects.create(**defaults)


def make_flight(airplane, offset_hours=0, duration_hours=2, **kwargs):
    base = timezone.now() + timedelta(hours=offset_hours)
    defaults = {
        'flight_number': f'TK{offset_hours:03}',
        'departure': 'Istanbul',
        'destination': 'Ankara',
        'departure_time': base,
        'arrival_time': base + timedelta(hours=duration_hours),
        'airplane': airplane,
    }
    defaults.update(kwargs)
    return Flight.objects.create(**defaults)


class FlightConflictTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.airplane = make_airplane()
        self.existing = make_flight(self.airplane, offset_hours=0, duration_hours=2)

    def post_flight(self, departure_time, arrival_time, flight_number='TK999'):
        return self.client.post('/flights/', {
            'flight_number': flight_number,
            'departure': 'Istanbul',
            'destination': 'Ankara',
            'departure_time': departure_time.isoformat(),
            'arrival_time': arrival_time.isoformat(),
            'airplane': self.airplane.pk,
        }, format='json')

    def test_arrival_before_departure_is_rejected(self):
        now = timezone.now() + timedelta(hours=10)
        response = self.post_flight(now, now - timedelta(hours=1))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_overlapping_flight_is_rejected(self):
        dep = self.existing.departure_time + timedelta(minutes=30)
        arr = dep + timedelta(hours=2)
        response = self.post_flight(dep, arr)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_flight_within_one_hour_buffer_is_rejected(self):
        dep = self.existing.arrival_time + timedelta(minutes=30)
        arr = dep + timedelta(hours=2)
        response = self.post_flight(dep, arr)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_flight_after_one_hour_buffer_is_accepted(self):
        dep = self.existing.arrival_time + timedelta(hours=1)
        arr = dep + timedelta(hours=2)
        response = self.post_flight(dep, arr)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_conflict_check_is_isolated_to_same_airplane(self):
        other = make_airplane(tail_number='TC-OTHER')
        dep = self.existing.departure_time
        arr = self.existing.arrival_time
        response = self.client.post('/flights/', {
            'flight_number': 'TK998',
            'departure': 'Istanbul',
            'destination': 'Ankara',
            'departure_time': dep.isoformat(),
            'arrival_time': arr.isoformat(),
            'airplane': other.pk,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class OccupancyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.airplane = make_airplane(capacity=2)
        self.flight = make_flight(self.airplane, offset_hours=5)

    def make_reservation(self, name='John Doe', email='john@example.com'):
        return self.client.post('/reservations/', {
            'passenger_name': name,
            'passenger_email': email,
            'flight': self.flight.pk,
        }, format='json')

    def test_reservation_within_capacity_is_accepted(self):
        response = self.make_reservation()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_reservation_beyond_capacity_is_rejected(self):
        self.make_reservation(name='Passenger 1', email='p1@example.com')
        self.make_reservation(name='Passenger 2', email='p2@example.com')
        response = self.make_reservation(name='Passenger 3', email='p3@example.com')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_inactive_reservation_does_not_count_toward_capacity(self):
        r1 = self.make_reservation(name='Passenger 1', email='p1@example.com')
        self.make_reservation(name='Passenger 2', email='p2@example.com')

        self.client.patch(f'/reservations/{r1.data["id"]}/', {'status': False}, format='json')

        response = self.make_reservation(name='Passenger 3', email='p3@example.com')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class ReservationCodeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.airplane = make_airplane()
        self.flight = make_flight(self.airplane, offset_hours=5)

    def test_reservation_code_is_auto_generated(self):
        response = self.client.post('/reservations/', {
            'passenger_name': 'Jane Doe',
            'passenger_email': 'jane@example.com',
            'flight': self.flight.pk,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        code = response.data['reservation_code']
        self.assertEqual(len(code), 7)
        self.assertTrue(code.isalnum())
        self.assertEqual(code, code.upper())

    def test_reservation_codes_are_unique(self):
        airplane = make_airplane(tail_number='TC-BIG', capacity=100)
        flight = make_flight(airplane, offset_hours=5, flight_number='TK500')
        codes = set()
        for i in range(20):
            r = self.client.post('/reservations/', {
                'passenger_name': f'Passenger {i}',
                'passenger_email': f'p{i}@example.com',
                'flight': flight.pk,
            }, format='json')
            self.assertEqual(r.status_code, status.HTTP_201_CREATED)
            codes.add(r.data['reservation_code'])
        self.assertEqual(len(codes), 20)


class AirplaneEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_create_airplane(self):
        response = self.client.post('/airplanes/', {
            'tail_number': 'TC-AAA',
            'model': 'Airbus A320',
            'capacity': 180,
            'production_year': 2015,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_list_airplanes(self):
        make_airplane()
        response = self.client.get('/airplanes/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_airplane_flights_nested_route(self):
        airplane = make_airplane()
        make_flight(airplane, offset_hours=5)
        response = self.client.get(f'/airplanes/{airplane.pk}/flights/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
