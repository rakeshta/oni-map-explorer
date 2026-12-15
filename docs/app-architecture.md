---
cursor:
  subagentId: "bc-bcba70d0-4d9f-55b1-9e4a-2a48a6dfdeb7"
---

# ONI map explorer: app architecture

Updated 13 December 2026 (Melbourne). This is the current plan. Rust facts below were checked against [oniworldgen-rs](https://github.com/barratt/oniworldgen-rs) `main` at commit `22ef0db` (25 November 2026, 8:32 pm Melbourne). Crate `oniworldgen-wasm` is version **2.1.0** and generates game build **744825**.

The product is locked. The apps are free: no ads, no in-app purchase, no search, no trait finder, no accounts, no server. The player picks Classic, Spaced Out!, The Lab, and the DLC packs, enters a seed, and that machine generates a zoomable, pannable map. Several seeds stay on that machine as the generated JSON.

Where a choice is a judgment, the paragraph says so. Names of functions are either names that exist in commit `22ef0db`, or names this repository will add. The two are kept apart.

## Repository

One repository, three apps, one generator.

```
Cargo.toml                  Rust workspace
pnpm-workspace.yaml         JavaScript workspace
apps/mobile/                bare React Native (iOS and Android)
apps/desktop/               Tauri (Windows, macOS, Linux)
apps/web/                   browser UI, generator compiled to wasm
crates/oni-map-core/        the only generate implementation
crates/oni-map-ffi/         phone C ABI; calls oni-map-core
crates/oniworldgen-rs/      upstream pinned at 22ef0db
packages/ports/             WorldGen and SeedStore
packages/domain/            entities, view-models, use-cases
```

**Judgment.** JavaScript packages use pnpm workspaces. The scope name is `@oni-me` (`me` is map-explorer): `@oni-me/ports`, `@oni-me/domain`. `crates/oni-map-ffi` sits beside the core crate so the Cargo workspace builds the phone binding; it is the C ABI already chosen for the phone, and it is not a second generator. Upstream stays a git submodule at `22ef0db`.

Each app generates on the machine in front of the player. The phone and the desktop app generate in their process. The web app generates in the browser. Nothing is uploaded.

## Language, lint, and formatting

| Piece | Language and tools |
| --- | --- |
| `packages/ports`, `packages/domain`, and the desktop and web screens | TypeScript, `"strict": true`, plus `noUncheckedIndexedAccess`. That extra flag is a judgment: biome polygons are indexed arrays. |
| `apps/mobile` | TypeScript on **bare React Native 0.88.1** (the stable release; 0.89 was still a release candidate on 3 December 2026), created with `@react-native-community/cli`. The New Architecture stays on. It is the default in 0.88, and the phone module is a Turbo Module. React is the 19.x the template installs. |
| `apps/desktop` | **Tauri 2**. The window is a webview. The shell crate is `apps/desktop/src-tauri` and is a Cargo workspace member. |
| `apps/web` | Its own browser UI. **Judgment:** Vite, and the DOM app loads the wasm build of `oni-map-core`. |
| Rust crates | `rustfmt` and `clippy -- -D warnings` on `oni-map-core` and `oni-map-ffi`. |
| All TypeScript | Prettier at the repo root, with `eslint-config-prettier`, so Prettier owns layout. |
| `apps/mobile` lint | `@react-native/eslint-config`, the config the Community CLI writes. |
| The other TypeScript | `typescript-eslint` from the root config. |

`packages/domain` and `packages/ports` do not depend on React, a filesystem package, or a native module. Their `package.json` dependencies make that checkable: domain depends on `@oni-me/ports` and nothing else. **Judgment:** domain tests run under Vitest. The coordinate builder does not need a phone. `apps/mobile` keeps the Jest runner the React Native template ships.

## Who depends on whom

Use-cases depend on ports. Apps depend on domain and implement the ports. The generator crate depends on oniworldgen-rs. Screens depend on view-models.

```
screens (per app) → view-models and use-cases → ports ← adapters (per app)
                                                      ↘
                         adapters → oni-map-core → oniworldgen-rs
```

That is dependency inversion. A use-case asks a `WorldGen` or a `SeedStore` to do the work. It does not import React Native, Tauri, wasm-bindgen, or a file path. Each package has one reason to change:

| Package | Changes when |
| --- | --- |
| `packages/ports` | The operations an app must provide change. |
| `packages/domain` | The rules change: how a coordinate is built, how a save is named, what a screen is given to draw. |
| `crates/oni-map-core` | Generation changes. |
| `crates/oni-map-ffi` | The phone calling convention changes. |
| One app's screens | That platform's layout changes. |
| One app's adapters | That platform's files or its link to the core change. |

Screens are function components. They render view-models. They do not parse generator JSON, and they do not import another app's components. React Native screens and browser screens are separate trees. The desktop webview is a third tree.

There is no Redux, Zustand, or similar store. **Judgment:** each screen holds the view-model the use-case returned. The saved list is that view-model, not a second database.

## Ports

`packages/ports` is the two interfaces. These are ours. Upstream has no TypeScript API we import. The `oniworldgen` npm package is not a dependency.

```ts
export interface WorldGen {
  version(): Promise<string>
  generate(coordinate: string, acceptRewritten: boolean): Promise<string>
  clusters(): Promise<string>
}

export interface SeedStore {
  list(): Promise<string>
  load(id: string): Promise<string | null>
  save(id: string, document: string): Promise<void>
  delete(id: string): Promise<void>
}
```

`WorldGen.generate` and `clusters` return the JSON text the Rust core produced. `SeedStore` reads and writes the saved-seed document the use-case already built. Adapters move strings. They do not interpret a map.

A refused coordinate rejects `generate` with the generator's error text. A world the game itself cannot generate resolves as a JSON document whose `failure` field is set. That split is already implemented in `wasm/src/lib.rs`.

## Domain

`packages/domain` holds the entities, the view-models, and the use-cases. No React, no filesystem, no native module.

The map entity is a TypeScript copy of the interfaces in `npm/index.d.ts`: `MapData`, `WorldMapData`, `GeyserSpawn`, `GenerateOptions`. Those describe the JSON. The copy lives here so the apps do not depend on the npm package.

### Use-cases

- **Build a coordinate.** The generator accepts one string, `PREFIX-SEED-SETTINGS-STORY-MIXING`. `0` in the last three fields means defaults. The use-case turns the player's choices into that string, or passes a pasted coordinate through after trimming.
- **Generate.** Calls `WorldGen.generate`, parses the JSON once into `MapData`, and returns a map view-model. This is the only TypeScript that parses generator JSON.
- **List, save, open, delete.** The list the player sees is built here. The use-case decides the id, the sort, and when a new generate replaces an old row. `SeedStore` only persists.

The cluster list comes from `WorldGen.clusters()`, which is JSON our core builds from the embedded data:

- `DataSource.clusters` is keyed by coordinate prefix (`SNDST-A`, `SNDST-C`, `V-SNDST-C`, `AQU-C`, and the rest).
- `DataSource.cluster_menu` is keyed the same way. Each entry has `category`, `menu_order`, `skip`, and `name`.
- `category` is one of `Vanilla`, `SpacedOutVanillaStyle`, `SpacedOutStyle`, `Special`. Those four strings are the loader's own list in `data_source.rs`.
- `name` is a game string key such as `STRINGS.CLUSTER_NAMES.SANDSTONE_START_CLUSTER.NAME`. The English words live in the game assembly, which the snapshot does not contain.

**Judgment.** The three mode buttons filter that list inside the build-coordinate use-case:

| Button | `category` values |
| --- | --- |
| Classic | `Vanilla` |
| Spaced Out! | `SpacedOutStyle` and `SpacedOutVanillaStyle` |
| The Lab | `Special` |

Hide any cluster whose `skip` is set (`EditorOnly` and `Always` are already folded into `ClusterYaml.skip` by the loader). Sort by `menu_order`. The English label is a small table in domain, prefix to name. A prefix missing from that table is shown as the prefix itself. If `Special` contains more than The Lab, each non-skipped cluster is its own row. The use-case does not hardcode a prefix for The Lab.

DLC toggles filter the same list with `required_dlc_ids` and `forbidden_dlc_ids`. The ids in `dlc.rs` are:

| Id | What the loader calls it |
| --- | --- |
| `EXPANSION1_ID` | Spaced Out. This is the mode button, not a fifth toggle. |
| `DLC2_ID` | Frosty Planet (`dlc/dlc2`) |
| `DLC3_ID` | Bionic Booster. Its worldgen tree is `mixing.yaml` only, so the toggle adds no cluster. |
| `DLC4_ID` | Prehistoric Planet |
| `DLC5_ID` | Aquatic Planet |

A cluster that requires a pack stays hidden until that pack is on. A cluster that forbids a pack stays hidden while that pack is on. Classic therefore shows base-game prefixes such as `SNDST-A`. Spaced Out shows prefixes such as `SNDST-C` and the classic-style `V-SNDST-C`. Frosty Planet's base cluster needs `DLC2_ID` and forbids Spaced Out; its Spaced Out cluster needs both.

The seed field is a number. The use-case sends `PREFIX-SEED-0-0-0`. When `fixed_coordinate` is not `-1`, the view-model shows that number and does not edit, and generation is called with `acceptRewritten: true`. That flag is the real `GenerateOptions.acceptRewritten`: it asks the generator for the coordinate the game substitutes on a fixed-seed cluster.

A pasted coordinate is sent as typed. There is no mixing, story, or settings editor. A pasted code that uses Bionic, Prehistoric, or Aquatic mixing is inferred by the generator (`ActiveDlc::infer`).

**Judgment.** Classic mode does not offer `SNDST-A` under Spaced Out. `wasm/src/lib.rs` calls `compact::run` with `None` for the active DLC set, and `dlc.rs` documents `SNDST-A` as the cluster where that inference differs from the same prefix played with Spaced Out installed. Keeping each prefix inside the mode that matches its category means the existing `generate` function is the right call. The core does not add a DLC argument that function does not have.

### View-models

The use-cases return plain data. A seed-entry view-model carries the modes, the DLC toggles, the filtered clusters, the seed text, and any error string. A saved-seed view-model carries the id, the coordinate, the generator version, and when it was saved. A map view-model carries one `MapData`, which asteroid is selected (the one with `is_starting: true` at first), and the version string. When `failure` is set, the view-model carries `failure.stage` and `failure.message`, and the screen does not draw an empty map as a success.

Screens map those fields onto controls. They do not recompute the coordinate, the filter, or the save id.

## The generator

`crates/oni-map-core` is the only code that generates a map. Desktop calls it in-process. The web app compiles this same crate to wasm. The phone calls it through `crates/oni-map-ffi`.

Upstream, confirmed on commit `22ef0db`, ships no phone binding: no UniFFI, no JNI, no Swift, and no C header. The crates we wrap are:

- `rust-worldgen`, library name `oni_worldgen`. A normal Rust rlib. The `worldgen` CLI reads an installed copy of the game at run time.
- `oniworldgen-wasm`, library name `oniworldgen_wasm`. Its `generate`, `version`, `Engine::from_snapshot`, and `document` functions are ordinary Rust and compile for a phone, a desktop, and wasm. The `wasm_bindgen` exports in `wasm/src/wasm.rs` are compiled only for `wasm32`. We do not ship that npm package.
- `worldgen-snapshot`, which writes the pre-parsed game data.

`oni-map-core` calls those plain-Rust functions. `generate` is called with `Entities::Map`, `ambient_oil: true`, and the `acceptRewritten` flag the use-case passed. `"map"` is the real `GenerateOptions.entities` value: points of interest, `OilWell`, and `UnderwaterVent`. Geysers still arrive in `geysers`. `"all"` would also list every template building, which these maps do not draw. That choice is a judgment.

`version` returns `oniworldgen_wasm::version()` (`"744825+2.1.0"` today). `clusters` walks `Engine.ds.clusters` and `Engine.ds.cluster_menu`. Upstream has no cluster export. Each item we add is the prefix, `category`, `menuOrder`, the `STRINGS` name key, `requiredDlcIds`, `forbiddenDlcIds`, `fixedCoordinate`, and `skip`.

### Snapshot

A phone, a desktop install, and a browser have no `StreamingAssets` directory, so the CLI's `--assets` flag is not the runtime path. The wasm build of upstream already embeds data: `scripts/build-npm.sh` runs `worldgen-snapshot` against a local install of build 744825, then `wasm/src/wasm.rs` embeds that file with `include_bytes!` of `ONIWORLDGEN_SNAPSHOT`. `oni-map-core` does the same thing, and it is the only crate that embeds the file.

```sh
cargo run --release -p worldgen-snapshot -- \
  --assets "$ONI_STREAMING_ASSETS" \
  --output worldgen-snapshot.bin \
  --game-build 744825
```

`$ONI_STREAMING_ASSETS` is `OxygenNotIncluded_Data/StreamingAssets`. The DLC folders under `dlc/` have to be present for those packs to generate. The file starts with the magic `ONIS` (`snapshot.rs`). It is Klei's data. `npm/NOTICE` says it is not covered by the AGPL. It is gitignored. CI receives it as a build input. It is never committed. `Engine::from_snapshot` loads it once.

### Clipper

Polygon clipping on a non-wasm build uses the C++ crate `clipper-sys` 0.8.0. `clipping.rs` switches to the in-tree Rust port when the target is `wasm32` or the `rust-clipper` feature is on. The feature does not remove the dependency: in `rust-worldgen/Cargo.toml`, `clipper-sys` is a normal dependency of every non-wasm target, so Cargo still compiles the C++.

**Judgment.** Native builds of `oni-map-core` (desktop and the phone library) turn `rust-clipper` on, and a one-line patch against the pinned upstream makes `clipper-sys` optional so the feature actually drops the C++. The patch is a patch file, so a later upstream bump is obvious. The wasm build already takes the Rust port because its target is `wasm32`. With the patch, the phone and desktop binaries are Rust only.

### Three ways into the same crate

**Desktop.** `apps/desktop/src-tauri` depends on `oni-map-core` and calls it in-process. A Tauri command runs `generate` and returns the JSON string. The webview does not compile its own copy of the generator.

**Web.** `wasm-pack` builds `oni-map-core` for `wasm32-unknown-unknown`. **Judgment:** `wasm-pack` rather than `scripts/build-npm.sh`, because we are not publishing the npm package. The web `WorldGen` adapter loads that module and returns the same JSON string. The page does not fetch a map from a server.

**Phone.** `crates/oni-map-ffi` is `staticlib` and `cdylib`. `cbindgen` writes the header from the C functions so the header cannot drift. The functions are ours:

- `oni_version` returns `oni-map-core`'s version string.
- `oni_generate` takes the coordinate and the `acceptRewritten` flag, calls the core, and returns the JSON string. A refused coordinate returns the error text with a status the Turbo Module turns into a rejected promise.
- `oni_clusters` returns the cluster JSON.
- `oni_string_free` releases a string the library allocated.

iOS links the static library from `cargo build --release --target aarch64-apple-ios` and `aarch64-apple-ios-sim`, feature `rust-clipper`. Swift calls the C functions. Android uses [`cargo-ndk`](https://github.com/bbqsrc/cargo-ndk) to build the `cdylib` for `arm64-v8a` and `x86_64`. A short JNI layer in `apps/mobile`, which we write, loads that library. Kotlin is the Turbo Module. Both builds set `ONIWORLDGEN_SNAPSHOT` for the core crate.

The Turbo Module is named `OniWorldgen`. Codegen generates the native glue from a TypeScript spec in `apps/mobile`. Two TypeScript adapters sit on that module and implement the ports: one is `WorldGen`, one is `SeedStore`. The use-cases never see the module.

### Threading

`generate` is synchronous. It builds a whole cluster. It does not run on a UI thread, and it does not run as a synchronous call on a JavaScript thread.

`Engine` holds an `Rc<DataSource>`. `Rc` is not `Send`, and the Clipper port keeps scratch buffers in `thread_local`. On native targets the core starts one `std::thread` and keeps the `Engine` there. Desktop commands and `oni_generate` post the coordinate to that thread and wait. The `Engine` never leaves its thread. One generation runs at a time.

On the phone, the Turbo Module's promise calls JNI or the C function from a background queue. Android uses a background dispatcher. iOS leaves the main queue. The UI thread and the JavaScript thread only observe the promise. `version()` formats two constants and may run inline.

The wasm build has no `std::thread`. **Judgment:** `apps/web` loads the module inside a Web Worker and calls the synchronous export there. The worker is the web `WorldGen` adapter. The page thread stays free. Upstream's own notes say `generate` is synchronous and belongs off the page thread.

The first call decodes the snapshot (`Engine::from_snapshot`) before the first coordinate. The first Generate pays for that. Later ones do not.

### Licence, as a distribution choice

`oniworldgen-rs` is AGPL-3.0-only, and the README says that covers the npm package too. Linking or compiling it into a shipped app is a distribution of that code. All three apps and both crates are AGPL-3.0-only, and the source ships with the binaries. The embedded worldgen data stays out of the repository. The in-app credit follows `npm/NOTICE`: the data is Klei's, and the apps are not affiliated with or endorsed by Klei. This is the engineering consequence of the licence file. It is not a legal opinion.

## Screens

Each app has its own screens. They render the view-models and call the use-cases. A shared React component library across React Native and the browser is out of the plan.

Two screens per app is a judgment. One is the seed screen (modes, DLC toggles, cluster, seed, pasted coordinate, and the saved list). The other is the map. A separate starmap screen would only repeat the map screen. The starmap is a view on the map screen, fed by different fields of the same view-model.

`apps/mobile` switches screens with `@react-navigation/native` and `@react-navigation/native-stack`, plus the `react-native-screens` and `react-native-safe-area-context` releases those packages require for React Native 0.88. Re-check that peer range when the app is created. The root view is Gesture Handler's `GestureHandlerRootView`.

**Judgment.** The desktop frontend and `apps/web` each use React Router. They do not import each other's route trees.

Every map screen shows the generator version and a footer line: fan-made, not by Klei, generated with oniworldgen-rs.

### Drawing the map

The map is biome polygons, not a geographic map. `react-native-maps` and Mapbox do not apply. The view-model keeps game-space coordinates, and **y grows upward**. Each screen flips y while drawing, because SVG y grows downward.

**Phone.** Draw with **`react-native-svg` 15** (`Svg`, `Polygon`, and a marker shape). 15.16.0 is the version a current React Native 0.88 starter resolved; confirm the 15.x release at install time. One polygon per `biome_cells` entry. `poly` is a flat list of x, y numbers. Colour by `zone_type` with a small palette we define. Flat colour, no game textures.

Pan and pinch use **`react-native-gesture-handler` 3.5.x**. Their compatibility table lists 3.5.x for React Native 0.88, and lists 3.3.x as unsupported there. Pinch and pan run together. **Judgment:** drive them with **`react-native-reanimated` 4.9.x** and **`react-native-worklets` 0.15.x**. Those are the pair Reanimated's table lists for 0.88, and Gesture Handler's own docs name Reanimated as the way to keep the gesture on the UI thread. Scale and translation live in shared values and become a transform on the SVG. The React tree does not re-render on each touch.

**`@shopify/react-native-skia` stays out of the first phone build.** Add it only if a release build of the starting asteroid drops frames. Terra's polygon document is on the order of the 15 KB world-page payload, which SVG can draw. Measure before switching.

**Desktop and web.** Each app's map screen draws the same view-model with the browser's SVG. Pan and pinch are that screen's own pointer handlers. They do not import `react-native-svg` or Reanimated.

On every app, geysers are markers at `x`, `y`. The card shows `type` and the five numbers the document already has: `scaled_rate`, `scaled_iter_len`, `scaled_iter_pct`, `scaled_year_len`, `scaled_year_pct`. This plan does not invent a conversion from those fields into in-game cycles. Points of interest are markers for the `buildings` and `other_entities` the `"map"` filter kept. Traits are the `world_traits` strings, shown as text. Ambient `OilWell` positions are approximate; the crate says the count is rarely off by one. The card says so.

The starmap uses the same drawing surface. Spaced Out uses `starmap` (`q`, `r` per asteroid) and `starmap_pois`. The base game uses `vanilla_starmap` (`type`, `distance`), which is an empty list on Spaced Out. One asteroid's polygons are mounted at a time.

## Saved seeds

The list logic is the domain use-cases. Persistence is the `SeedStore` adapter in each app. Opening a save reads the stored document and hands the view-model to the map screen. No network.

The stored document is the `MapData` summary from `generate`: worlds, biome polygons, geysers, the `"map"` entities, traits, and the starmap. It is not the CLI's full cell-grid JSON, and it is not the CLI `--summary` file. Those are different documents, and the full grid is far too big to keep for a map we do not draw cell by cell.

`MapData` has no field for the generator version. **Judgment:** the use-case writes a thin envelope, and every adapter stores that envelope unchanged:

- `generatorVersion`, the string from `version()`.
- `savedAt`, an ISO timestamp.
- `map`, the `MapData` object.

The id is the coordinate plus that version, chosen by the save use-case. A later update that bumps the generator keeps the old file readable. The map screen shows the version the file was generated with. Generating the same coordinate again on the same generator version uses the same id, and the adapter replaces that record. Deleting removes that id.

Adapters:

| App | Where the envelope goes |
| --- | --- |
| `apps/mobile` | The app's private documents directory (`FileManager` on iOS, `context.filesDir` on Android), written by the Turbo Module, with an `index.json` of id, coordinate, version, and `savedAt`. No SQLite and no MMKV. **Judgment:** nothing is queried, each payload is tens of kilobytes, and `react-native-mmkv` 4.3.2's notes stop at React Native 0.87. |
| `apps/desktop` | The same envelope as a file in the app data directory, through Tauri's file plugin. |
| `apps/web` | **Judgment:** IndexedDB in the origin, one record per id. The browser stays the store. There is no account server. |

## Left out

Locked, so the build does not grow them back.

- Ads, a paid build, and in-app purchase.
- Search across seeds, a trait finder, a remix or mixing editor, accounts, Steam login, a leaderboard, and any server.
- React Native for Windows and macOS. The desktop app is Tauri.
- One React tree shared by the phone and the browser, or by the desktop webview and the website.
- The `oniworldgen` npm package, and a WebView of someone else's map site. The web app compiles `oni-map-core`.
- UniFFI. It is not in the upstream repository, and a JSON string across a C boundary does not need it.
- A second generator beside `oni-map-core`.
- Settle simulation (`worldgen-settle`, `simcore`), ambient critters, and ambient plants. Oil wells stay, with the approximation the generator already documents.
- Per-cell element, temperature, and disease views. Game-texture renders and Klei sprites.
- Mapbox, `react-native-maps`, and Skia in the first build.
- A committed copy of the game data.
