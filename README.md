# Backing out

A one-screen page with one slider: add cars to the street and watch the odds that a car has to brake hard or swerve when you back out of your driveway. The point: every car that goes by makes leaving your driveway riskier, and your neighbors are backing out, too. It ends by asking for one walked or biked trip and links to the bike islands map. It counts car trips, not residents. Served at [maxmautner.com/backing-out/](https://maxmautner.com/backing-out/).

## Files

| Path | What |
|---|---|
| `site/template.html` | The page: markup and styles. `/*HEAD*/`, `/*HEADER*/`, `/*FOOTER*/` and `/*SCRIPT*/` are filled in by `build_site.py` |
| `site/app.js` | The street, the traffic slider and the close-call model (closed form), inlined into the page |
| `site/config.json` | Base path, bucket, CloudFront ID, contact address, "updated" date |
| `build_site.py` | Writes `dist/backing-out/index.html` with maxmautner.com's head, header and footer |
| `site/og/make_og.py` | The 1200×630 preview image, `og/index.png` |
| `deploy.sh` | Build, render the preview, upload changed files to `s3://maxmautner.com/backing-out/`, invalidate that path |

Styling comes from maxmautner.com's own stylesheet (`/assets/css/site.css`) and its tokens (`--bg`, `--text`, `--accent`, `--font-serif` ...), so the dark-mode toggle in the header works here too. The street drawing keeps its own literal colors.

## Local preview

```sh
python3 build_site.py --dev          # --dev copies the built blog's stylesheet into dist/assets/css/site.css and leaves out analytics
cd dist && python3 -m http.server 8765   # then open http://127.0.0.1:8765/backing-out/
```

## Deploy

```sh
./deploy.sh --dry-run    # build and show what would upload
./deploy.sh              # upload changed files and invalidate /backing-out/*
```

Pillow for the preview image comes from `../san-mateo-speeds/pipeline/.venv` (set `PYOG` to use another Python). Nothing is ever deleted from the bucket. The blog's `s3_website.yml` lists `^backing-out/` under `ignore_on_server`, and `_data/tools.yml` links the page from /tools/.

## Analytics

Google Analytics events, all prefixed `backing_out_`: `traffic` (slider released; `cars_per_hour`), `ending_seen` (the last button was on screen for a second, once per visit), `bike_islands_clicked`, `section_opened` (`section`: `safer` or `how`), `play` and `pause`.

## The model

The odds come from a formula in `site/app.js`, not from measurements. The driver sees as far as the parked cars allow and keeps creeping until the view covers a typical car's stopping distance. A separate Monte Carlo simulation with the same assumptions matched the formula within about 5% (Dec. 15, 2026).

A close call is a car already inside its stopping distance when your bumper enters its lane; it counts close calls, not crashes.

## License

MIT (see `LICENSE`), except the two fonts in `site/og/fonts/`, which keep their own SIL Open Font License.
