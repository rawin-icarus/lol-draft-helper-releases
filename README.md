# lol-draft-helper-releases
Draft Helper installers and auto-update files. The app's source code is private.

- **Releases:** installers and `latest.json` for the app's auto-updater.
- **`data` release:** `pro-data.json`, a daily snapshot of the last 6 months of tier-1 pro games, built by
  `.github/workflows/snapshot.yml` with `snapshot/make_snapshot.py`. The app downloads it once on first
  start, then tops up newer games from Leaguepedia itself.

Pro data: [Leaguepedia](https://lol.fandom.com), licensed CC BY-SA 3.0.
Draft Helper isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties.
