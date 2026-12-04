
import unittest
from datetime import date, timedelta

import validation as v


class ValidationTests(unittest.TestCase):

    def test_valid_vin(self):
        self.assertEqual(
            v.validate_vin("TEST0000000000001"),
            "TEST0000000000001"
        )

    def test_short_vin(self):
        with self.assertRaises(ValueError):
            v.validate_vin("ABC123")

    def test_invalid_vin_characters(self):
        with self.assertRaises(ValueError):
            v.validate_vin("IIIIIIIIIIIIIIIII")

    def test_valid_mileage(self):
        self.assertEqual(
            v.validate_mileage(60000), 60000
        )

    def test_negative_mileage(self):
        with self.assertRaises(ValueError):
            v.validate_mileage(-100)

    def test_fractional_mileage(self):
        with self.assertRaises(ValueError):
            v.validate_mileage(100.5)

    def test_valid_cost(self):
        self.assertEqual(
            v.validate_cost(75.126), 75.13
        )

    def test_negative_cost(self):
        with self.assertRaises(ValueError):
            v.validate_cost(-50)

    def test_nan_cost(self):
        with self.assertRaises(ValueError):
            v.validate_cost(float("nan"))

    def test_infinite_cost(self):
        with self.assertRaises(ValueError):
            v.validate_cost(float("inf"))

    def test_valid_date(self):
        self.assertEqual(
            v.validate_date(date.today()),
            date.today()
        )

    def test_future_date(self):
        with self.assertRaises(ValueError):
            v.validate_date(
                date.today() + timedelta(days=1)
            )

    def test_valid_severity(self):
        self.assertEqual(
            v.validate_severity("Severe"),
            "Severe"
        )

    def test_invalid_severity(self):
        with self.assertRaises(ValueError):
            v.validate_severity("Unknown")

    def test_valid_diagnostic(self):
        result = v.validate_diagnostic({
            "dtc_code": "p0300"
        })

        self.assertEqual(
            result["dtc_code"], "P0300"
        )

    def test_invalid_diagnostic(self):
        with self.assertRaises(ValueError):
            v.validate_diagnostic({
                "dtc_code": "INVALID"
            })

    def test_invalid_json_structure(self):
        with self.assertRaises(ValueError):
            v.validate_diagnostic([])

    def test_empty_service_type(self):
        with self.assertRaises(ValueError):
            v.validate_service_type("   ")


if __name__ == "__main__":
    unittest.main(verbosity=2)
