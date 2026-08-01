# Roadmap

## Phase 0 — Repository skeleton

- [x] Establish frontend, backend, tool, script, and documentation boundaries.
- [x] Define the static-image-first character strategy.
- [x] Add repository safety rules and a repeatable development loop.

## Phase 1 — Full-screen static character shell

- [x] Scaffold Electron + Vue 3 + Vite + TypeScript.
- [x] Create a frameless, always-on-top full-screen window.
- [x] Scale the PNG/WebP against the full screen without cropping.
- [x] Fill all unused image and screen space with solid black.
- [x] Exit the application when Escape is pressed.
- [ ] Add unit checks and a launch smoke test.

Acceptance: the desktop shell launches reliably in full screen, shows the complete static character at the largest uncropped size over solid black, and exits cleanly when Escape is pressed.

## Phase 2 — Streaming conversation and speech

- [x] Add a GALGAME-style speaker and dialogue overlay.
- [x] Capture mono PCM audio from the Electron microphone.
- [x] Scaffold FastAPI and a versioned transcription WebSocket protocol.
- [ ] Connect Alibaba Cloud Paraformer realtime speech recognition.
- [ ] Connect configurable LLM and MiniMax TTS adapters.
- [ ] Stream audio chunks to the renderer.
- [ ] Compute playback amplitude through Web Audio.
- [ ] Add interruption and VAD behavior.

Acceptance: text produces streamed speech, playback state drives a character speaking state, and user speech can interrupt playback.

## Phase 3 — Local tools

- [ ] Add an allowlisted filesystem capability.
- [ ] Add an allowlisted application launcher.
- [ ] Route model tool calls through confirmation and audit layers.

Acceptance: safe actions work inside configured scopes; destructive or out-of-scope actions are denied or require confirmation.

## Phase 4 — Browser companion

- [ ] Add Playwright tool connectivity.
- [ ] Implement search, page inspection, screenshot, and recommendation flows.
- [ ] Require confirmation before cart, account, or purchase mutations.

## Phase 5 — Vision and packaging

- [ ] Add on-demand camera capture before proactive polling.
- [ ] Add explicit camera state and privacy controls.
- [ ] Package supported services and document deployment.
