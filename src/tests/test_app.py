"""Tests for the Flask warehouse interface."""

import unittest

from app import create_app


class TestWarehouseApp(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def create_warehouse(self, name="Main storage", capacity="10"):
        return self.client.post(
            "/warehouses",
            data={"name": name, "capacity": capacity},
            follow_redirects=True,
        )

    def test_create_and_list_warehouse(self):
        response = self.create_warehouse()

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Main storage", response.data)
        self.assertIn(b"10.00", response.data)

    def test_reject_invalid_warehouse(self):
        response = self.create_warehouse(name=" ", capacity="-1")

        self.assertIn(b"Enter a warehouse name.", response.data)
        self.assertNotIn(b"WAREHOUSE 01", response.data)

    def test_reject_nonpositive_capacity(self):
        response = self.create_warehouse(capacity="0")

        self.assertIn(b"Capacity must be a positive number.", response.data)
        self.assertNotIn(b"WAREHOUSE 01", response.data)

    def test_reject_duplicate_name(self):
        self.create_warehouse()
        response = self.create_warehouse(name="main storage")

        error = b"A warehouse with that name already exists."
        self.assertIn(error, response.data)

    def test_add_stock_respects_capacity(self):
        self.create_warehouse()
        response = self.client.post(
            "/warehouses/1/add",
            data={"amount": "12"},
            follow_redirects=True,
        )

        self.assertIn(b"Added 10 units", response.data)
        self.assertIn(b"10.00", response.data)

    def test_take_stock_is_limited_to_available_stock(self):
        self.create_warehouse()
        self.client.post(
            "/warehouses/1/add",
            data={"amount": "4"},
        )
        response = self.client.post(
            "/warehouses/1/take",
            data={"amount": "8"},
            follow_redirects=True,
        )

        self.assertIn(b"Only 4 units were available", response.data)
        self.assertIn(b"0.00", response.data)

    def test_invalid_stock_amount_does_not_change_balance(self):
        self.create_warehouse()
        response = self.client.post(
            "/warehouses/1/add",
            data={"amount": "nan"},
            follow_redirects=True,
        )

        self.assertIn(b"Amount must be a positive number.", response.data)
        self.assertIn(b"0.00", response.data)

    def test_unknown_warehouse_returns_not_found(self):
        response = self.client.post("/warehouses/99/add", data={"amount": "1"})

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
