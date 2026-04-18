from rest_framework import serializers
from .models import Airplane, Flight, Reservation
from datetime import timedelta
import datetime

class AirplaneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airplane
        fields = '__all__'

    def validate_production_year(self, value):
        current_year = datetime.date.today().year
        if value < 1900 or value > current_year:
            raise serializers.ValidationError(f"Production year must be between 1900 and {current_year}.")
        return value

class FlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flight
        fields = '__all__'

    def validate(self, data):
        airplane = data.get('airplane', getattr(self.instance, 'airplane', None))
        departure_time = data.get('departure_time', getattr(self.instance, 'departure_time', None))
        arrival_time = data.get('arrival_time', getattr(self.instance, 'arrival_time', None))

        if not airplane or not departure_time or not arrival_time:
            raise serializers.ValidationError("Airplane, departure time, and arrival time are required.")

        if arrival_time <= departure_time:
            raise serializers.ValidationError("Arrival time must be later than departure time.")

        departure = data.get('departure', getattr(self.instance, 'departure', None))
        destination = data.get('destination', getattr(self.instance, 'destination', None))
        if departure and destination and departure.strip().lower() == destination.strip().lower():
            raise serializers.ValidationError("Departure and destination cannot be the same.")

        existing_flights = Flight.objects.filter(airplane=airplane)

        # Exclude the current instance to avoid self-conflict on updates
        if self.instance:
            existing_flights = existing_flights.exclude(pk=self.instance.pk)

        for flight in existing_flights:
            if not (arrival_time + timedelta(hours=1) <= flight.departure_time or
                    flight.arrival_time + timedelta(hours=1) <= departure_time):
                raise serializers.ValidationError(
                    "Flight conflict! There must be at least a 1-hour difference between flights of the same aircraft."
                )

        return data

class ReservationSerializer(serializers.ModelSerializer):
    reservation_code = serializers.CharField(read_only=True)

    class Meta:
        model = Reservation
        fields = '__all__'

    def validate(self, data):
        flight = data.get('flight', getattr(self.instance, 'flight', None))

        if not flight:
            raise serializers.ValidationError("Flight information is required.")

        capacity = flight.airplane.capacity
        query = Reservation.objects.filter(flight=flight, status=True)

        # Exclude the current instance to avoid double-counting on updates
        if self.instance:
            query = query.exclude(pk=self.instance.pk)

        if query.count() >= capacity:
            raise serializers.ValidationError(
                "This flight is fully booked."
            )

        return data
