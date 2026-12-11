# East Africa FX Explorer (view-only edition)

Animated, filterable trendlines of Kenya, Tanzania and Uganda currencies against the US dollar and the euro (Jun 2000 to Dec 2026).

**How the data is protected**

| Layer | What it does |
|---|---|
| Public GitHub repo | Contains code and the page only. No xlsx, no CSV, no rate series. `private/` and `drive_upload/` are git-ignored. |
| Private Google Drive folder | Holds 8 small JSON view files. Never shared with anyone. |
| Apps Script web app (`apps_script/Code.gs`) | Runs as you, reads the folder, returns one whitelisted view per request. No listing, no bulk export, global request ceiling. |
| The dashboard | Loads only the view a chart needs. No daily series, no Data tab, no CSV button, no table. |

**What this cannot do.** Anything a browser can draw can be copied by a determined person (via the network tab or screenshots). This design removes the raw daily series and every convenient export, and keeps the source files private; it does not make drawn values un-copyable. If you need that, put the dashboard behind a sign-in.

## Layout
- `build.py` reads `private/Dollar_rates_EA.xlsx` and writes `docs/` (public) and `drive_upload/` (private).
- `config/leaders.csv`, `config/config.js` (set `FX_API`), optional `config/boundaries.geojson`.
- `static/`, `templates/` are the page sources. `apps_script/Code.gs` is the data service.

## Set up (once)
1. Put your workbook at `private/Dollar_rates_EA.xlsx`, run `python build.py`.
2. Create a **private** Drive folder, upload the 8 files from `drive_upload/`. Copy the folder ID from its URL.
3. script.google.com > New project > paste `apps_script/Code.gs`, set `FOLDER_ID`. Deploy > New deployment > Web app > Execute as **Me**, access **Anyone**. Copy the `/exec` URL.
4. Put that URL in `config/config.js` (`FX_API`), run `python build.py` again.
5. Push to a **new** GitHub repo (see warning), Settings > Pages > Source: GitHub Actions.

## Update the data
Replace the workbook, `python build.py`, re-upload the 8 files to the same Drive folder (replace, keep the names). No redeploy needed.

## Warning: old repo history
If an earlier version with the xlsx or `fx_daily.csv` was ever pushed, it is still in git history and on the old Pages site. Use a brand-new repository (or rewrite history) and delete the old one.

## Notes
- Views: weekly, monthly, quarterly, yearly x average / end of period. Daily is not offered.
- Scorecard averages use weekly values, so they can differ slightly from daily-based averages.
- Euro rates equal dollar rates times one common EUR/USD series, so they are not an independent source.
- Tanzania and Uganda daily series contain isolated spikes above 5% that mostly reverse; they are left as supplied and listed on the page.
