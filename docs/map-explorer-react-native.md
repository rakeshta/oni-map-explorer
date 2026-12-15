---
cursor:
  subagentId: "bc-50ac1b0c-1e2c-5e7c-aa1a-d4f719e053d9"
---

# Replicating the ONI map explorer in React Native

Checked live on 5 December 2026 (Melbourne). This is a build brief, not legal advice.

**Headline.** A phone app can show the same maps players care about — biomes, geysers, points of interest, traits, and the starmap — without writing a new world generator. The public Rust library [oniworldgen-rs](https://github.com/barratt/oniworldgen-rs) already does that for game build 744825, and the site's own world page already returns the same kind of polygon data as JSON. Drawing that on a phone is a normal React Native job. Searching millions of seeds, matching the game after every patch, and shipping Klei's art are the expensive parts.

The URL `https://mapsnotincluded.org/map-explorer` is not the page to copy pixel for pixel. It is a Vue shell around someone else's canvas app. The page to treat as the spec is `/world/:coordinate`, which is what the homepage search opens.

## 1. What the web app actually does

The site shell is a Vue app (Vite, Bootstrap, dark theme). The navbar on this visit was Leaderboard, Map Explorer, World Trait Finder, Help, Contribute, plus Don't Starve, Discord, and GitHub. There is no separate terms page: `/terms` returns the same app shell. Privacy is a real page, last updated October 2026.

**Map Explorer** (`/map-explorer`, and `/map-explorer/<coordinate>`) is an iframe of Stefan Oltmann's ONI Seed Browser at `https://stefan-oltmann.de/oni-seed-browser?embedded=mni`. The UI is a Kotlin/Compose WebAssembly app drawn on a Skia canvas ("made by Stefan Oltmann with Kotlin"). There are no HTML controls inside the frame.

What that canvas app showed:

- A count of **2,175,850** seeds and a filter panel: Oxygen Not Included vs Spaced Out!, DLC switches for Frosty Planet, Prehistoric Planet Pack, and Aquatic Planet Pack, game-mode tiles (Standard, Classic, Spaced Out!, The Lab), cluster tiles (Terra, Oceania, Rime, and the rest of the base set; Terrania, moonlets, and the other Spaced Out clusters once that mode is on), a Remix field (mixing code, shown as `-/-`), and AND/OR rules for world traits, biomes, and per-geyser counts.
- Reset, Search, and a copy-link control. Search stays disabled until a cluster is chosen.
- Result cards: coordinate, thumbnail, geyser and POI icons, a share URL, a local bookmark, and a rocket icon. Terra search reported 49,709 hits and listed coordinates downward from `SNDST-A-50053-0-0-0`. No sort control and no page buttons were visible.
- Opening a card shows one asteroid: a left biome list, a flat-coloured Voronoi map with geyser and POI sprites, and geyser cards (average output, eruption timing, active/dormant cycles). Clicking a biome greys out the other cells. Wheel and drag did not zoom or pan.
- The rocket opens a vertical list of distance bands from 190,000 km down to 20,000 km (vanilla space destinations). It is not a hex map.
- Bookmarks stay on the device. A Steam login string exists in the app; that screen did not appear, and login was not attempted.
- A valid coordinate always draws, including `SNDST-A-999999999-0-0-0`. `zzz` shows "The coordinate format is invalid".
- A Spaced Out multi-asteroid detail view was not opened, so tabs-per-asteroid inside this iframe are unconfirmed.

**Homepage search** (`/`) is a different product, backed by `search.mapsnotincluded.org`. It has a free-text box ("3 AI searches left today", "Sign in with Steam for 10"), six presets (Oil rich, Jackpot start, Cool steam start, Metal volcanoes, No volcanoes, Metal rich), and an Add filter builder (starting asteroid vs whole cluster; geysers, traits, critters and plants, distance, world, geyser quality). Preset search from this machine returned **403** `ip_blocked` ("Searching through a VPN, proxy or hosting provider isn't available"). The result list was not seen.

**World page** (`/world/:coordinate`) is the site's own viewer, and it is the one worth copying. For `SNDST-A-1-0-0-0` and `SNDST-C-1-0-0-0` the API returned a cluster of asteroids with size in tiles, biome polygons, geysers (position plus eruption numbers), POIs, traits, and a hex starmap (`q`, `r`). The client draws those polygons in SVG, with zoom, and can also show a server-rendered WebP that uses the game's textures, plus a per-cell element view. Favourites on this page require Steam. The on-screen credit says sprites and the geyser rating style come from Stefan Oltmann's seed browser (AGPL-3.0), trait names and icons from Sgt_Imalas (MIT), and the game art from Klei.

**World Trait Finder** (`/trait-finder`) is another iframe, `https://sgt-imalas.github.io/ONITraitFinder/`, a Blazor app. It computes traits for any seed. It does not show the geyser map.

**Other routes.** Leaderboard ("ten worlds starred by the most players") failed: `GET /worlds/favourites/top` was 404. `/seed-viewer` and `/starmap-generator` are placeholder pages in the bundle, not tools. Help still describes the older contributor-queue workflow ("append a seed to the URL", "request a map"). That FAQ is behind the UI: the explorer has a coordinate field, and any valid coordinate renders.

## 2. Where the map data comes from

Two pipelines are live. They are not the same dataset.

**Seed browser (the iframe).** Maps are generated in the browser. A Web Worker runs WebAssembly built from oniworldgen-rs (`generate_map_data`, `generate_from_coordinate`, and related exports). No per-seed JSON or image is fetched for the map itself. The filterable list is a static file per cluster: `GET https://mnidata.stefan-oltmann.de/SNDST-A.searchindex` returned `application/protobuf`, zstd-compressed, 696,557 bytes, `Access-Control-Allow-Origin: *`, last modified 23 June 2026. `GET https://mnidata.stefan-oltmann.de/count` returned the text `2175850`. Filtering happens on the device after that download. The protobuf layout was not documented on the pages that were read, so a React Native app cannot treat that file as a stable API.

**World page and homepage search.** `https://search.mapsnotincluded.org` serves JSON. These calls succeeded from this environment on 5 December 2026:

| Call | What came back |
| --- | --- |
| `GET /clusters` | 41 clusters. Each item is `prefix`, `name`, `gameMode` (`base` or `spacedOut`), `requiredDlcs`, `startAsteroid`, `worlds`. The `worlds` fields sum to **8,507,041**. Terra alone is 618,294, which is a different corpus from the seed browser's 49,709 Terra hits. |
| `GET /filter-catalog?v=5` | Zones, POIs, critters, plants, remixes, geysers (28, with min/max/typical output), traits, and per-cluster counts. About 50 KB. |
| `GET /worlds/SNDST-A-1-0-0-0/detail` | 15 KB JSON. One 256×384 asteroid, 8 biomes with polygon rings, 20 geysers, 13 POIs, `gameVersion` **744825**. |
| `GET /worlds/SNDST-C-1-0-0-0/detail` | 41 KB JSON. Terrania: 9 asteroids and 40 starmap entries. |
| `GET /worlds/<coord>/detail?format=bin` | `application/vnd.mni.world`, about 2.3 MB for Terra. Magic `MNIW`, version 1, a JSON header, then typed arrays of element, mass, temperature, and disease per cell. Response headers included `X-MNI-Tiles: settled` and `X-MNI-Settle: ready`. |
| `GET /worlds/<coord>/render?world=0&settled=0&format=json` | `{status, key, credit, url}`. The `url` is a WebP. The presettle image was 433 KB (`image/webp`). Settled was also `status: ready`. |
| `GET /worlds/<coord>/favourite` | `{favourites, favourite, signedIn}` with no login. |
| `GET /usage`, `GET /presets`, `GET /site-config` | Anonymous AI quota (3/day, 10 if signed in), the six presets, and `searchCosts`. |
| `POST /search` | **403** `{"status":"ip_blocked",...}`. A successful search body was not observed. The client code handles statuses including `coordinate`, `searching` (with a `jobId`), `done`, `rate_limited`, and `ip_blocked`. |

Browser CORS on that host allows only `https://mapsnotincluded.org`. A native app is not bound by CORS, and `GET /worlds/.../detail` returned 200 with no API key. The privacy page says they hash IPs, keep a browser fingerprint, and block Tor, VPNs, and cloud providers specifically to stop scraping. Nothing on the site offers this as an API for other apps. Using it as the backend of a shipped app needs a yes from the people who run it (`hello@mapsnotincluded.org`).

**Generator you can ship beside the app.** [oniworldgen-rs](https://github.com/barratt/oniworldgen-rs) is AGPL-3.0-only. The README and the npm package `oniworldgen` 2.1.0 say: give it a coordinate (`PREFIX-SEED-SETTINGS-STORY-MIXING`, for example `SNDST-A-1-0-0-0`) and it returns asteroids, biome polygons, geysers, POIs, traits, and the starmap for build 744825. It does not return cell grids or the settle simulation. Ambient oil positions are approximate. Critters and plants appear only after settle (`worldgen-settle` in the same repo). The wasm build embeds worldgen tables taken from a local install of the game; the package NOTICE says that data is Klei's and is not under the AGPL.

So a React Native app does **not** have to reimplement worldgen. It does have to either embed that library, or call the site's world endpoint with permission. Reimplementing Klei's generator is the whole project the Rust port already is.

The parent repo [barratt/mapsnotincluded.org](https://github.com/barratt/mapsnotincluded.org) is public and linked from the site. Its README still points at a daily database export. The export repo `StefanOltmann/oni-seed-browser-data` exists and is GPL-3.0; its GitHub releases list was empty on this check. The live seed-browser index above was last modified in June 2026, six months before this visit.

## 3. A practical React Native architecture

**Navigation.** React Navigation, native stack. Four screens are enough: a coordinate home (paste a code, recent coordinates), a world screen with one asteroid at a time and a cluster switcher, a hex starmap, and a local saved list. Deep link `onimaps://world/SNDST-A-1-0-0-0` and a share sheet that copies the coordinate.

**Map rendering.** This is not a geographic map. Mapbox and `react-native-maps` do not fit. Draw biome polygons with `react-native-svg` or Shopify Skia, and put geyser and POI markers in the same view. Pinch-zoom with React Native Gesture Handler. The world page already does this in SVG; Terra's polygon JSON is 15 KB and Terrania's full cluster is 41 KB, which is comfortable on a phone. Match that schematic. Leave the seed browser's non-zooming Skia canvas behind.

The per-cell view is a different cost: a 256×384 Terra world arrived as a 2.3 MB binary, and a cluster has many worlds. If you add it later, decode it off the UI thread and draw one asteroid's `ImageData` into Skia. The in-game WebP is a server render that uses Klei textures. Skip it until the art question in section 5 is settled.

**Data layer.** One `WorldSource` interface that returns the JSON shape already used by `/worlds/:coordinate/detail` (coordinate, cluster, asteroids with polygons/geysers/pois/traits, starmap). Implement it with oniworldgen, compiled as a small native module (the Rust crate, called from Kotlin and Swift, or UniFFI). Run `generate` off the JS thread. Cache the JSON in SQLite keyed by coordinate and generator version (`744825+2.1.0` is what `worldgen.version()` reports today).

A WebView around the seed browser or the wasm npm package will work as a prototype and will feel like a slow website (the wasm shell took about 5–8 seconds to become usable in a headless browser, and a map took another 2–4 seconds, with no GPU). It is the wrong v1.

**Offline.** Any coordinate the device has generated stays available. There is no offline catalog of millions of seeds in v1.

**Leave out of v1.** AI search and Steam login. The trait finder. Settled simulation, critters, and plants. Element, temperature, and disease overlays. Game-texture renders. Leaderboard. The contributor request queue. Remix-code authoring (accept a mixing suffix if the user pastes one; do not build the trait-finder mixing UI). Ads.

## 4. Phased scope

Rough ranges for one developer who already ships React Native and can wire a native module. They are engineering time, not a calendar.

| Phase | What ships | Effort | Character |
| --- | --- | --- | --- |
| 1. Coordinate viewer | Paste a coordinate. Show the start asteroid: biome map, geyser cards, POIs, traits, cluster name, game build. Cache and share the coordinate. Base Terra and one Spaced Out cluster. | **3–5 person-weeks** | UI and gestures are straightforward. The native generator hookup is the real work. Calling their JSON instead drops this toward 2–3 weeks and ties the app to an unofficial endpoint. |
| 2. Whole cluster | Every asteroid, hex starmap, cluster list for base and Spaced Out including the three planet packs, local favourites. | **3–5 person-weeks** | Straightforward once `generate` returns a cluster. Mostly layout and empty states. |
| 3. Search | Filter by geyser, trait, and biome across a real catalog, the way the explorer does. | **8–16 person-weeks**, plus the machines that build the index | The UI is ordinary. The data is not. Their search host blocks this environment and is capped at a few AI queries a day. Building your own index means running worldgen across on the order of 8.5 million worlds and storing the summaries. Ask them for an export before you build that. |
| 4. Game-like maps | Settled liquids, critters and plants, per-cell overlay, texture renders. | **8–12 person-weeks** after a legal review, then every game patch | `worldgen-settle` exists. Texture rendering uses Klei's assets. This is where mobile memory and ONI patches hurt. |

A version players would recognize as "the map explorer on a phone" — open a seed, read the cluster, no search engine — is about **6–10 person-weeks**. A searchable catalog of every seed is a second project.

## 5. Risks

**Legal and IP.** Decide this with a person, not from this note.

- oniworldgen-rs and the site frontend are AGPL-3.0. The generator README says the license covers the npm package too. Shipping that code inside an app raises the usual AGPL distribution questions. The parent GitHub repo's license API returns no license file; `frontend/LICENSE` is the AGPL text, and the README talks about AGPL.
- The generator NOTICE says the embedded worldgen data is derived from Oxygen Not Included, belongs to Klei, and is not covered by the AGPL. The world-page render credit reads: "Rendered with Oxygen Not Included assets © Klei Entertainment. Fan art; not affiliated with or endorsed by Klei."
- Klei's [Player Creation Guidelines](https://support.klei.com/hc/en-us/articles/360029880791-Player-Creation-Guidelines) (support article, updated 17 October 2022) list fan sites, tools, and apps as player creations. The public rules on that page: make it clear the creation is not by Klei, be respectful, follow their terms. Public sharing for free is described as allowed. Commercial use is described as not allowed, with narrow exceptions (small-batch handmade goods, and ads on videos). A paid app, an app with ads, or a store listing that looks official is the decision to take to a human before you build phase 4 or charge anything.
- Stefan's seed browser README says its images are Klei's, used under those guidelines, and the code is AGPL-3.0. That repo is archived. Trait names and icons are credited on the world page as MIT, from Sgt_Imalas.
- The site's own privacy page (October 2026) describes fair-use limits and scraping detection. It does not grant a third-party app the right to call `search.mapsnotincluded.org`.

**API stability.** There is no versioned public API document. CORS is locked to the website. `POST /search` is actively blocked for hosting and VPN addresses. `GET /worlds/:coordinate/detail` worked without a key on this date and can change without notice. The seed-browser index on `mnidata.stefan-oltmann.de` is easy to download and was already six months stale. The June index (2.2 million filterable seeds) and the December cluster counts (8.5 million worlds) do not match.

**Worldgen parity.** Both the library and the live world payload are pinned to build **744825**. The Help page already describes an in-game mixing bug: the map is the same, the letters at the end of the coordinate are not. Story traits, DLC mixing, and the settle step are where a hand-rolled generator will drift. Use their generator, and plan to bump it when they do. Their hash service exists because ONI updates change worldgen files.

**Mobile performance.** Polygon maps and a hex starmap are fine. The 2.3 MB-per-asteroid cell payload, several asteroids in a cluster, and a settle simulation are the heavy path. Generate summaries on a background thread and cache them. Do not load the Kotlin wasm (about 4.6 MB) plus Skia wasm (about 8.7 MB) in a WebView.

**Maintenance.** You are tracking a live game and a live fan project that has already replaced its data pipeline once (contributor maps and a protobuf index, then a Rust generator and an 8.5 million world search index). Promise "matches the current game" only if someone keeps oniworldgen-rs in the release. Promise "opens a coordinate and draws what that library returns" and the maintenance load stays bounded.

## 6. First slice to ship

Ship a coordinate viewer and stop.

1. Home screen: one text field, a few recent coordinates, and two samples (`SNDST-A-1-0-0-0`, `SNDST-C-1-0-0-0`).
2. Generate that coordinate with oniworldgen on device. Show the generator version on the screen so players can see which game build it matches.
3. World screen: biome polygon map with pinch zoom, geyser cards (rate, eruption, active cycles), POI list, traits, and a switcher for the other asteroids in the cluster. Hex starmap for Spaced Out coordinates.
4. Save and share the coordinate text. Cache the JSON so airplane mode still opens it.
5. Footer line in the spirit of theirs: fan-made, not by Klei, and name oniworldgen-rs.

That slice is useful the day a player copies a coordinate out of the game. It does not need their servers, an account, or a search index. If the AGPL-in-an-app question is unacceptable, the same UI can be built against `GET /worlds/:coordinate/detail` after a written yes, with a banner when the network is down.

Ask the MapsNotIncluded maintainers before phase 3. The address on the contribute page is `hello@mapsnotincluded.org`.
