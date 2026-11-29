from rest_framework import serializers

from .models import Booking, Event


class EventSerializer(serializers.ModelSerializer):
    available_seats = serializers.IntegerField(required=False)

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "venue",
            "event_date",
            "total_seats",
            "available_seats",
            "ticket_price",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        if "available_seats" not in validated_data:
            validated_data["available_seats"] = validated_data["total_seats"]
        return super().create(validated_data)


class BookingSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source="event.title", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "event",
            "event_title",
            "customer_name",
            "customer_email",
            "quantity",
            "total_price",
            "created_at",
        ]
        read_only_fields = ["id", "event_title", "total_price", "created_at"]
    
    def check_duplicate(self, data):
        if Booking.objects.filter(customer_name=data["customer_name"], customer_email=data["customer_email"]).exists():
            raise serializers.ValidationError("Duplicate item.")
        return data
