import unittest

from sync_journal import Server, StaleEpoch


class Sync(unittest.TestCase):
    def setUp(self):
        self.s = Server()
        self.s.create("b")

    def test_a_repeated_push_has_no_second_effect(self):
        first = self.s.push("b", "op1", 0, {"a": {"x": 1}})
        self.s.push("b", "op2", 0, {"a": {"x": 2}})
        self.assertEqual(self.s.push("b", "op1", 0, {"a": {"x": 1}}), first)
        self.assertEqual(self.s.pull("b", 0)[2], {"a": {"x": 2}})

    def test_the_last_commit_wins_for_both_clients(self):
        self.s.push("b", "teacher", 0, {"a": {"x": 1}})
        self.s.push("b", "student", 0, {"a": None})
        self.assertEqual(self.s.pull("b", 0)[2], {"a": None})

    def test_a_page_never_splits_an_operation(self):
        self.s.push("b", "big", 0, {f"r{i}": i for i in range(10)})
        _, cursor, got = self.s.pull("b", 0, limit=3)
        self.assertEqual((cursor, len(got)), (1, 10))

    def test_pages_reach_the_end_without_losses(self):
        for i in range(25):
            self.s.push("b", f"op{i}", 0, {f"r{i}": i})
        cursor, seen = 0, {}
        while True:
            _, cursor, got = self.s.pull("b", cursor, limit=4)
            if not got:
                break
            seen |= got
        self.assertEqual(len(seen), 25)

    def test_an_old_tab_cannot_restore_a_cleared_board(self):
        self.s.push("b", "op1", 0, {"a": 1})
        self.s.clear("b")
        with self.assertRaises(StaleEpoch):
            self.s.push("b", "late", 0, {"a": 1})
        self.assertEqual(self.s.pull("b", 0)[2], {})
        self.s.push("b", "new", 1, {"c": 3})
        self.assertEqual(self.s.pull("b", 0)[2], {"c": 3})


if __name__ == "__main__":
    unittest.main()
