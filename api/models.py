import string
import random
import logging
from django.db import models
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)

class Airplane(models.Model):
    tail_number = models.CharField(max_length=10, unique=True)
    model = models.CharField(max_length=100)
    capacity = models.PositiveIntegerField()
    production_year = models.IntegerField()
    status = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.tail_number} - {self.model}"

class Flight(models.Model):
    flight_number = models.CharField(max_length=20, unique=True)
    departure = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()
    airplane = models.ForeignKey(
        Airplane,
        on_delete=models.CASCADE,
        related_name='flights'
    )

    def __str__(self):
        return f"{self.flight_number}: {self.departure} -> {self.destination}"

class Reservation(models.Model):
    passenger_name = models.CharField(max_length=100)
    passenger_email = models.EmailField()
    reservation_code = models.CharField(
        max_length=10,
        unique=True,
        editable=False
    )
    flight = models.ForeignKey(
        Flight,
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    status = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def generate_unique_code(self):
        length = 7
        characters = string.ascii_uppercase + string.digits

        while True:
            code = ''.join(random.choices(characters, k=length))
            if not Reservation.objects.filter(reservation_code=code).exists():
                return code

    def send_confirmation_email(self):
        subject = f'Reservation Confirmation - {self.reservation_code}'
        message = (
            f"Dear {self.passenger_name},\n\n"
            f"Your reservation for flight {self.flight.flight_number} is confirmed.\n"
            f"Reservation Code: {self.reservation_code}\n"
            f"Route: {self.flight.departure} to {self.flight.destination}\n"
            f"Departure Time: {self.flight.departure_time}\n"
            f"Arrival Time: {self.flight.arrival_time}\n\n"
            "Safe travels!"
        )
        try:
            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,
                [self.passenger_email],
                fail_silently=False,
            )
        except Exception as e:
            logger.error("Failed to send confirmation email for reservation %s: %s", self.reservation_code, e)

    def save(self, *args, **kwargs):
        is_new = self.pk is None

        if not self.reservation_code:
            self.reservation_code = self.generate_unique_code()
        super().save(*args, **kwargs)

        if is_new:
            self.send_confirmation_email()

    def __str__(self):
        return f"{self.reservation_code} - {self.passenger_name}"
