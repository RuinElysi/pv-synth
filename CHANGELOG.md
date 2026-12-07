# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned

- `v0.2` — correct the `pv` domain pack against public datasets; document LoRA mounting
- `v0.3` — automatic filtering (perceptual dedupe, blank-frame detection, CLIP scoring)
  and dataset export (COCO / YOLO)
- `v0.4` — gRPC backend

## [0.1.0] - 2026-12-06

First working release, verified against a real device
(iPad Pro M5 + Draw Things, HTTP API): cold start ≈ 18 s, warm ≈ 6.5 s per
512×512 image at 12 steps.

### Added

- `pv-synth doctor` — reachability probe with a troubleshooting checklist
- `pv-synth packs` — list available domain packs
- `pv-synth template` — export a ready-to-edit prompts CSV
- `pv-synth gen` — batch generation with an idempotent queue
- `BatchQueue` with checkpointing (`done.json`), per-task retries, and cooldown
- `DrawThingsClient` speaking the Automatic1111-compatible HTTP API
- Domain packs: `generic`, `pv` (hot spot, micro-crack, soiling, snail trail, delamination)
- Docs: iPad setup + real-world troubleshooting log, application scenarios, dataset pointers
- CI: ruff + pytest on Ubuntu/Windows, Python 3.10 and 3.12

### Fixed

- Unused import that failed `ruff check` (F401)
- `license` field now uses the PEP 639 SPDX string
- Checkpoint writes are atomic (`os.replace`), so a crash cannot corrupt progress
- A single failing task no longer aborts the whole batch
- HTTP / JSON / base64 failures now surface as readable `GenerationError` messages
- `gen` validates CSV columns and pings the device before queueing
- **`config.json` saved with a UTF-8 BOM is now accepted** — PowerShell's
  `Out-File -Encoding utf8` always writes a BOM, which used to make the very
  first run fail on Windows

### Verified

- `pv-synth gen` executed end-to-end against a live device: 1 image in 9.7 s
  (512×512, 12 steps, including the network round trip)
- CI green across Ubuntu/Windows × Python 3.10/3.12
- 28 tests: 5 prompt-pack, 7 queue, 10 HTTP client, 6 CLI config parsing

### Changed

- Dropped the unused `pillow` dependency

### Known limitations

- The `pv` pack is a **draft**: prompt wording has not been calibrated against a
  public dataset, so generated images are not yet validated as realistic
- Only `prompt`, `steps`, `width`, `height` are confirmed to work on the device;
  other payload keys follow the Automatic1111 convention and are unverified
- No automatic filtering yet: v0.1 generates images, it does not judge them
