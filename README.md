# Daily report - run kit

Tested mechanics for an automated daily e-commerce briefing (Claude scheduled task). The task prompt, the templates and all store-specific values live outside this repo; this repo holds only the code.

The kit does mechanics only (math, layout, charts, verification, sending). All interpretation - summary, anomalies, tracker, data gaps, actions - is written fresh each run into `text.json`.

| file | role |
|---|---|
| `bu_attr.py` | attribution census from a compact one-line-per-order file (format in header) -> `attr.json` |
| `bu_build.py` | `data.json` + `text.json` + `attr.json` + `ga4.json` + `style.css` + `config.json` -> `live.html`, `email_body.html` |
| `bu_render.js` | Chromium check that every chart drew data + PNG export (`npm i chart.js@4.4.1` first) |
| `bu_finalize.py` | static-image report + JS-disabled mobile check (360/390/414) |
| `bu_send.py` | Make webhook send (dry run unless `SEND`) |
| `style.css`, `lia.b64` | template style block, signature logo |
| `config.example.json` | the keys of `config.json` |

Not in the repo (written by each run into the work folder, both git-ignored): `hook.txt` (webhook URL) and `config.json` (store and account identifiers, email addresses).

Run order: attr -> build -> render -> finalize -> send (dry) -> send SEND (once).
