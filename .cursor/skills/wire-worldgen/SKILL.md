---
name: wire-worldgen
description: >-
  Links oni-map-core to the pinned oniworldgen-rs submodule for desktop, wasm,
  and the phone C ABI. Use when implementing generate, clusters, the snapshot
  embed, the rust-clipper patch, wasm-pack, cbindgen, or the OniWorldgen
  Turbo Module.
---

# Wire worldgen

`crates/oni-map-core` is the only generate implementation. Read the generator section of [docs/app-architecture.md](../../../docs/app-architecture.md) before editing.

## Upstream

The submodule `crates/oniworldgen-rs` stays at `22ef0db`. Record an upstream change as a patch file in this repo. Do not commit edits inside the submodule.

Call the plain Rust functions from `oniworldgen-wasm` (`generate`, `version`, `Engine::from_snapshot`). Do not ship the `wasm_bindgen` npm package. `version()` returns `oniworldgen_wasm::version()` once that crate is linked, and stays `"unlinked"` until then.

## Snapshot and clipper

Embed the snapshot only in `oni-map-core`, using `ONIWORLDGEN_SNAPSHOT`. The file is gitignored. Native builds enable `rust-clipper`. The patch makes `clipper-sys` optional so the feature drops the C++. The wasm build takes the Rust port because the target is `wasm32`.

`generate` is called with `Entities::Map`, `ambient_oil: true`, and the `acceptRewritten` flag from the use-case. On native targets, keep the `Engine` on one `std::thread` and post work to it. One generation at a time.

## Three callers

- **Desktop.** `apps/desktop/src-tauri` depends on `oni-map-core` and returns the JSON string from a Tauri command.
- **Web.** `wasm-pack` builds `oni-map-core` for `wasm32-unknown-unknown`. The web `WorldGen` adapter loads that module inside a Web Worker.
- **Phone.** `cbindgen` writes the header for `oni_version`, `oni_generate`, `oni_clusters`, and `oni_string_free`. The Turbo Module is `OniWorldgen`. The promise is resolved off the JavaScript thread.

## Check

```bash
cargo test --workspace
cargo lint
```
