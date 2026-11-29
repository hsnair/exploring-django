import math
from decimal import Decimal

from django.core.cache import cache
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Product
from .serializers import ProductSerializer

ALLOWED_SORT_FIELDS = {"id", "name", "category", "price", "stock", "created_at"}
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100
CACHE_TIMEOUT = 60


class ProductListCreateView(APIView):
    def get(self, request):
        try:
            page = int(request.query_params.get("page", DEFAULT_PAGE))
            page_size = int(request.query_params.get("page_size", DEFAULT_PAGE_SIZE))
        except ValueError:
            return Response(
                {"detail": "page and page_size must be valid integers."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if page < 1 or page_size < 1 or page_size > MAX_PAGE_SIZE:
            return Response(
                {"detail": f"page must be >= 1 and page_size must be between 1 and {MAX_PAGE_SIZE}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sort_param = request.query_params.get("sort")
        sort_field = None
        if sort_param:
            sort_field = sort_param.lstrip("-")
            if sort_field not in ALLOWED_SORT_FIELDS:
                return Response(
                    {"detail": f"Invalid sort field: {sort_param}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        cache_key = f"products:list:page={page}:page_size={page_size}:sort={sort_param or 'id'}"
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response, status=status.HTTP_200_OK)

        queryset = Product.objects.all()

        category = request.query_params.get("category")
        min_price = request.query_params.get("min_price")
        max_price = request.query_params.get("max_price")

        if category:
            queryset = queryset.filter(category__iexact=category)
        elif min_price is not None:
            queryset = queryset.filter(price__gte=Decimal(min_price))

        if max_price is not None:
            queryset = queryset.filter(price__lte=Decimal(max_price))

        if sort_field:
            queryset = queryset.order_by(sort_field)
        else:
            queryset = queryset.order_by("id")

        total_count = queryset.count()
        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0

        start = (page - 1) * page_size
        end = start + page_size - 1
        page_items = queryset[start:end]

        serializer = ProductSerializer(page_items, many=True)
        payload = {
            "count": total_count,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "results": serializer.data,
        }
        cache.set(cache_key, payload, timeout=CACHE_TIMEOUT)
        return Response(payload, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ProductSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ProductDetailView(APIView):
    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = ProductSerializer(product)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = ProductSerializer(product, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
