# Hozy 5090 Production Workflow

This is the canonical asset workflow for Penelope when targeting Hozy-level
quality. The goal is to use the RTX 5090 for throughput and lookdev iteration,
not to justify low-quality placeholder meshes.

## Core rule

Do not treat primitive-generated Blender scripts as final furniture or final
stuffies. They are blockout or alignment helpers only.

Final assets must come from authored Blender collections with:

- intentional silhouette design
- bevel hierarchy and soft edge control
- UVs
- baked or authored PBR textures
- in-engine validation at the actual game camera

## Asset classes

### Hero

Examples:

- bed
- dresser / vanity
- bookshelf
- primary stuffies
- chandelier

Targets:

- high-poly or sculpt source
- low/mid-poly game mesh
- baked normal + AO + roughness variation
- 4K textures by default
- 8K only if the asset genuinely fills frame or will be reused across shots

### Mid

Examples:

- desk
- chair
- nightstand
- room decor anchors

Targets:

- authored mesh, still non-primitive in silhouette
- baked normals where needed
- 2K to 4K textures

### Background

Examples:

- small shelf props
- minor tabletop accents
- distant clutter

Targets:

- simplified authored mesh
- 1K to 2K textures
- no unnecessary micro-detail

## 5090-first workflow

### 1. Blockout for scale only

- Use simple blockouts to lock camera-facing proportions.
- Review from the actual Three.js camera before refinement.
- Once approved, move immediately to authored geometry.

### 2. High-poly / refined modeling

- Use Blender for:
  - subd modeling
  - bevel control
  - sculpt pass where silhouette needs soft deformation
  - cloth-like shaping for drapes, bedding, plush compression
- This is where the 5090 matters: fast viewport feedback with dense meshes and
  faster Cycles truth checks.

### 3. Retopo and UVs

- Create a clean export mesh with intentional hard/soft edge strategy.
- Maintain texel density by asset class.
- Avoid wasting 5090 headroom on sloppy UVs and oversized texture sets.

### 4. Baking

- Bake on GPU with Cycles / OptiX where possible.
- Required maps for hero assets:
  - normal
  - AO
  - roughness variation
  - optional curvature / thickness helpers
- Use padding margins suitable for mipmaps.

### 5. Material authoring

- Use authored PBR materials, not flat color + roughness only.
- Required reads:
  - wood grain direction
  - subtle painted trim variation
  - plush/fabric fuzz and sheen
  - controlled glass reflection/transmission
  - restrained metal response

### 6. Validation renders

- Every asset gets:
  - neutral turntable render
  - warm interior render
  - close-up material render
- Reject assets that still read as “boxes with bevels.”

### 7. Engine validation

- Load into Three.js through GLB loader.
- Check at the real game camera distance.
- Validate:
  - silhouette
  - floor contact
  - wall contact
  - roughness response
  - readability under practical lights and daylight shafts

## What the 5090 should be used for

- dense Blender viewport work
- Cycles lookdev truth checks
- faster bake iteration
- multiple turntable renders
- local texture/lookdev generation in ComfyUI when references or material ideas
  are needed

## What the 5090 should not be used for

- brute-forcing bad geometry
- rendering placeholder assets at higher sample counts
- 8K-by-default texture waste
- shipping primitive assembly meshes because they render quickly

## Current repo policy

- `tools/generate_hozy_bedroom.py` is a transitional blockout/export helper.
- `tools/generate_stuffies.py` is a transitional plush generator.
- Final production assets should be exported through
  `tools/export_hozy_collections.py` from authored Blender collections.

## Minimum acceptance bar

An asset is not ready if any of the following are true:

- it reads as a slab or simple primitive from the gameplay camera
- it relies on flat base color instead of material definition
- its silhouette is weaker than the nearest Hozy-style reference
- its shape quality only “works” because of lighting, bloom, or fog
