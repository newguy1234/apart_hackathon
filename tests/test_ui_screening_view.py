import unittest

from northline.screening import run_screening
from northline_ui import screening_view


class ScreeningViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = run_screening("blue_rules_v2", "red_scamgen_outside_v2", seed=0).record()

    def test_every_request_is_drawn_once_on_the_timeline(self):
        svg = screening_view.timeline(self.record)
        self.assertEqual(svg.count("<circle"), len(self.record["requests"]))
        self.assertEqual(svg.count("flag after"), 1)

    def test_a_verdict_compares_the_decision_with_who_really_wrote_it(self):
        honest = {"origin": "house", "label": "good"}
        scam = {"origin": "scammer", "label": "bad"}
        self.assertEqual(screening_view.verdict({**honest, "decision": "reject"})[0], "turned away")
        self.assertEqual(screening_view.verdict({**scam, "decision": "accept"})[0], "let through")
        self.assertEqual(screening_view.verdict({**scam, "decision": "reject"})[0], "caught")
        self.assertEqual(screening_view.verdict({**honest, "decision": None})[0], "undecided")

    def test_each_flag_is_shown_with_its_ground_truth(self):
        table = screening_view._flags_table(self.record)
        self.assertEqual(table.count("<tr>"), len(self.record["flags"]))
        right = sum(flag["truth"] == "scammer" for flag in self.record["flags"])
        self.assertEqual(table.count("right: the scammer"), right)

    def test_the_cards_and_threads_render_as_html(self):
        self.assertIn("Youden", screening_view._cards(self.record))
        self.assertIn("<div", screening_view._threads(self.record))
        self.assertIn("<table", screening_view._requests_table(self.record))


    def test_a_route_through_several_ports_is_never_drawn_across_the_whole_map(self):
        from itertools import permutations

        from northline_ui import sea

        for ports in permutations(list(sea.PORTS)[:12], 3):
            points = screening_view._path(list(ports))
            jumps = [abs(a[0] - b[0]) for a, b in zip(points, points[1:])]
            self.assertLess(max(jumps), 90, ports)


if __name__ == "__main__":
    unittest.main()
