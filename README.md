# oni-map-explorer

Offline Oxygen Not Included map explorer. One repository, three apps, one generator. The product rules are in [docs/project-context.md](docs/project-context.md). The layout and the dependency rules are in [docs/app-architecture.md](docs/app-architecture.md).

All three apps and both crates are [AGPL-3.0-only](LICENSE).

## Layout

```
apps/mobile/           bare React Native (iOS and Android)
apps/desktop/          Tauri 2 (Windows, macOS, Linux)
apps/web/              browser UI; the generator is compiled to wasm
packages/ports/        @oni-me/ports — WorldGen and SeedStore
packages/domain/       @oni-me/domain — entities, view-models, use-cases
crates/oni-map-core/   the only generate implementation
crates/oni-map-ffi/    phone C ABI; calls oni-map-core
crates/oniworldgen-rs/ upstream, pinned at 22ef0db
```

JavaScript packages use pnpm. `@oni-me/domain` depends on `@oni-me/ports` and nothing else.

The worldgen snapshot is Klei's data. It is gitignored. CI receives it as a build input. `oni-map-core` is the only crate that will embed it.

## Develop

Install dependencies from the repository root with `pnpm install`. Rust stable (with rustfmt and clippy) is required for the crates and the desktop shell.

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

`apps/mobile` keeps the React Native ESLint config. Every other TypeScript package is linted from the root. Prettier at the root owns layout.
