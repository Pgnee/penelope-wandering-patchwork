# Hozy Review Session Checklist

Use this checklist before accepting any visual or runtime conclusion.

## 1. Session Setup

- Confirm local server URL:
  - `http://127.0.0.1:8001/index.html`
- Confirm Hozy review URL:
  - `http://127.0.0.1:8001/index.html?hozy=1&hozyShell=1&assetRev=<rev>`
- If asset-bearing files changed, use either:
  - a hard refresh, or
  - a private window, or
  - a new `assetRev`

## 2. Review-State Confirmation

- Confirm the in-game review banner is visible.
- Confirm it shows:
  - `assetRev`
  - `layout`
  - `hozy`
  - `shell`
  - `reviewReset`
- Confirm console state via `window.__PENELOPE_REVIEW_STATE__`

## 3. Hard Reset Path

Use this URL when layout or decor state may be stale:

- `http://127.0.0.1:8001/index.html?hozy=1&hozyShell=1&assetRev=<rev>&reviewReset=1`

Expected behavior:

- room layout state is cleared
- legacy furniture/decor position keys are cleared
- current `ROOM_LAYOUT_VERSION` becomes the only saved layout schema after reload

## 4. Acceptance Rules

- Local browser is authoritative.
- Sandbox/browser screenshots are supporting evidence only.
- No art-direction conclusion is accepted unless the active `assetRev` is confirmed.
- If local browser and sandbox differ, classify the issue as environment divergence first.

## 5. Finding Taxonomy

- `blocker`
  - stale assets
  - wrong materials
  - floating attachments
  - broken layout migration
  - runtime path loading the wrong asset set
- `major`
  - hero asset silhouette failure
  - wall artifacts
  - rug/furniture not at review bar
  - UI materially obstructing playfield
- `polish`
  - secondary composition imbalance
  - minor decor refinement
  - localized lighting tuning after core correctness is fixed

## 6. Required Review Passes

- runtime correctness
- asset/material correctness
- playfield readability
- browser reload freshness
- only after the above: lighting judgment
