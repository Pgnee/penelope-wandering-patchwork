# Changelog

All notable changes to VGD Skills will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [Unreleased]

## [1.3.0] - 2026-04-02

### Added

- **retro-diffusion** — Retro Diffusion pixel-art image generation, img2img edits, spritesheets, and animation workflows (walk cycles, turnarounds, idles, attacks) via the Retro Diffusion API

### Changed

- Moved `elevenlabs-tts` into its own **Audio & Music** category in README, separating it from Assets & Pipeline

## [1.2.0] - 2026-03-26

### Added

- **fal-ai-image** — fal.ai text-to-image and image-edit generation with queue-based workflows, model presets (Grok, Nano Banana, GPT Image), and cost-aware experiment tracking
- **fal-ai-video** — fal.ai image-to-video generation with queue-based inference, model presets (Seedance, Kling, Hailuo, Veo), and multi-model experiment workflows

### Changed

- Grouped skills in README by category: Game Engines & Frameworks, Image & Video Generation, Assets & Pipeline, Testing & Tooling

## [1.1.1] - 2026-03-20

### Added

- Added the Codex-compatible `playwright-testing` skill files under `.agents/skills/playwright-testing/`.
- Added the Claude Code-compatible `elevenlabs-tts` skill files under `.claude/skills/elevenlabs-tts/`.

## [1.1.0] - 2026-03-20

### Changed

- Updated `README.md` to remove the Claude Code vs Codex comparison table and replace it with a simple list of all skills.

## [1.0.0] - 2026-03-19

### Added

- **aseprite-inference** — Parse and infer metadata from Aseprite (.ase/.aseprite) files
- **elevenlabs-tts** — ElevenLabs text-to-speech integration for Node/Python/web apps
- **gamedev-assets** — Asset pipeline utilities: manifest validation, sprite sheet probing, PNG dimension reporting, tilemap debugging
- **gpt-image-1-5** — OpenAI gpt-image-1.5 image generation, prompt design, and transparent-background assets
- **love2d-gamedev** — Complete Love2D game development from prototype to iOS deployment
- **phaser-gamedev** — Phaser 3 game development: scenes, sprites, physics, tilemaps, animations
- **playwright-testing** — Frontend testing across unit/integration/E2E/visual/a11y with Playwright MCP
- **skill-creator-plus** — Philosophy-first skill creation and improvement framework
- **sora-2** — OpenAI Sora 2 video generation, prompt design, and API job handling
- **threejs-builder** — Three.js web apps with modern ES module patterns and GLTF/GLB loading
- **threejs-capacitor-ios** — Three.js apps shipped to iOS via Capacitor with Vite and SPM
