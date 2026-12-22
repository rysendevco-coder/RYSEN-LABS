import json
import unittest

from qualify_wsl_egress import allowed_host, verified_evidence


class EgressPolicyTests(unittest.TestCase):
    def test_connect_allowlist_requires_exact_provider_and_tcp_443(self):
        self.assertEqual(allowed_host(b"CONNECT chatgpt.com:443 HTTP/1.1"), "chatgpt.com")
        self.assertEqual(allowed_host(b"CONNECT auth.openai.com:443 HTTP/1.0"), "auth.openai.com")
        for request in (
            b"GET https://chatgpt.com/ HTTP/1.1",
            b"CONNECT chatgpt.com:80 HTTP/1.1",
            b"CONNECT 192.0.2.1:443 HTTP/1.1",
            b"CONNECT [2001:db8::1]:443 HTTP/1.1",
            b"CONNECT chatgpt.com.example.invalid:443 HTTP/1.1",
            b"CONNECT auth.openai.com@elsewhere.invalid:443 HTTP/1.1",
            b"CONNECT chatgpt.com.:443 HTTP/1.1",
        ):
            with self.subTest(request=request):
                self.assertIsNone(allowed_host(request))

    def test_durable_evidence_rejects_extra_fields_and_failed_checks(self):
        payload = {
            "provider_https": {"auth.openai.com": 302, "chatgpt.com": 405},
            "blocked_connect_targets": 5,
            "direct_ip_denied": True,
            "direct_dns_denied": True,
            "alternate_proxy_denied": True,
            "native_tool_network_denied": True,
        }
        self.assertTrue(verified_evidence(json.dumps(payload), True)["dedicated_runner"])
        for invalid in (dict(payload, raw="synthetic"), dict(payload, native_tool_network_denied=False)):
            with self.assertRaises(RuntimeError):
                verified_evidence(json.dumps(invalid), True)
