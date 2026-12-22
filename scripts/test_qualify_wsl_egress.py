import io
import json
import unittest
from unittest.mock import patch

import qualify_wsl_egress as egress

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


class SmokeAcceptanceTests(unittest.TestCase):
    def test_model_subprocess_has_45_second_deadline(self):
        events = [
            {"type": "item.completed", "item": {"type": "agent_message", "text": "RYSEN_SMOKE_OK"}},
            {"type": "turn.completed", "usage": {"input_tokens": 12, "output_tokens": 3}},
        ]
        with (patch.object(egress.Path, "write_text"),
              patch.object(egress.Path, "is_file", return_value=True),
              patch.object(egress.Path, "read_text", return_value="RYSEN_SMOKE_OK\n"),
              patch.object(egress.tempfile, "TemporaryDirectory") as private,
              patch.object(egress, "smoke_validation") as isolation_check,
              patch.object(egress.subprocess, "run") as run):
            private.return_value.__enter__.return_value = "/tmp/private"
            run.return_value.returncode = 0
            run.return_value.stdout = "\n".join(map(json.dumps, events))
            payload = egress.smoke_payload("smoke", "gpt-6-luna", {})
        model_calls = [call for call in run.call_args_list if "exec" in call.args[0]]
        self.assertEqual(len(model_calls), 1)
        self.assertEqual(model_calls[0].kwargs["timeout"], 45)
        self.assertIn("--output-last-message", model_calls[0].args[0])
        self.assertEqual(isolation_check.call_count, 2)
        egress.validate_payload("smoke", payload)
        self.assertEqual(payload["usage"], {"input_tokens": 12, "output_tokens": 3})

    def test_success_requires_both_nonnegative_integer_token_counts(self):
        payload = {"exit_status": 0, "turns_completed": 1, "result_match": True, "response_result": "match", "command_result": "no-command",
                   "credential_mount_denied_after": True}
        for usage in ({}, {"input_tokens": 12}, {"output_tokens": 3},
                      {"input_tokens": 12, "output_tokens": True},
                      {"input_tokens": "12", "output_tokens": 3},
                      {"input_tokens": 12, "output_tokens": -1},
                      {"input_tokens": 12, "output_tokens": 3, "unapproved": 0}):
            with self.subTest(usage=usage), self.assertRaises(RuntimeError):
                egress.validate_payload("smoke", dict(payload, usage=usage))
        egress.validate_payload("smoke", dict(payload, usage={
            "input_tokens": 12, "output_tokens": 3, "cached_input_tokens": 0,
        }))


    def test_final_response_cases(self):
        def message(text):
            return {"type": "item.completed", "item": {"type": "agent_message", "text": text}}

        expected = "RYSEN_SMOKE_OK"
        complete = {"type": "turn.completed", "usage": {"input_tokens": 12, "output_tokens": 3}}
        cases = [
            ("exact", [message(expected)], expected, "match"),
            ("edge whitespace", [message("   " + expected + "\n")], "\n" + expected, "match"),
            ("commentary then exact final", [message("Reading the file"), message(expected)], expected, "match"),
            ("exact before wrong final", [message(expected), message("wrong")], "wrong", "response-mismatch"),
            ("disagreement", [message("wrong")], expected, "final-event-disagreement"),
            ("unexpected event", [{"type": "future.event"}, message(expected)], expected, "match"),
            ("malformed item", [{"type": "item.completed", "item": []}, message(expected)], expected,
             "malformed-events"),
            ("invalid message", [message({"text": expected})], expected, "malformed-events"),
            ("missing event text", [], expected, "missing-response"),
            ("missing final output", [message(expected)], None, "missing-response"),
            ("incorrect response", [message("Answer: " + expected)], "Answer: " + expected,
             "response-mismatch"),
        ]
        for label, events, final, want in cases:
            with self.subTest(case=label):
                stream = "\n".join(map(json.dumps, [*events, complete]))
                turns, usage, result, command_result = egress.parse_smoke_response(stream, final)
                self.assertEqual(command_result, "no-command")
                self.assertEqual((turns, usage, result), (1, complete["usage"], want))
        self.assertEqual(egress.parse_smoke_response("invalid-json", expected)[2], "malformed-events")
        self.assertEqual(egress.parse_smoke_response(
            "\n".join(map(json.dumps, [complete, message(expected)])), expected
        )[2], "malformed-events")

    def test_missing_telemetry_and_multiple_turns_cannot_pass(self):
        message = {"type": "item.completed", "item": {"type": "agent_message", "text": "RYSEN_SMOKE_OK"}}
        complete = {"type": "turn.completed", "usage": {"input_tokens": 12, "output_tokens": 3}}

        def payload(events):
            turns, usage, result, command_result = egress.parse_smoke_response(
                "\n".join(map(json.dumps, events)), "RYSEN_SMOKE_OK"
            )
            return {"exit_status": 0, "turns_completed": turns, "result_match": result == "match",
                    "response_result": result, "command_result": command_result, "usage": usage,
                    "credential_mount_denied_after": True}

        with self.assertRaises(RuntimeError):
            egress.validate_payload("smoke", payload([message, {"type": "turn.completed"}]))
        multiple = payload([message, complete, complete])
        egress.validate_payload("smoke", multiple)
        with self.assertRaises(RuntimeError):
            egress.require_smoke_success(multiple)


    def test_command_outcomes_are_fixed_and_do_not_leak_content(self):
        def event(kind, item_id, status, exit_code=None):
            return {"type": kind, "item": {
                "id": item_id, "type": "command_execution", "status": status, "exit_code": exit_code,
                "command": "PRIVATE-COMMAND", "aggregated_output": "PRIVATE-OUTPUT",
            }}

        started = event("item.started", "a", "in_progress")
        succeeded = event("item.completed", "a", "completed", 0)
        failed = event("item.completed", "b", "failed", 1)
        for events, expected in (
            ([], "no-command"),
            ([started], "command-incomplete"),
            ([started, succeeded], "command-succeeded"),
            ([failed], "command-failed"),
            ([started, succeeded, failed], "mixed-command-outcomes"),
            ([started, failed], "mixed-command-outcomes"),
        ):
            with self.subTest(expected=expected):
                result = egress.parse_smoke_response("\n".join(map(json.dumps, events)), None)
                self.assertEqual(result[3], expected)
                self.assertNotIn("PRIVATE", str(result))
