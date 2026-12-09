import unittest

from serial_logger import Reading, parse_reading


class ParseReadingTests(unittest.TestCase):
    def test_parses_firmware_record(self):
        self.assertEqual(
            parse_reading("DATA,1234,5.123,456.700,2337.600,0.000650"),
            Reading(1234, 5.123, 456.7, 2337.6, 0.00065),
        )

    def test_ignores_non_measurement_lines(self):
        self.assertIsNone(parse_reading("# Power meter ready"))
        self.assertIsNone(parse_reading(""))

    def test_rejects_malformed_measurement(self):
        with self.assertRaisesRegex(ValueError, "five comma-separated"):
            parse_reading("DATA,1,5.0,2.0")

    def test_rejects_non_numeric_measurement(self):
        with self.assertRaisesRegex(ValueError, "must be numeric"):
            parse_reading("DATA,up,5.0,2.0,10.0,0.1")

    def test_rejects_non_finite_measurement(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            parse_reading("DATA,1,nan,2.0,10.0,0.1")

    def test_rejects_negative_uptime(self):
        with self.assertRaisesRegex(ValueError, "must not be negative"):
            parse_reading("DATA,-1,5.0,2.0,10.0,0.1")


if __name__ == "__main__":
    unittest.main()
