from django.urls import path

from .views import BookingListCreateView, EventDetailView, EventListCreateView

urlpatterns = [
    path("events/", EventListCreateView.as_view(), name="event-list-create"),
    path("events/<int:pk>/", EventDetailView.as_view(), name="event-detail"),
    path("bookings/", BookingListCreateView.as_view(), name="booking-list-create"),
]
