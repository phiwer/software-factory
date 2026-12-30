"""Tests of the roles in record-token-usage.py. Run with: python3 -m unittest discover -s factory/tests"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [REPO]

from factory.common import load_script  # noqa: E402

usage = load_script("record-token-usage.py")


class RoleTest(unittest.TestCase):
    def role(self, meta):
        with tempfile.TemporaryDirectory() as folder:
            if meta is not None:
                with open(os.path.join(folder, "agent-1.meta.json"), "w", encoding="utf-8") as handle:
                    json.dump(meta, handle)
            return usage._agent_type(os.path.join(folder, "agent-1.jsonl"))

    def test_a_role_of_the_factory_is_read_from_the_description(self):
        for name in ("researcher", "goldfish", "critic", "code-reviewer"):
            self.assertEqual(self.role({"agentType": "general-purpose", "description": f"{name}: round 1"}), name)

    def test_any_other_subagent_keeps_its_type(self):
        self.assertEqual(self.role({"agentType": "general-purpose", "description": "Find the critic"}),
                         "general-purpose")
        self.assertEqual(self.role({"agentType": "Explore", "description": "goldfish: round 1"}), "Explore")
        self.assertEqual(self.role({"agentType": "phiwer:critic", "description": "critic: x"}), "phiwer:critic")
        self.assertEqual(self.role({"agentType": "general-purpose"}), "general-purpose")
        self.assertEqual(self.role(None), "unknown")


if __name__ == "__main__":
    unittest.main()
