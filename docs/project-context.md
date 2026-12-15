# @oni-me

`me` is map-explorer. The npm scope is `@oni-me`.

Decided 6 December 2026 (Melbourne).

## In scope

A self-contained React Native app that only does the map explorer:

- Pick a config: Classic, Spaced Out!, The Lab, and the DLC packs, which together choose the cluster and build the coordinate.
- Enter a seed and generate a zoomable, pannable map on the device (biomes, geysers, points of interest, traits, and the starmap for a cluster).
- Save multiple seeds on the phone and open them again offline.

## Out of scope

Search across seeds, World Trait Finder, accounts, Steam login, leaderboard, AI search, and the site's servers.

## How it stays offline

Generation uses oniworldgen-rs on the device (game build 744825). Saved seeds are the generated map JSON in local storage. No server.

## Constraints

The generator is AGPL-3.0 and embeds Klei worldgen data. Maps match build 744825 until an app update ships a newer generator. A paid or ad-supported build needs a human decision against Klei's player-creation rules.
