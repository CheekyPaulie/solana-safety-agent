"""Client error-handling tests (offline — urlopen is mocked).

Proves the keyless boundary the scaffold is built on: a 401 becomes
`needs_key` instead of a crash, a 429 is a plain error, and the demo/pro
headers are sent exactly as CoinGecko expects.
Run: python -m unittest discover -s tests
"""

import io
import os
import unittest
import urllib.error
from unittest import mock

from solana_safety import config
from solana_safety.coingecko_client import CoinGeckoClient


def _http_error(url, code, body):
    return urllib.error.HTTPError(url, code, "err", {}, io.BytesIO(body.encode()))


class TestClientErrors(unittest.TestCase):
    def setUp(self):
        os.environ.pop("COINGECKO_API_KEY", None)
        os.environ.pop("COINGECKO_API_TIER", None)

    def test_401_becomes_needs_key(self):
        client = CoinGeckoClient()
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=_http_error("http://x", 401, '{"error": "no key"}'),
        ):
            result = client.get_token_pools("So11111111111111111111111111111111111111112")
        self.assertFalse(result.ok)
        self.assertTrue(result.needs_key)
        self.assertIn("401", result.error or "")

    def test_429_is_plain_error_not_needs_key(self):
        client = CoinGeckoClient()
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=_http_error("http://x", 429, "slow down"),
        ):
            result = client.ping()
        self.assertFalse(result.ok)
        self.assertFalse(result.needs_key)
        self.assertIn("429", result.error or "")

    def test_demo_key_header(self):
        os.environ["COINGECKO_API_KEY"] = "demo-key"
        os.environ["COINGECKO_API_TIER"] = "demo"
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen.update(req.headers)
            raise urllib.error.URLError("stop here")

        client = CoinGeckoClient()
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            client.ping()
        self.assertEqual(seen.get("X-cg-demo-api-key"), "demo-key")

    def test_pro_key_header_and_base_url(self):
        os.environ["COINGECKO_API_KEY"] = "pro-key"
        os.environ["COINGECKO_API_TIER"] = "pro"
        client = CoinGeckoClient()
        self.assertEqual(client.base_url, "https://pro-api.coingecko.com/api/v3")
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen.update(req.headers)
            raise urllib.error.URLError("stop here")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            client.ping()
        self.assertEqual(seen.get("X-cg-pro-api-key"), "pro-key")

    def test_keyless_sends_no_key_header(self):
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen.update(req.headers)
            raise urllib.error.URLError("stop here")

        client = CoinGeckoClient()
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            client.ping()
        self.assertNotIn("X-cg-demo-api-key", seen)
        self.assertNotIn("X-cg-pro-api-key", seen)


if __name__ == "__main__":
    unittest.main()
