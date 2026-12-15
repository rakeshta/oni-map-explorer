# oni-map-explorer

Offline Oxygen Not Included map explorer. One repository, three apps, one generator. The spec is [docs/app-architecture.md](docs/app-architecture.md). Product scope is [docs/project-context.md](docs/project-context.md).

## Layout

```
apps/mobile/            bare React Native 0.88.1 (new architecture on)
apps/desktop/           Tauri 2; the shell crate is apps/desktop/src-tauri
apps/web/               Vite; loads the wasm build of oni-map-core
packages/ports/         @oni-me/ports — WorldGen and SeedStore
packages/domain/        @oni-me/domain — entities, view-models, use-cases
crates/oni-map-core/    the only generate implementation
crates/oni-map-ffi/     phone C ABI; calls oni-map-core
crates/oniworldgen-rs/  submodule, pinned at 22ef0db
```

Screens call use-cases. Use-cases call ports. Each app supplies the adapters. Adapters move strings and do not parse a map.

## Rules that hold for every change

- `@oni-me/domain` depends on `@oni-me/ports` and nothing else. No React, filesystem, or native module.
- `crates/oni-map-core` is the only generator. Desktop, wasm, and `oni-map-ffi` call it. There is no second generator and no `oniworldgen` npm dependency.
- `crates/oniworldgen-rs` stays at `22ef0db`. A change to upstream is a patch file in this repo.
- The worldgen snapshot is Klei's data. It is gitignored. `oni-map-core` is the only crate that embeds it. Never commit it.
- The apps and both crates are AGPL-3.0-only. No ads, in-app purchase, search, trait finder, accounts, or server.
- React Native stays on 0.88.1. TypeScript stays on 6.0.3. Prettier at the repo root owns layout. `apps/mobile` keeps the React Native ESLint config; everything else uses the root config.
- The three screen trees stay separate. Mobile does not import the web or desktop UI, and those apps do not import each other or `react-native-svg`.

## Commands

```
pnpm typecheck
pnpm test
pnpm lint
pnpm --filter @oni-me/web dev
pnpm --filter @oni-me/desktop tauri dev
pnpm --filter @oni-me/mobile start
cargo test --workspace
cargo lint
```

Domain tests are Vitest. Mobile tests are Jest. A stop hook runs the checks that match the diff.
