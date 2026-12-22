import unittest
from unittest.mock import patch

from bench.child_lifecycle import Lifecycle, verify_threads


class NativeEvidence(unittest.TestCase):
    def test_require_matching_native_events(self):
        events = [dict(type="thread.started", thread_id="root")]
        for tool in ("spawn_agent", "close_agent"):
            item = dict(type="collab_tool_call", tool=tool, status="completed",
                        sender_thread_id="root", receiver_thread_ids=["worker"])
            events.append(dict(type="item.completed", item=item))
        verify_threads(events, "root", "worker")
        for root, worker in [("root", "root"), ("other", "worker"), ("root", "other")]:
            with self.assertRaises(ValueError):
                verify_threads(events, root, worker)
        with self.assertRaises(ValueError):
            verify_threads(events[:-1], "root", "worker")
        events[-1]["item"]["status"] = "failed"
        with self.assertRaises(ValueError):
            verify_threads(events, "root", "worker")

    def test_reject_profile_drift(self):
        lifecycle = Lifecycle("fixture", "gpt-6-luna")
        for model, effort in [("gpt-6-luna", "medium"), ("other", "low")]:
            with self.assertRaises(ValueError):
                lifecycle.respond(dict(model=model, reasoning=dict(effort=effort)), "worker", "root")

    @patch("bench.child_lifecycle.time.sleep")
    @patch("bench.child_lifecycle.tree", return_value={20: 10, 21: 20})
    def test_close_report_alone_is_insufficient(self, tree, sleep):
        lifecycle = Lifecycle("fixture", "gpt-6-luna")
        lifecycle.root = "root"
        lifecycle.observed = tree.return_value
        result = dict(type="function_call_output", call_id="call_3", output='{"previous_status":"running"}')
        with self.assertRaisesRegex(ValueError, "survived"):
            lifecycle.respond(dict(model="parent", input=[result]), "root", "parent")
