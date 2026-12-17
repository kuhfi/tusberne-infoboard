"""Synchronise public standings and their headings from the same FUSSBALL.DE page."""
import hashlib
import re
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

CLUB = ("https://www.fussball.de/verein/tus-berne-hamburg/-/id/"
        "00ES8GN8JC00001GVV0AG08LVUPGND5I")
CLUB_ID = CLUB.rsplit("/", 1)[-1]
MAX_BYTES = 2_000_000
CACHE_AGE = 3600
RANK = {"herbst": 1, "winter": 2, "frühjahr": 3, "fruehjahr": 3}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class Element:
    def __init__(self, tag, attrs=(), parent=None):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children = []

    def walk(self, tag=None):
        for child in self.children:
            if isinstance(child, Element):
                if not tag or child.tag == tag:
                    yield child
                yield from child.walk(tag)

    def has(self, cls):
        return cls in self.attrs.get("class", "").split()

    def chunks(self):
        for child in self.children:
            if isinstance(child, str):
                yield child
            elif child.tag not in ("script", "style"):
                yield from child.chunks()

    def text(self):
        return " ".join("".join(self.chunks()).replace("\u200b", "").split())


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Element("")
        self.stack = [self.root]
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self._start(tag, attrs, tag not in VOID)

    def handle_startendtag(self, tag, attrs):
        self._start(tag, attrs, False)

    def _start(self, tag, attrs, push):
        parent = self.stack[-1]
        node = Element(tag, attrs, parent)
        parent.children.append(node)
        if push:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def key(text):
    match = re.search(r"\btus\s+berne\s+(\d+)\.\s*(hr|ü\d+|[a-g])\b", text, re.I)
    return (match[1], match[2].casefold()) if match else None


def published_season(text):
    match = re.search(r"\b(20\d\d|\d\d)/(?:20)?(\d\d)\b", text)
    return match[1][-2:] + "/" + match[2] if match else None


def phase(text):
    words = re.findall(r"\w+", text.casefold())
    return max((RANK.get(word, 0) for word in words), default=0)


def source_ok(url, kind=None):
    p = urlparse(url)
    return (p.scheme == "https" and p.netloc == "www.fussball.de"
            and (not kind or p.path.startswith(kind)))


def fetch(url, cache=None):
    if not source_ok(url):
        raise ValueError("Keine FUSSBALL.DE-Quelle")
    file = cache / hashlib.sha256(url.encode()).hexdigest() if cache else None
    if file:
        try:
            if time.time() - file.stat().st_mtime < CACHE_AGE:
                return file.read_text(encoding="utf-8")
        except OSError:
            pass
    with urlopen(Request(url, headers={"User-Agent": "tus-BERNE-Infoboard/1.0"}),
                 timeout=7) as response:
        if not source_ok(response.geturl()):
            raise ValueError("Weiterleitung ausserhalb der Quelle")
        payload = response.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError("Quelle zu gross")
    page = payload.decode("utf-8")
    if file:
        try:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(page, encoding="utf-8")
        except OSError:
            pass
    return page


def discover(source, season):
    root = Document(source).root
    area = next((e for e in root.walk() if e.attrs.get("id") == "clubTeams"), None)
    if not area:
        return {}
    candidates = {}
    for h in area.walk("h4"):
        team = key(h.text())
        team_link = next(h.walk("a"), None)
        if not team or not team_link or "/saison/" + season.replace("/", "") + "/" not in team_link.attrs.get("href", ""):
            continue
        for p in (e for e in h.parent.children if isinstance(e, Element) and e.tag == "p"):
            for a in p.walk("a"):
                url, label = a.attrs.get("href", ""), a.text()
                if not source_ok(url, "/spieltagsuebersicht/") or "/staffel/" not in url:
                    continue
                # Feld-Ligastaffeln oder ausdrücklich bezeichnete Winterfeldrunde.
                # Pokale, Freundschaftsspiele, Halle und beliebige Turniere bleiben getrennt.
                if (re.match(r"^(?:(?:U\d+|Ü\d+)\s*[- ]\s*)?(?:OL|LL|BZL|KL|KK)\b", label, re.I)
                        or re.fullmatch(r"U1[0-9]-Single Winter", label, re.I)):
                    candidates.setdefault(team, {})[url] = label
    return candidates


def number(text):
    if not re.fullmatch(r"-?\d+", text.rstrip(".")):
        raise ValueError("Ungueltige Tabellenzahl")
    return int(text.rstrip("."))


