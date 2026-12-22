import io
import json
import unittest

from qualify_wsl_egress import account_evidence, account_failure_stage, allowed_host, verified_evidence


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


class AccountEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.account = {"type": "chatgpt", "planType": "plus", "email": "decoy@example.invalid"}
        self.models = {"data": [{"model": "gpt-6-luna", "id": "do-not-retain",
                                 "supportedReasoningEfforts": [{"reasoningEffort": "low"}]}]}
        self.limits = {"rateLimits": {
            "limitId": "codex",
            "primary": {"usedPercent": 51, "windowDurationMins": 300, "resetsAt": 1800000000},
            "secondary": {"usedPercent": 20, "windowDurationMins": 10080, "resetsAt": 1800100000},
            "credits": {"balance": "12.25", "hasCredits": True, "unlimited": False},
        }, "accountId": "do-not-retain"}

    def collect(self):
        replies = [{}, {"account": self.account}, self.models, self.limits]
        incoming = io.StringIO("".join(json.dumps({"id": i, "result": item}) + "\n"
                                       for i, item in enumerate(replies, 1)))
        outgoing = io.StringIO()
        evidence = account_evidence(incoming, outgoing)
        requests = [json.loads(line) for line in outgoing.getvalue().splitlines()]
        self.assertEqual([request["method"] for request in requests], [
            "initialize", "initialized", "account/read", "model/list", "account/rateLimits/read"
        ])
        self.assertIs(requests[2]["params"]["refreshToken"], False)
        return evidence

    def test_retains_only_allowlisted_fields(self):
        self.assertEqual(self.collect(), {
            "plan": "plus", "model_ids": ["gpt-6-luna"],
            "windows": {"300": {"remaining_percent": 49, "resets_at_unix": 1800000000},
                        "10080": {"remaining_percent": 80, "resets_at_unix": 1800100000}},
            "credits": {"balance": "12.25", "has_credits": True, "unlimited": False},
        })
        del self.limits["rateLimits"]["credits"]
        self.assertIsNone(self.collect()["credits"])

    def test_unverified_plan_model_or_usage_fails_closed(self):
        for change in (
            lambda: self.account.update(type="apiKey"),
            lambda: self.models.update(data=[]),
            lambda: self.models.update(nextCursor="truncated"),
            lambda: self.limits.update(ordinaryUsageAllowed=False),
            lambda: self.limits["rateLimits"]["primary"].update(usedPercent=None),
            lambda: self.limits["rateLimits"]["secondary"].update(resetsAt=None),
        ):
            self.setUp()
            with self.subTest(change=change):
                change()
                with self.assertRaises(RuntimeError):
                    self.collect()

    def test_rpc_error_is_not_printed_or_persisted(self):
        incoming = io.StringIO('{"id":1,"error":{"message":"private-decoy"}}\n')
        with self.assertRaisesRegex(RuntimeError, "^rpc-initialize$"):
            account_evidence(incoming, io.StringIO())
        self.assertEqual(account_failure_stage("rpc-initialize\n"), "rpc-initialize")
        self.assertEqual(account_failure_stage("private-decoy"), "capsule-launch")
