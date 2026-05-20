# Hermes Modal Sandbox + Video Receipt — 2026-05-20

## Repository

- Upstream: `HELPMEEADICE/BANDORI-PET-REV`
- Fork: `TheMindExpansionNetwork/BANDORI-PET-REV`
- License detected from upstream: GPL-3.0
- Main app: PySide6 + Live2D/LuaJIT desktop pet; full GUI runtime requires external `models/` pack from the upstream README.

## Modal sandbox

Added: `modal/bandori_pet_modal_sandbox.py`

Result: pass

Modal run:

- https://modal.com/apps/m1ndb0t-2045/main/ap-4izuFKSc0Qtsfiuv9YOG5U

Checks performed remotely:

- `python -m compileall -q .` passed
- Support-module imports passed: `config_manager`, `model_manager`, `i18n_manager`, `relationship_memory`, `ai_event_bus`, `ai_status_server`
- Offscreen `QApplication` creation passed with `QT_QPA_PLATFORM=offscreen`
- `models_dir_exists=False` recorded as expected because the large external model pack is not vendored or mounted.

## Video artifact

Added: `scripts/build_bandori_gamer_room_video.py`

Generated artifact:

- `/opt/data/drops/bandori_pet_rev/bandori_pet_rev_gamer_room_multivoice_720p.mp4`
- Size: ~4.6 MB
- Duration: 36 seconds
- Video: H.264, 1280x720, 24 FPS
- Audio: AAC, 48 kHz stereo

Voice sources:

- Host: confirmed MindExpander Qwen3 voice, `TheMindExpansionNetwork/qwen3-tts-mindexpander-full-dataset-v2`
- Host Modal run: https://modal.com/apps/m1ndb0t-2045/main/ap-1KRfNhL11PXAe77tSVRWTd
- Side voices: Edge TTS `en-US-AriaNeural` and `en-US-ChristopherNeural`

Video QA:

- Decode smoke passed: `ffmpeg -v error -i ... -t 30 -f null -`
- Audio loudness: mean `-22.2 dB`, max `-4.6 dB`
- Midframe screenshot: `/opt/data/drops/bandori_pet_rev/midframe.jpg`
- Visual QA: readable neon gamer-room scene with monitor preview, multiple desktop-pet-style characters, camera-angle label, and dialogue overlay.

## Related voice-training receipt

The parallel DramaBox MindExpander LoRA pilot completed successfully:

- App: `dramabox-mindexpander-lora-train`
- Run ID: `20260520T023226Z`
- Modal run: https://modal.com/apps/m1ndb0t-2045/main/ap-2WPGNLOQbg1lkx8ZdubBQc
- Dataset: `TheMindExpansionNetwork/M1ND3XPAND3RS-VOICE-DramaBox`
- Target model repo: `TheMindExpansionNetwork/dramabox-mindexpander-voice-lora`
- Steps: 1000
- Segments: 59
- LoRAs: `lora_step_00500.safetensors`, `lora_step_01000.safetensors`
- Runtime: 2266.15 seconds

## Notes / next gate

- This Modal sandbox verifies the Linux/headless dependency layer, not the full interactive Live2D desktop window with the external model pack.
- To run the real GUI in a cloud desktop, mount/download the upstream `models/` pack into `models/`, launch under Xvfb/noVNC, then capture the desktop output.
- The generated video uses project screenshot/logos plus original chibi-style placeholder pets rather than redistributing the upstream large character model pack.
