from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, Event
from .serializers import BookingSerializer, EventSerializer


class EventListCreateView(APIView):
    def get(self, request):
        events = Event.objects.all()
        serializer = EventSerializer(events, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = EventSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EventDetailView(APIView):
    def get(self, request, pk):
        try:
            event = Event.objects.get(pk=pk)
        except Event.DoesNotExist:
            return Response({"error": "event not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = EventSerializer(event)
        return Response(serializer.data, status=status.HTTP_200_OK)


class BookingListCreateView(APIView):
    def get(self, request):
        bookings = Booking.objects.select_related("event").all()
        event_id = request.query_params.get("event_id")
        if event_id is not None:
            bookings = bookings.filter(event_id=event_id)
            if bookings is None:
                return Response({"error": "booking not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = BookingSerializer(bookings, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = BookingSerializer(data=request.data)
        if not (serializer.is_valid() and serializer.check_duplicate(data=request.data)):
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        event = serializer.validated_data["event"]
        quantity = serializer.validated_data["quantity"]
        total_price = event.ticket_price * quantity

        if quantity <= 0 or event.available_seats < quantity:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        event.available_seats -= quantity
        event.save()

        booking = serializer.save(total_price=total_price)
        output_serializer = BookingSerializer(booking)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)
