import importlib.util
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "scripts" / "football_competitions.py"
spec = importlib.util.spec_from_file_location("football_competitions", path)
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)

NAME = "tus BERNE 3.C-Jun. (J1)"
IDENTITY = ("3", "c")
AUTUMN = "U14-KL 06 Herbst"
SPRING = "U14-KL 12 Frühjahr"


def url(n):
    return f"https://www.fussball.de/spieltagsuebersicht/{n}/-/staffel/id-{n}"


def club(*labels):
    return """<div id="clubTeams"><div class="item"><h4>
        <a href="/mannschaft/3c/-/saison/2627/team-id/x">C-Junioren - tus BERNE 3.C-Jun. (J1)</a>
        </h4><p>""" + "".join(f'<a href="{url(i)}">{label}</a>' for i,label in enumerate(labels)) + "</p></div></div>"


def page(label, season="26/27", club_id=fc.CLUB_ID, single=False):
    wrapper = ('class="fixtures-matchplan-tournaments-group-table"' if single
               else 'id="fixture-league-tables"')
    def row(name, logo):
        stat = ("<td>3</td><td>+2</td>" if single else
                "<td>3</td><td>1</td><td>1</td><td>1</td><td>4 : 3</td><td>1</td>")
        return (f'<tr><td class="column-rank">1.</td><td class="column-club">'
                f'<img src="/logo/{logo}">{name}</td>{stat}<td class="column-points">4</td></tr>')
    return (f'<div class="stage-content"><h4>Saison {season}</h4><h2>{label}</h2></div>'
            '<span>Spielklasse: C-Junioren Kreisliga</span>'
            f'<div {wrapper}><table>{row("Concordia 4.C-Jun. (J2)", "other")}'
            f'{row(NAME, club_id)}</table></div>')


def current():
    return {"teams": [{"display_name": "tus BERNE 3.C",
                      "league_line": f"C-Junioren Kreisliga · {AUTUMN} · Saison 2026/27",
                      "table": [{"team": NAME, "points": 15}]}]}


class CompetitionTests(unittest.TestCase):
    def test_select_latest_regular_phase_even_with_zero_played_possible(self):
        src = {fc.CLUB: club(AUTUMN, SPRING, "HFV-Pokal 2027", "Hallenmeisterschaften"),
               url(1): page(SPRING)}
        out = fc.update_tables(current(), {}, src.__getitem__)["teams"][0]
        self.assertIn(SPRING, out["league_line"])
        self.assertEqual(out["table"][-1]["points"], 4)
        self.assertNotIn("table_archive", out)

    def test_wrong_team_title_or_season_never_relabels_rows(self):
        self.assertIsNone(fc.table_from_page(page(AUTUMN), SPRING, "26/27", IDENTITY))
        self.assertIsNone(fc.table_from_page(page(SPRING, "25/26"), SPRING, "26/27", IDENTITY))
        self.assertIsNone(fc.table_from_page(page(SPRING, club_id="other"), SPRING, "26/27", IDENTITY))

    def test_network_failure_keeps_the_verified_pair(self):
        src = {fc.CLUB: club(AUTUMN, SPRING), url(1): page(SPRING)}
        used = fc.update_tables(current(), {}, src.__getitem__)
        def offline(_):
            raise OSError("offline")
        self.assertEqual(fc.update_tables(current(), used, offline), used)

    def test_no_downgrade_to_autumn_after_spring_was_verified(self):
        src = {fc.CLUB: club(AUTUMN, SPRING), url(1): page(SPRING)}
        used = fc.update_tables(current(), {}, src.__getitem__)
        old_src = {fc.CLUB: club(AUTUMN), url(0): page(AUTUMN)}
        self.assertEqual(fc.update_tables(current(), used, old_src.__getitem__), used)

    def test_winter_group_does_not_invent_win_draw_loss_or_goals(self):
        label = "U13-Single Winter"
        row = fc.table_from_page(page(label, single=True).replace("+2", "2"),
                                 label, "26/27", IDENTITY)["table"][-1]
        self.assertEqual(row["goal_difference"], 2)
        self.assertTrue({"won", "draw", "lost", "goals"}.isdisjoint(row))

    def test_equal_priority_ambiguous_round_is_not_guessed(self):
        competing = "U14-KL 14 Frühjahr"
        src = {fc.CLUB: club(SPRING, competing)}
        self.assertEqual(fc.update_tables(current(), {}, src.__getitem__), current())

    def test_explicit_supplement_added_only_with_verified_rows_and_kept_offline(self):
        league = "U12 BZL 01 Winter"
        src = {fc.CLUB: club(league).replace("3.C-Jun. (J1)", "7.D-Jun. (J4)"),
               url(0): page(league).replace(NAME, "tus BERNE 7.D-Jun. (J4)")}
        merged = fc.update_tables(current(), {}, src.__getitem__)
        self.assertEqual(len(merged["teams"]), 2)
        self.assertEqual(merged["teams"][-1]["display_name"], "tus BERNE 7.D (J4)")
        self.assertIn(league, merged["teams"][-1]["league_line"])
        self.assertEqual(merged["teams"][-1]["table"][-1]["team"], "tus BERNE 7.D-Jun. (J4)")
        def offline(_):
            raise OSError("offline")
        self.assertEqual(fc.update_tables(current(), merged, offline), merged)
        self.assertEqual(fc.update_tables(current(), {}, offline), current())
        # If the Pi later includes this team, never add a duplicate.
        self.assertEqual(len(fc.update_tables(merged, merged, src.__getitem__)["teams"]), 2)

    def test_frontend_uses_label_and_rows_of_same_round(self):
        html = (path.parents[1] / "files/fussball-tabellen.html").read_text()
        self.assertIn("rows=t.table||[]", html)
        self.assertNotIn("table_archive", html)
        self.assertNotIn("roundPick", html)
        self.assertIn("esc(t.league_line)", html)


if __name__ == "__main__":
    unittest.main()
