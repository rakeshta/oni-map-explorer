---
name: add-use-case
description: >-
  Adds a domain use-case across ports, Vitest, and the app adapters. Use when
  implementing or changing a use-case, the coordinate builder, saving a seed,
  or the WorldGen and SeedStore flow.
---

# Add a use-case

## Order

1. Change `@oni-me/ports` only when the operation set changes. Methods stay string in, string out.
2. Implement the use-case in `@oni-me/domain`. Import `@oni-me/ports` only.
3. Parse generator JSON in the use-case. Return a view-model. Screens and adapters do not parse it.
4. Add a Vitest next to the use-case. Pass an object that implements `WorldGen` or `SeedStore`.
5. Stop before screens if `pnpm --filter @oni-me/domain test` is failing.
6. Add an adapter in each app that already has one. The adapter moves strings. It does not interpret a map.

## Check

```bash
pnpm --filter @oni-me/ports --filter @oni-me/domain typecheck
pnpm --filter @oni-me/domain test
```

The coordinate builder accepts `PREFIX-SEED-SETTINGS-STORY-MIXING`. `0` in the last three fields means defaults. A pasted coordinate is trimmed and sent as typed. Read [docs/app-architecture.md](../../../docs/app-architecture.md) before changing how a coordinate, a save id, or a view-model is built.
