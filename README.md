# Ridgeborn (working title)
- `core/ride.cpp`: riding physics (C++), built by `build.sh` to WebAssembly. Same core is meant for Unreal later.
- `web/`: the game. Any static web server works, for example `python3 -m http.server` inside `web/`.
- `web/resorts.js`: list of resorts. Each one is a folder in `web/resorts/`.
- `web/online.js`, `web/net.js`: other riders, races and tables of best times. Inside a Claude artifact they use its shared room; anywhere else they need the small server below, and without it the game simply runs alone.
- `server/relay.mjs`: the whole public version in one program without dependencies: `node server/relay.mjs 8080 times.json` serves the game and the online play. Put it behind HTTPS (any Node host).
- Adding an Austrian resort: the same, with `tools/fetch_at.py`.
- Adding a resort in a country without open laser scans (Gudauri, Bansko): `tools/osm.py` for runs, lifts and houses, `tools/fetch_world.py` for terrain, photo and forest, then `tools/build_all.sh`. `canopy` in its config names the forest tile.
- Adding a French resort: write `tools/resorts/NAME.json`, cut runs and lifts out of the OpenSkiMap files, run `tools/fetch_ign.py` for each job, then `tools/build_all.sh NAME RAW_DIR`, and add a line to `web/resorts.js` and an id in `web/catalog.js`.
- `tests/resort.mjs`: rides every run of a resort from top to bottom.
- `tests/walls.mjs`: throws the rider at walls, stations, pylons and trees, and counts how often one gets through (must be 0).
- `tests/online.mjs`: two browsers meet, talk and race through the server.
- `tests/`: physics checks (`node --test tests/ride.test.mjs`).
- `DATA_LICENCES.md`: every data source and its licence.

## The website
- `server/relay.mjs` serves the game, the online mode and the privacy page (`server/site/`). `npm start` runs it, `npm test` checks it.
- `render.yaml` describes the site for Render: connect the GitHub repository once ("New", "Blueprint"), and every push to the main branch goes online by itself after `npm test` has passed there (`.github/workflows/check.yml`). `Dockerfile` does the same for any other host.
- Players get the new version without doing anything: the page compares versions on the home screen and on the way to another mountain, and reloads there, never during a run. `node tests/renew.mjs` checks this in a browser.
- Settings (environment variables): `SITE_URL` the public address, `CONTACT` an address for the privacy page, `TIMES` the file for best times. Without a permanent disk the best times start again with every new version.