def table_from_page(source, label, season, team):
    root = Document(source).root
    stage = next((e for e in root.walk() if e.has("stage-content")), None)
    if not stage:
        return None
    heading = next(stage.walk("h2"), None)
    season_element = next(stage.walk("h4"), None)
    if (not heading or heading.text().casefold() != label.casefold()
            or not season_element or published_season(season_element.text()) != season):
        return None
    tables = []
    for element in root.walk("table"):
        parent = element.parent
        full = parent.attrs.get("id") == "fixture-league-tables"
        single = parent.has("fixtures-matchplan-tournaments-group-table") and "single winter" in label.casefold()
        if not (full or single):
            continue
        rows = []
        own = 0
        for tr in element.walk("tr"):
            cells = list(tr.walk("td"))
            rank_idx = next((i for i, td in enumerate(cells) if td.has("column-rank")), None)
            if rank_idx is None:
                continue
            c = cells[rank_idx:]
            if len(c) != (9 if full else 5) or not c[1].has("column-club") or not c[-1].has("column-points"):
                rows = []
                break
            name = c[1].text()
            own += int(key(name) == team and any(
                any(CLUB_ID in child.attrs.get(attr, "") for attr in ("data-responsive-image", "src"))
                for child in c[1].walk()))
            if key(name) == team and own == 0:
                rows = []
                break
            try:
                row = dict(place=number(c[0].text()), team=name, games=number(c[2].text()),
                           points=number(c[-1].text()))
                if full:
                    goals = c[6].text().replace(" ", "")
                    if not re.fullmatch(r"\d+:\d+", goals):
                        raise ValueError("Ungueltiges Torverhaeltnis")
                    row.update(won=number(c[3].text()), draw=number(c[4].text()), lost=number(c[5].text()), goals=goals)
                else:
                    row.update(goal_difference=number(c[3].text()))
                if not name or row["games"] < 0:
                    raise ValueError("Ungueltige Tabellenzeile")
            except ValueError:
                rows = []
                break
            rows.append(row)
        if 2 <= len(rows) <= 40 and own == 1:
            tables.append(rows)
    if len(tables) != 1:
        return None
    category = next((e.text().partition(":")[2].strip() for e in root.walk("span")
                     if e.text().startswith("Spielklasse:")), "")
    return {"league_line": " · ".join(filter(None, (category, heading.text(), "Saison " + season))),
            "table": tables[0]}


def update_tables(current, previous, get=fetch):
    """Replace label and rows atomically; preserve the last verified pair on failure."""
    teams = current["teams"]
    if not teams:
        return current
    old_teams = {key(t.get("display_name", "")): t for t in previous.get("teams", [])}
    season = published_season(teams[0].get("league_line", ""))
    if not season:
        return current

    def attempt(url):
        try:
            return get(url)
        except (OSError, ValueError):
            return ""

    sources = discover(attempt(CLUB), season)
    selections = {}
    for t in teams:
        k = key(t["display_name"])
        choices = sources.get(k, {})
        if choices:
            highest = max(map(phase, choices.values()))
            eligible = [(url, name) for url, name in choices.items() if phase(name) == highest]
            # Multiple equal-priority competitions: don't guess.
            if len(eligible) == 1:
                selections[k] = eligible[0]
    urls = sorted({url for url, _ in selections.values()})
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = dict(zip(urls, pool.map(attempt, urls)))

    new_teams = []
    for team in teams:
        t = dict(team)
        k = key(t["display_name"])
        old = old_teams.get(k, {})
        same_season = published_season(old.get("league_line", "")) == season
        archive = list(old.get("table_archive", [])) if same_season else []
        option = selections.get(k)
        verified = None
        if option:
            url, name = option
            verified = table_from_page(pages[url], name, season, k)
            if verified and same_season and old.get("table_verified") and phase(name) < phase(old["league_line"]):
                verified = None
        if verified:
            if same_season and old.get("table_verified"):
                prior = old
            else:
                prior = t
            old_label = prior.get("league_line", "")
            # Normalise the season and category separately from the staffel name.
            label_parts = old_label.split(" · ")
            if len(label_parts) >= 3 and label_parts[1].casefold() != name.casefold() and prior.get("table"):
                archive.insert(0, {"league_line": old_label, "table": prior["table"]})
            t.update(verified, table_verified=True, table_source=url)
        elif same_season and old.get("table_verified"):
            for field in ("league_line", "table", "table_verified", "table_source"):
                t[field] = old[field]

        unique = {}
        for entry in archive:
            if entry["league_line"] != t["league_line"]:
                unique.setdefault(entry["league_line"], entry)
        if unique:
            t["table_archive"] = list(unique.values())[:3]
        new_teams.append(t)
    return {**current, "teams": new_teams}


def production_get(url):
    return fetch(url, Path.home() / ".cache/tus-berne-football")
