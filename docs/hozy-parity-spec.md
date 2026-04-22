# Hozy Parity Spec

This document locks the target look for the bedroom migration so future generated
assets are judged against the same bar.

## Visual pillars

1. Curated cozy realism
   Use believable furniture proportions, readable material response, and domestic
   object scale, but keep the final image softened and inviting rather than
   hyper-photoreal or noisy.

2. Strong silhouette clarity
   Every hero furniture piece must read from the game camera in a single glance.
   Avoid giant slabs, thin placeholder planes, and ambiguous blocky profiles.

3. Tactile materials
   Wood, painted trim, fabric, glass, ceramic, and metal must each have distinct
   roughness, highlight shape, and edge behavior. The room should feel touchable,
   not uniformly matte.

4. Curated prop density
   Rooms should feel lived in, but not cluttered by random filler. Use one or two
   hero pieces per zone, then support them with a small cluster of complementary
   props.

5. Warm practical lighting
   The room should be driven by daylight plus warm practicals. Lamps, candles,
   window shafts, and emissive accents should visibly change the mood of nearby
   surfaces.

6. Room identity over generic furniture kits
   The bedroom should feel authored for Penelope specifically: soft princess
   comfort, warm woods, plush fabrics, and storybook detail, not a generic
   decorator catalog.

7. Plush realism for stuffies
   Stuffies should keep their cute silhouettes, but they need richer plush/felt
   response, cleaner seams, better eye construction, and more believable volume.

## Material targets

- Wood: rounded edges, visible grain direction, clear distinction between stained
  dark wood, painted cream trim, and lighter honey-toned planks.
- Fabric: plush bedding, canopy drapes, cushions, and stuffies need sheen/fuzz and
  soft highlight rolloff instead of flat color blocks.
- Glass: windows and mirrors should feel thin, reflective, and slightly imperfect,
  never like opaque blue cards.
- Metals: knobs, rods, and lamp details should use restrained specular highlights,
  not chrome-like mirror reflections everywhere.
- Painted surfaces: wallpaper, wainscoting, and the door should have slightly
  softened finish variation, not dead-flat albedo.

## Composition targets

- Keep clear zones: desk nook, reading/storage wall, bed nook, dresser/vanity
  corner, window corner.
- Preserve negative space around Penelope and the central rug.
- Favor asymmetry with balance: one larger anchor on the right, one structured
  vertical anchor on the back wall, smaller decor clusters elsewhere.

## Asset quality rules

- No visible placeholder primitives in the shipped view.
- No object may read as a giant slab when intended to be furniture detail.
- Every movable furniture piece must have a front, side, top, and base read.
- Every floor object must visibly meet the floor; every wall piece must visibly
  meet the wall.
- Hero assets should be authored in Blender and exported as GLB with PBR-ready
  materials.

## Current migration priorities

1. Replace procedural room shell with authored geometry that preserves current
   gameplay layout.
2. Replace all `FURNITURE` pieces with authored GLBs.
3. Replace room props and decor meshes with authored GLBs or materially upgraded
   procedural substitutes where appropriate.
4. Rebuild all six stuffies to match the same quality bar.

## Source notes

This spec is grounded in observations from the Hozy Steam store page and review
coverage describing:

- softened realism
- strong material readability
- curated furniture sets
- warm, interactive domestic lighting
- tactile restoration contrast between worn and renewed rooms

Primary sources reviewed:

- https://store.steampowered.com/app/3326230/Hozy/
- https://www.polygon.com/hozy-game-review-pc/
- https://theindiebrew.com.au/is-hozy-the-perfect-cozy-game-full-review/
- https://www.pcgamesn.com/hozy/spotlight
- https://questdaily.com.au/game-previews/preview-hozy-one-dusty-attic-away-from-inner-peace-pc/
