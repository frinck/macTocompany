"""Unit tests for mac_lookup using the bundled mac_com.json OUI database."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import mac_lookup


class TestMacLookup(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.db = mac_lookup.load_database()

    def test_load_database_contains_real_entries(self) -> None:
        self.assertIsInstance(self.db, dict)
        self.assertGreater(len(self.db), 1000)
        self.assertEqual(self.db.get("00-22-72"), "American Micro-Fuel Device Corp.")
        self.assertEqual(self.db.get("60-8B-0E"), "Apple, Inc.")
        self.assertEqual(self.db.get("F4-BD-9E"), "Cisco Systems, Inc")

    def test_normalize_oui_formats(self) -> None:
        self.assertEqual(mac_lookup.normalize_oui("aa:bb:cc:dd:ee:ff"), "AA-BB-CC")
        self.assertEqual(mac_lookup.normalize_oui("AA-BB-CC-DD-EE-FF"), "AA-BB-CC")
        self.assertEqual(mac_lookup.normalize_oui("aabb.ccdd.eeff"), "AA-BB-CC")
        self.assertEqual(mac_lookup.normalize_oui("aabbccddeeff"), "AA-BB-CC")
        self.assertEqual(mac_lookup.normalize_oui("aabbcc"), "AA-BB-CC")
        self.assertEqual(mac_lookup.normalize_oui("  60:8b:0e  "), "60-8B-0E")

    def test_normalize_oui_invalid_inputs(self) -> None:
        for bad in ("", "not-a-mac", "12345", "ZZ:ZZ:ZZ:11:22:33", "00:11:22:33:44"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    mac_lookup.normalize_oui(bad)

    def test_lookup_vendor_real_and_unknown(self) -> None:
        self.assertEqual(
            mac_lookup.lookup_vendor("00:22:72:11:22:33", db=self.db),
            "American Micro-Fuel Device Corp.",
        )
        self.assertEqual(
            mac_lookup.lookup_vendor("608b.0e12.3456", db=self.db),
            "Apple, Inc.",
        )
        self.assertEqual(
            mac_lookup.lookup_vendor("f4bd9e", db=self.db),
            "Cisco Systems, Inc",
        )
        unknown_oui = next(
            f"02-{b:02X}-FF" for b in range(256) if f"02-{b:02X}-FF" not in self.db
        )
        self.assertIsNone(mac_lookup.lookup_vendor(f"{unknown_oui}-11-22-33", db=self.db))

    def test_cli_json_and_invalid_exit_code(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = mac_lookup.main(["--json", "00:22:72:aa:bb:cc", "60-8B-0E"])
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(len(payload), 2)
        self.assertEqual(payload[0]["oui"], "00-22-72")
        self.assertEqual(payload[0]["vendor"], "American Micro-Fuel Device Corp.")
        self.assertTrue(payload[0]["found"])
        self.assertEqual(payload[1]["vendor"], "Apple, Inc.")

        err_buf = io.StringIO()
        with redirect_stdout(err_buf):
            bad_code = mac_lookup.main(["--json", "invalid-mac"])
        self.assertEqual(bad_code, 1)
        bad_payload = json.loads(err_buf.getvalue())
        self.assertFalse(bad_payload[0]["found"])
        self.assertIn("error", bad_payload[0])

    def test_cli_stdin_pipe_mode(self) -> None:
        fake_stdin = io.StringIO("00:22:72:00:00:01\n608b.0e00.0002\n")
        fake_stdin.isatty = lambda: False  # type: ignore[method-assign]
        buf = io.StringIO()
        with patch("sys.stdin", fake_stdin), redirect_stdout(buf):
            code = mac_lookup.main(["--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual([item["oui"] for item in payload], ["00-22-72", "60-8B-0E"])


if __name__ == "__main__":
    unittest.main()
