# Project Structure

```text
spatial-companion/
├── client/                         # Electron + Vue 3 presentation layer
│   ├── public/                     # Static files copied by Vite
│   ├── src/
│   │   ├── main/                   # Electron main process and window lifecycle
│   │   ├── preload/                # Narrow, typed IPC bridge
│   │   └── renderer/               # Vue renderer process and Vite root
│   │       └── src/
│   │           ├── assets/
│   │           │   └── character/  # Static character image now; Live2D assets later
│   │           ├── components/     # CharacterStage, ChatUI, status overlays
│   │           ├── services/       # Audio, WebSocket, and renderer-side adapters
│   │           └── types/          # Renderer contracts and shared UI types
│   └── tests/
│       ├── unit/
│       └── e2e/
├── server/                         # Python AI and tool orchestration service
│   ├── app/
│   │   ├── api/                    # HTTP and WebSocket routes
│   │   ├── core/                   # Configuration, LLM, TTS, domain services
│   │   ├── mcp/                    # Capability-scoped MCP clients
│   │   └── vision/                 # Camera and vision adapters
│   └── tests/
├── mcp_servers/                    # Optional project-specific MCP servers
├── scripts/                        # Cross-project development and validation scripts
├── docs/
│   ├── PROJECT_STRUCTURE.md
│   └── ROADMAP.md
├── AGENTS.md                       # Repository development loop and guardrails
└── README.md
```

## Architectural rule

The renderer owns display and direct interaction only. The Python service owns AI provider access, TTS, tool orchestration, and vision. Electron `preload` is the only bridge between privileged desktop APIs and Vue.

`CharacterStage` is an interface boundary, not a Live2D-specific component. Phase 1 can render a PNG or WebP; a future Live2D adapter should preserve the component's external state contract.
