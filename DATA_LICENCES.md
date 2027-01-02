# Data sources and licences

Checked 30 Dec 2026 through web search summaries plus live requests where noted. Read the full terms, with a lawyer, before commercial release.

| Source | Use | Licence / commercial use | Obligation | Status |
|---|---|---|---|---|
| [swisstopo swissALTI3D](https://www.swisstopo.admin.ch/en/conditions-geodata) | Swiss terrain, 0.5 m and 2 m | Free, commercial use allowed | Credit "Federal Office of Topography swisstopo" | Zermatt tiles found; one 2 m tile downloaded |
| [swisstopo swissSURFACE3D raster](https://www.swisstopo.admin.ch/en/conditions-geodata) | Tree positions and heights, building heights (surface minus ground) | Free, commercial use allowed (same swisstopo terms) | Credit "Federal Office of Topography swisstopo" | Tiles for the test slope downloaded and used |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Buildings, restaurants, roads | ODbL, commercial use allowed | Credit contributors; share-alike on derived databases | Zermatt extract downloaded |
| [OpenSkiMap](https://wiki.openstreetmap.org/wiki/OpenSkiMap) | Runs, lifts | ODbL according to third parties; official wording NOT confirmed | As OSM, plus credit OpenSkiMap | Zermatt data downloaded |
| [MeteoSwiss open data](https://opendatadocs.meteoswiss.ch/general/terms-of-use) | Measured weather | CC BY 4.0 | "Source: MeteoSwiss"; no implied endorsement; no excessive requests | Live readings received |
| [Open-Meteo](https://open-meteo.com/en/terms) | Forecasts outside Switzerland | Data CC BY 4.0; free API is NON-COMMERCIAL, paid plan needed | Link back to Open-Meteo | Host allowed, but requests failed; untested |
| [swisstopo SWISSIMAGE 2 m](https://www.swisstopo.admin.ch/en/conditions-geodata) | Rock and forest colour of the Swiss mountains | Free, commercial use allowed (same swisstopo terms) | Credit "Federal Office of Topography swisstopo" | Used |
| [swisstopo swissBUILDINGS3D 2.0](https://www.swisstopo.admin.ch/en/conditions-geodata) | Building shapes | Free, commercial use allowed (same swisstopo terms) | Credit "Federal Office of Topography swisstopo" | Used, 2,609 buildings |
| [Copernicus Sentinel-2](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice) via Sentinel-2 COGs on AWS | Snow cover on the peaks: Zermatt 19 March 2026, French resorts 27 February 2026, Austrian resorts winter pictures of 2025 and 2026 (exact scenes in `tools/resorts/*.json`) | Free, commercial use allowed | "Contains modified Copernicus Sentinel data 2026" | Used |
| [Copernicus DEM GLO-30](https://spacedata.copernicus.eu/) | Mountains outside Switzerland, 30 m | Free, commercial use allowed with its notice | The long DLR / Airbus notice, shown under "About" | Used; exact wording to be checked by a lawyer |
| IGN France: LiDAR HD, RGE ALTI, BD ORTHO, BD TOPO ([data.gouv.fr](https://www.data.gouv.fr/datasets/referentiel-a-grande-echelle-rge/)) | Terrain, trees, imagery and buildings of Val Thorens, Les Arcs, Val d'Isère and Courchevel | Licence Ouverte / Etalab 2.0, commercial use allowed. Confirmed through search summaries, NOT by reading IGN's own page (host blocked here) | Name IGN and the date of the data | Used; read the official page before release |
| BEV Austria, ALS terrain and surface models 1 m ([data.bev.gv.at](https://data.bev.gv.at/)) | Terrain, trees and roof heights of Ischgl and Mayrhofen | CC BY 4.0, commercial use allowed. Confirmed through search summaries, NOT by reading BEV's own page | Credit "© BEV" and the licence, say that the data was changed | Used; read the official page before release |
| [basemap.at](https://basemap.at/) orthophoto | Rock and forest colour of the Austrian mountains | CC BY 4.0, commercial use allowed. Confirmed through search summaries | "Data source: basemap.at" | Used; read the official page before release |
| [Overture Maps](https://docs.overturemaps.org/attribution/) buildings, release 2026-12-16 | House outlines in Austria | ODbL (OpenStreetMap outlines, plus Microsoft outlines) | Credit OpenStreetMap contributors, Overture Maps and Microsoft; share-alike on derived databases | Used |
| [High Resolution Canopy Height Maps by Meta and WRI](https://registry.opendata.aws/dataforgood-fb-forests/), v1, 1 m | Trees of Gudauri and Bansko, and taking the forest off the 30 m heights there | CC BY 4.0, commercial use allowed. Confirmed through search summaries of the AWS registry page | "Meta and World Resources Institute (WRI) 2024, source imagery © 2016 Maxar", the licence, and that the data was changed | Used |
| MakeHuman base mesh and clothing assets | Rider bodies and faces | CC0, commercial use allowed | None (credited anyway) | Used, heavily reworked |
| [Poly Haven](https://polyhaven.com/license) | Photographed surfaces with their normal maps: snow_02, snow_floor, snow_03, rock_face_03, planks_brown_10, brown_planks_03, rock_wall_10, painted_plaster_wall, concrete_wall_008; tree scans | CC0, commercial use allowed | None (credited anyway) | Used, packed by `tools/textures.py` |
| [three.js](https://github.com/mrdoob/three.js/blob/dev/LICENSE) r187 | Browser 3D library | MIT, commercial use allowed | Keep the licence text | Bundled, licence file in `ski/web/lib/` |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) 0.22 (simplifier only) | Makes lighter versions of dense meshes | MIT, commercial use allowed | Keep the licence text | Bundled, `web/lib/meshoptimizer-LICENSE.txt` |
| Archivo typeface | Interface text | SIL Open Font License 1.1, commercial use allowed (licence file read) | Keep the licence | Bundled, `web/data/archivo-LICENSE.txt` |
| [Natural Earth](https://www.naturalearthdata.com/) via npm `world-atlas` (ISC) | Country outlines on the globe and on the map of Europe | Public domain | None required, credited anyway | Used |

## In the advert (video)
- Game scenes: everything listed for the current build.
- Map of Europe: Copernicus DEM GLO-90, Natural Earth outlines, computed lighting. The snow on it is painted by altitude, not observed.
- Mountains named in the video: Copernicus DEM GLO-30 and Copernicus Sentinel-2 winter images. Val Thorens, Les Arcs, Cervinia 27 Feb 2026; Ischgl 15 Feb 2023; Mayrhofen 3 Mar 2025; Passo Tonale 26 Feb 2026; edges filled from nearby dates in 2023, 2025 and 2026.
- Music: original, generated by our own script. Typeface: Archivo, SIL Open Font License 1.1 (licence file read).
- The credit line on the last frame must stay, and the full credits belong in the post text.
- Legal flag: resort and town names in an advert carry more trademark risk than inside the game, because they can suggest partnership. "Matterhorn" is not written in the video. Get advice before paid advertising.
- "RIDGEBORN" is a placeholder title. No trademark search has been done.

## In the current build
Every resort, by country: Switzerland (swisstopo), France (IGN), Austria (BEV, basemap.at, Overture), Italy, Georgia and Bulgaria (Copernicus DEM GLO-30, Meta and WRI canopy heights, Sentinel-2, OpenStreetMap). Ground over a border comes from swisstopo where it reaches, otherwise from Copernicus DEM GLO-30 and Sentinel-2 (`tools/fill.py`). The list of resorts is `web/resorts.js`; `tools/resorts.tsv` and `tools/resorts/ID.json` hold what each was built from. swissALTI3D, swissSURFACE3D, SWISSIMAGE, swissBUILDINGS3D, IGN LiDAR HD / RGE ALTI / BD ORTHO / BD TOPO, swissBUILDINGS3D, OpenStreetMap, OpenSkiMap, Copernicus Sentinel-2, Copernicus DEM, Poly Haven (snow, rock, tree scans), three.js, Archivo. Credits are in the game under "About". `web/resorts/*/slope.json` holds the OSM-derived runs, lifts and places and falls under ODbL. Terrain Tiles by Tilezen is no longer used.

### Gudauri and Bansko: how exact they are
No open laser survey of Georgia or Bulgaria was found, so the ground there is the 30 m Copernicus surface with the forest taken off (`tools/fetch_world.py`). Peaks, ridges, valleys and slope angles over about 50 m are measured. UNVERIFIED: anything smaller, the cut of the ski roads, house heights where OpenStreetMap has none, and the red colour of Sadzele 1 and Sadzele 3 (OpenStreetMap gives them no difficulty). Runs that climbed because of the coarse data were smoothed until they fall, by at most 12 m. FABDEM was not used: its licence is non-commercial.
Spellings: OpenStreetMap writes the Gudauri run "Frini" and its lift "Firni"; the game uses "Firni" for both. Bansko's names are transliterated from Bulgarian.

### Resorts added by the automatic builder (January 2027)
`tools/new_resort.py` picks the 6.2 x 5.8 km box with the most runs, so a large ski area is never complete: runs and lifts outside the box are left out. Names of runs, lifts and places are OpenStreetMap's, with numbers, brands and bracketed notes taken out. UNVERIFIED: which of several runs of one name is the main one, lift types where OpenStreetMap has none, and the time of the clearest winter picture as "typical" snow.
Italian resorts stand on 30 m heights, like Gudauri and Bansko: peaks, valleys and slope angles over about 50 m are measured, smaller shapes are not.

### Snow parks and magic carpets
- Magic carpets are mapped in OpenStreetMap (ODbL): position, length and name, with brand names taken out (`tools/carpets.py`). A carpet that would cross the middle of a run is left out. Zermatt's two lie outside our area. UNVERIFIED: speed (0.8 m/s), width, huts, and how each roof looks.
- Park areas and names are from OpenStreetMap; the order and size of kickers, boxes and rails is ours everywhere. "Vans" was taken out of the name of Mayrhofen's park.
- Every park that OpenStreetMap maps inside the ground we built is in the game. Left out because they lie outside it: in Tignes two more snow parks, Half-Pipe Val Claret, Easy Border, Boarder Cross and the freestyle stadiums; in Val Thorens BK Park and Pixel Area; in Les Arcs the larger part of Apocalypse Park. Left out on purpose: a timed run that carries a car brand's name.
- INVENTED: the half-pipes (at most one in each resort) and every table, rainbow and kinked rail. They stand where the real ground is straight, even and steep enough inside a real park.
- INVENTED: "Ridgeborn Park" in Bansko and in Zermatt. No usable park is mapped inside our area there, so we built our own beside a real run, under our own name. The ground is real.
- The sun stands 21.5 degrees high everywhere, at the hour that lights most runs of each resort. Shadows of the mountains are computed from the real terrain (`tools/sun.py`).

## Rules
- Keep OSM/OpenSkiMap-derived data in its own files, separate from swisstopo terrain and our own hand edits, so share-alike stays contained. Be ready to publish that derived database.
- Ship no logos and imply no partnership.
- Every guessed value carries `verified: false`.

## Open questions
- No licensed source for live open/closed lifts and runs has been identified.
- Permission needed or legal review: resort name in the game title, sponsor-branded lift names ("Hublot-Express" appears in the game as "Gant – Blauherd"), restaurant names (the game uses place names only, e.g. "Rothorn restaurant") and recognisable interiors.
- Real run and lift names (Obere National, Kumme, Patrullarve and others) are shown as facts from OpenStreetMap; ask the lift company or a lawyer before commercial release.
- Unverified guesses in the current build: run widths, snow on each run, lift speeds, cabin types, pylon heights, building facades, terraces, tree species.
- French piste names include people's names and "Les 3 Vallées", "Paradiski" and resort names are registered brands. Facts on a map are lower risk than a title or an advert; get advice.
- "Ridgeborn" is a placeholder title with no trademark search.
- Mayrhofen: the satellite picture shows a valley floor without snow. The game puts snow on the open meadows there, which is a guess.
- Ischgl's runs carry numbers only in the game, as on the resort's signs.
- Cervinia: the regional survey's servers are not reachable from the build machine. Passo Tonale: no open source at this quality found that can be reached. Neither is in the game.

## Online play
- Other riders see: nickname, look, position, one of eight fixed phrases, race times. No free text is sent, so there is nothing to moderate except nicknames.
- With your own server (`server/relay.mjs`) you are responsible for a privacy notice (IP addresses reach the server, best times and nicknames are stored) and for the rules on children's data (GDPR, COPPA). Get advice before a public launch.

## Snow parks

The areas and names of the snow parks are from OpenStreetMap (ODbL 1.0, attribution as above), read once through api.openstreetmap.org. The jumps, boxes and rails inside them are placed by our own rule (`tools/parks.py`), not surveyed: resorts rebuild their parks each winter. UNVERIFIED. A run that carries a car maker's name was left out.
