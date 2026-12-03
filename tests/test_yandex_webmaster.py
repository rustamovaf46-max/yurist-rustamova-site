import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yandex_webmaster as yw


class YandexOwnerSafetyTests(unittest.TestCase):
    def setUp(self):
        self.verified = [{"host_id": "https:xn--80aafwvmkbibjcl2m.xn--p1ai:443",
                          "ascii_host_url": yw.SITE, "verified": True}]

    def test_missing_token_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(yw.ApiError):
                yw.request("GET", "/user")

    def test_http_only_is_not_considered_verified_https(self):
        http = [{"host_id": "http:xn--80aafwvmkbibjcl2m.xn--p1ai:80",
                 "ascii_host_url": yw.SITE.replace("https:", "http:"), "verified": True}]
        with self.assertRaises(yw.ApiError):
            yw.select_https(http)

    def test_cross_domain_recrawl_refused(self):
        with self.assertRaises(yw.ApiError):
            yw.execute(1, self.verified, "recrawl", ["https://example.org/"], True)

    def test_http_recrawl_refused(self):
        with self.assertRaises(yw.ApiError):
            yw.execute(1, self.verified, "recrawl", [yw.SITE.replace("https:", "http:")], True)

    def test_unverified_recrawl_refused(self):
        hosts = [{**self.verified[0], "verified": False}]
        with self.assertRaises(yw.ApiError):
            yw.execute(1, hosts, "recrawl", [yw.SITE], True)

    def test_recrawl_dry_run_never_calls_api(self):
        with patch.object(yw, "request") as req:
            self.assertEqual(yw.execute(1, self.verified, "recrawl", [yw.SITE], False), 0)
            req.assert_not_called()


    def test_temporary_504_retries_and_succeeds(self):
        from io import BytesIO
        from unittest.mock import MagicMock
        from urllib.error import HTTPError
        failure = HTTPError(yw.API + "/user", 504, "Gateway Timeout", {}, BytesIO(b""))
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"user_id":42}'
        with patch.dict(os.environ, {"YANDEX_WEBMASTER_TOKEN": "test-token"}):
            with patch.object(yw, "urlopen", side_effect=[failure, response]) as open_mock:
                with patch.object(yw.time, "sleep") as sleep_mock:
                    self.assertEqual(yw.request("GET", "/user"), {"user_id": 42})
                    self.assertEqual(open_mock.call_count, 2)
                    sleep_mock.assert_called_once_with(1)

    def test_auth_403_never_retries(self):
        from io import BytesIO
        from urllib.error import HTTPError
        failure = HTTPError(yw.API + "/user", 403, "Forbidden", {}, BytesIO(b'{}'))
        with patch.dict(os.environ, {"YANDEX_WEBMASTER_TOKEN": "test-token"}):
            with patch.object(yw, "urlopen", side_effect=failure) as open_mock:
                with patch.object(yw.time, "sleep") as sleep_mock:
                    with self.assertRaisesRegex(yw.ApiError, "403"):
                        yw.request("GET", "/user")
                    open_mock.assert_called_once()
                    sleep_mock.assert_not_called()


    def test_backlink_sample_only_reads_verified_property(self):
        with patch.object(yw, "request") as req:
            with self.assertRaisesRegex(yw.ApiError, "not verified"):
                yw.backlink_sample(42, [{**self.verified[0], "verified": False}])
            req.assert_not_called()

    def test_backlink_sample_excludes_private_data_and_preserves_counts(self):
        dest = yw.SITE + "service.html?hide=private-destination"
        result = {"count": 102, "links": [
            {"source_url": "https://github.com/proj", "destination_url": dest},
            {"source_url": "https://www.github.com/proj?token=private-source", "destination_url": dest},
            {"source_url": "https://example-person.example/profile", "destination_url": dest},
            {"source_url": "https://example-person.example/other", "destination_url": dest},
            {"source_url": yw.SITE, "destination_url": dest},
            {"source_url": "https://secret:password@avito.ru/review", "destination_url": dest},
            {"source_url": "https://probono-300.ru/a", "destination_url": "https://other.invalid/private"},
            {"source_url": "https://[broken", "destination_url": dest},
            "bad-row",
        ]}
        with patch.object(yw, "request", return_value=result) as req:
            report = yw.backlink_sample(42, self.verified)
        req.assert_called_once_with("GET", yw.endpoint(
            42, self.verified[0]["host_id"], "links/external/samples?limit=100"))
        self.assertEqual(report, {
            "provider_available_examples": 102, "sample_rows": 9, "external_rows": 4,
            "ignored_rows": 5, "public_platform_row_counts": {"github.com": 2},
            "other_unique_source_host_count": 1, "other_source_rows": 2,
        })
        serialized = json.dumps(report)
        for hidden in ("private-", "password", "example-person", "service.html", "https://"):
            self.assertNotIn(hidden, serialized)

    def test_backlink_sample_never_reports_upstream_error_body(self):
        with patch.object(yw, "request", side_effect=yw.ApiError(
                "Yandex Webmaster HTTP 403: https://example.com/private")):
            with self.assertRaisesRegex(yw.ApiError,
                                        r"^Yandex backlink sample unavailable \(HTTP 403\)$"):
                yw.backlink_sample(42, self.verified)

    def test_backlink_sample_fails_closed_when_response_is_malformed(self):
        with patch.object(yw, "request", return_value={"count": 0}):
            with self.assertRaisesRegex(yw.ApiError, "Unexpected"):
                yw.backlink_sample(42, self.verified)

    def test_oauth_credentials_only_on_initial_request(self):
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"{}"
        with (patch.dict(os.environ, {"YANDEX_WEBMASTER_TOKEN": "dummy"}),
              patch.object(yw, "urlopen", return_value=response) as open_mock):
            yw.request("GET", "/user")
        original = open_mock.call_args.args[0]
        self.assertEqual(original.get_header("Authorization"), "OAuth dummy")
        self.assertNotIn("Authorization", original.headers)


if __name__ == "__main__":
    unittest.main()
