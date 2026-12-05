import unittest
from unittest.mock import patch

from scripts import audit_editorial_backlog as audit


class EditorialHistory(unittest.TestCase):
    def test_complete_history_is_accepted(self):
        with patch.object(audit, "git", return_value="false\n"):
            audit.require_complete_history()

    def test_shallow_history_and_unknown_state_do_not_generate_debt(self):
        for state in ("true\n", ""):
            with self.subTest(state=state), patch.object(audit, "git", return_value=state):
                with self.assertRaisesRegex(RuntimeError, "complete Git history"):
                    audit.collect(audit.NEW_START)
