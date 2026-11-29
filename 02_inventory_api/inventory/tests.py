from decimal import Decimal

from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Product


class ProductInventoryAPITestCase(APITestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient(raise_request_exception=False)
        self.products_url = reverse("product-list-create")

        self.seed_products = [
            Product.objects.create(
                sku="ELEC-001",
                name="Wireless Mouse",
                category="electronics",
                price=Decimal("29.99"),
                stock=50,
            ),
            Product.objects.create(
                sku="ELEC-002",
                name="Mechanical Keyboard",
                category="electronics",
                price=Decimal("129.99"),
                stock=25,
            ),
            Product.objects.create(
                sku="ELEC-003",
                name="4K Monitor",
                category="electronics",
                price=Decimal("399.99"),
                stock=10,
            ),
            Product.objects.create(
                sku="ELEC-004",
                name="USB-C Hub",
                category="electronics",
                price=Decimal("49.99"),
                stock=40,
            ),
            Product.objects.create(
                sku="BOOK-001",
                name="Django for APIs",
                category="books",
                price=Decimal("39.00"),
                stock=100,
            ),
            Product.objects.create(
                sku="BOOK-002",
                name="Two Scoops of Django",
                category="books",
                price=Decimal("55.00"),
                stock=60,
            ),
            Product.objects.create(
                sku="HOME-001",
                name="Desk Lamp",
                category="home",
                price=Decimal("34.50"),
                stock=30,
            ),
            Product.objects.create(
                sku="HOME-002",
                name="Ergonomic Chair",
                category="home",
                price=Decimal("249.00"),
                stock=15,
            ),
        ]

    def tearDown(self):
        cache.clear()

    def test_list_products_default_pagination(self):
        response = self.client.get(self.products_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 8)
        self.assertEqual(response.data["page"], 1)
        self.assertEqual(response.data["page_size"], 10)
        self.assertEqual(response.data["total_pages"], 1)
        self.assertEqual(len(response.data["results"]), 8)

    def test_create_product_returns_201(self):
        payload = {
            "sku": "ELEC-005",
            "name": "Webcam HD",
            "category": "electronics",
            "price": "79.99",
            "stock": 35,
        }
        response = self.client.post(self.products_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 9)
        self.assertEqual(response.data["sku"], "ELEC-005")
        self.assertEqual(Decimal(response.data["price"]), Decimal("79.99"))

    def test_retrieve_product_detail_and_not_found(self):
        product = self.seed_products[0]
        detail_url = reverse("product-detail", kwargs={"pk": product.pk})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], product.pk)
        self.assertEqual(response.data["sku"], "ELEC-001")

        missing_url = reverse("product-detail", kwargs={"pk": 99999})
        missing_response = self.client.get(missing_url)
        self.assertEqual(missing_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_product_updates_database(self):
        product = self.seed_products[0]
        detail_url = reverse("product-detail", kwargs={"pk": product.pk})
        response = self.client.patch(
            detail_url,
            {"price": "24.50", "stock": 42},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        product.refresh_from_db()
        self.assertEqual(product.price, Decimal("24.50"))
        self.assertEqual(product.stock, 42)

    def test_filter_by_category_and_price_range(self):
        response = self.client.get(
            self.products_url,
            {"category": "electronics", "min_price": "100"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        skus = [item["sku"] for item in response.data["results"]]
        self.assertEqual(skus, ["ELEC-002", "ELEC-003"])

        range_response = self.client.get(
            self.products_url,
            {"category": "electronics", "min_price": "40", "max_price": "200"},
        )
        self.assertEqual(range_response.status_code, status.HTTP_200_OK)
        self.assertEqual(range_response.data["count"], 2)
        range_skus = [item["sku"] for item in range_response.data["results"]]
        self.assertEqual(range_skus, ["ELEC-002", "ELEC-004"])

    def test_invalid_price_filters_return_400(self):
        bad_min = self.client.get(self.products_url, {"min_price": "not-a-number"})
        self.assertEqual(bad_min.status_code, status.HTTP_400_BAD_REQUEST)

        bad_max = self.client.get(self.products_url, {"max_price": "abc"})
        self.assertEqual(bad_max.status_code, status.HTTP_400_BAD_REQUEST)

    def test_manual_pagination_second_page(self):
        for i in range(1, 5):
            Product.objects.create(
                sku=f"EXTRA-{i:03d}",
                name=f"Extra Item {i}",
                category="accessories",
                price=Decimal("10.00") + Decimal(i),
                stock=5,
            )

        all_ids = list(Product.objects.order_by("id").values_list("id", flat=True))
        self.assertEqual(len(all_ids), 12)

        response = self.client.get(self.products_url, {"page": 2, "page_size": 5})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 12)
        self.assertEqual(response.data["page"], 2)
        self.assertEqual(response.data["page_size"], 5)
        self.assertEqual(response.data["total_pages"], 3)
        returned_ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(returned_ids, all_ids[5:10])

    def test_sort_by_price_ascending_and_descending(self):
        asc_response = self.client.get(self.products_url, {"sort": "price"})
        self.assertEqual(asc_response.status_code, status.HTTP_200_OK)
        asc_prices = [Decimal(item["price"]) for item in asc_response.data["results"]]
        self.assertEqual(asc_prices, sorted(asc_prices))

        desc_response = self.client.get(self.products_url, {"sort": "-price"})
        self.assertEqual(desc_response.status_code, status.HTTP_200_OK)
        desc_prices = [Decimal(item["price"]) for item in desc_response.data["results"]]
        self.assertEqual(desc_prices, sorted(desc_prices, reverse=True))
        self.assertEqual(desc_prices[0], Decimal("399.99"))
        self.assertEqual(desc_prices[-1], Decimal("29.99"))

    def test_filtered_queries_do_not_collide_in_cache(self):
        electronics_resp = self.client.get(
            self.products_url, {"category": "electronics"}
        )
        self.assertEqual(electronics_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(electronics_resp.data["count"], 4)

        books_resp = self.client.get(self.products_url, {"category": "books"})
        self.assertEqual(books_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(books_resp.data["count"], 2)
        self.assertTrue(
            all(item["category"] == "books" for item in books_resp.data["results"])
        )

        expensive_resp = self.client.get(self.products_url, {"min_price": "200"})
        self.assertEqual(expensive_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(expensive_resp.data["count"], 2)
        self.assertTrue(
            all(
                Decimal(item["price"]) >= Decimal("200")
                for item in expensive_resp.data["results"]
            )
        )

    def test_post_and_patch_invalidate_cached_list(self):
        initial_resp = self.client.get(self.products_url)
        self.assertEqual(initial_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(initial_resp.data["count"], 8)

        create_resp = self.client.post(
            self.products_url,
            {
                "sku": "HOME-003",
                "name": "Standing Desk",
                "category": "home",
                "price": "499.00",
                "stock": 8,
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)

        after_post_resp = self.client.get(self.products_url)
        self.assertEqual(after_post_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(after_post_resp.data["count"], 9)
        skus = [item["sku"] for item in after_post_resp.data["results"]]
        self.assertIn("HOME-003", skus)

        target = self.seed_products[0]
        detail_url = reverse("product-detail", kwargs={"pk": target.pk})
        patch_resp = self.client.patch(
            detail_url,
            {"price": "19.99", "stock": 77},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)

        after_patch_resp = self.client.get(self.products_url)
        self.assertEqual(after_patch_resp.status_code, status.HTTP_200_OK)
        updated_item = next(
            item for item in after_patch_resp.data["results"] if item["id"] == target.pk
        )
        self.assertEqual(Decimal(updated_item["price"]), Decimal("19.99"))
        self.assertEqual(updated_item["stock"], 77)
