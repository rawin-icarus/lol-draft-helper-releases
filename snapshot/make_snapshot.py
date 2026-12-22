"""Builds pro-data.json: the last 6 months of tier-1 pro games and player stats from Leaguepedia.

Draft Helper downloads this one file on first start instead of paging through Leaguepedia itself
(which takes minutes because of rate limits), then tops up newer games from Leaguepedia directly.
Run daily by .github/workflows/snapshot.yml. Data: Leaguepedia (lol.fandom.com), CC BY-SA 3.0.

The queries must match the app's own (src-tauri/src/data/cargo_api.rs: build_url, build_players_url).
Usage: python make_snapshot.py OUTPUT.json
"""
import datetime
import json
import sys
import time
import urllib.parse
import urllib.request

API = "https://lol.fandom.com/api.php"
PAGE = 500
DAYS = 183
LEAGUES = ["LCK 20", "LCK Cup 20", "LPL 20", "LEC 20", "LCS 20", "LTA North 20", "LCP 20", "MSI 20", "Worlds 20", "First Stand 20"]

GAME_FIELDS = ["PB.GameId"] + [f"PB.Team{t}{k}{n}" for t in (1, 2) for k in ("Ban", "Pick", "Role") for n in range(1, 6)] + [
    "SG.Tournament", "SG.DateTime_UTC", "SG.Patch", "SG.N_GameInMatch", "PB.Winner"]
PLAYER_FIELDS = ["SP.GameId", "SP.Side", "SP.Role", "SP.Champion", "SP.Link", "SP.Team", "SP.Kills", "SP.Deaths",
    "SP.Assists", "SP.CS", "SP.Gold", "SP.Items", "SP.Runes", "SP.KeystoneRune", "SP.PrimaryTree",
    "SP.SecondaryTree", "SP.SummonerSpells", "SP.Trinket", "SP.PlayerWin", "SG.Tournament", "SG.DateTime_UTC"]


def where(since):
    leagues = " OR ".join(f'SG.Tournament LIKE "{p}%"' for p in LEAGUES)
    return f'SG.DateTime_UTC >= "{since}" AND ({leagues})'


def query(tables, join_on, fields, order_by, since, offset):
    params = {"action": "cargoquery", "format": "json", "tables": tables, "join_on": join_on,
              "fields": ",".join(fields), "where": where(since), "order_by": order_by,
              "limit": str(PAGE), "offset": str(offset)}
    req = urllib.request.Request(API + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "lol-draft-helper-snapshot/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def pull(name, since, **q):
    rows, offset = [], 0
    while True:
        backoff = 4
        while True:
            time.sleep(2)
            v = query(since=since, offset=offset, **q)
            code = (v.get("error") or {}).get("code")
            if code == "ratelimited":
                if backoff > 256:
                    sys.exit(f"{name}: Leaguepedia kept rate-limiting")
                print(f"{name}: rate limited, waiting {backoff}s", flush=True)
                time.sleep(backoff)
                backoff *= 2
                continue
            if code:
                sys.exit(f"{name}: Leaguepedia error {code}")
            break
        page = v["cargoquery"]
        rows += page
        offset += len(page)
        print(f"{name}: {offset}", flush=True)
        if len(page) < PAGE:
            return rows


def main(out):
    since = (datetime.date.today() - datetime.timedelta(days=DAYS)).isoformat()
    games = pull("games", since, tables="PicksAndBansS7=PB,ScoreboardGames=SG", join_on="PB.GameId=SG.GameId",
                 fields=GAME_FIELDS, order_by="SG.DateTime_UTC ASC, SG.GameId ASC")
    players = pull("players", since, tables="ScoreboardPlayers=SP,ScoreboardGames=SG", join_on="SP.GameId=SG.GameId",
                   fields=PLAYER_FIELDS, order_by="SG.DateTime_UTC ASC, SP.GameId ASC, SP.Side ASC, SP.Role ASC")
    # Never publish an empty or half-empty snapshot over a good one.
    if not games or len(players) < len(games) * 5:
        sys.exit(f"suspicious result: {len(games)} games, {len(players)} player rows")
    snap = {"version": 1, "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "since": since, "source": "Leaguepedia (lol.fandom.com), CC BY-SA 3.0",
            "games": {"cargoquery": games}, "players": {"cargoquery": players}}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {out}: {len(games)} games, {len(players)} player rows")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pro-data.json")
