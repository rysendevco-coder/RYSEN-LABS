"""Synthetic regression cases for supervised roadmap selection."""

import unittest

from select_development_checkpoint import END, HEADER, START, classify, read_queue


def checkpoint(task, state="open", priority=1, depends="-", hold="-"):
    return f"| {task} | test-project | {state} | {priority} | {depends} | {hold} | Evidence work |"


def roadmap(*rows):
    header = "| " + " | ".join(HEADER) + " |"
    separator = "| " + " | ".join(["---"] * len(HEADER)) + " |"
    return "\n".join(("Unrelated roadmap", START, header, separator, *rows, END))


class QueueTests(unittest.TestCase):
    def test_highest_priority_unblocked_checkpoint_wins_and_ties_sort_by_id(self):
        queue = read_queue(roadmap(
            checkpoint("review", hold="Independent reviewer"),
            checkpoint("next", priority=2),
            checkpoint("also", priority=2),
            checkpoint("later", priority=4),
        ))
        eligible, blocked = classify(queue)
        self.assertEqual([task.id for task in eligible], ["also", "next", "later"])
        self.assertEqual([(task.id, task.hold, pending) for task, pending in blocked],
                         [("review", "Independent reviewer", [])])

    def test_dependency_must_be_done_even_when_it_is_eligible(self):
        queue = read_queue(roadmap(
            checkpoint("complete", state="done"),
            checkpoint("review", depends="complete"),
            checkpoint("ship", depends="complete, review", hold="Publication approval"),
        ))
        eligible, blocked = classify(queue)
        self.assertEqual([task.id for task in eligible], ["review"])
        self.assertEqual([(task.id, task.hold, pending) for task, pending in blocked],
                         [("ship", "Publication approval", ["review"])])

    def test_no_eligible_result(self):
        queue = read_queue(roadmap(
            checkpoint("approval", hold="Operator approval"),
            checkpoint("implementation", depends="approval"),
        ))
        self.assertEqual(classify(queue)[0], [])

    def test_invalid_metadata_fails_closed(self):
        invalid = {
            "duplicate": roadmap(checkpoint("same"), checkpoint("same")),
            "unknown": roadmap(checkpoint("task", depends="missing")),
            "cycle": roadmap(checkpoint("one", depends="two"), checkpoint("two", depends="one")),
            "invalid state": roadmap(checkpoint("task", state="ready")),
            "invalid priority": roadmap(checkpoint("task", priority=0)),
            "done with hold": roadmap(checkpoint("task", state="done", hold="Approval")),
            "unfinished dependency": roadmap(checkpoint("task", state="done", depends="waiting"),
                                             checkpoint("waiting")),
            "missing markers": "No queue",
            "repeated markers": roadmap(checkpoint("task")) + START,
            "broken table": roadmap("extra text"),
        }
        for case, document in invalid.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                read_queue(document)


if __name__ == "__main__":
    unittest.main()
