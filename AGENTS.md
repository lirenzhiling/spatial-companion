# Repository Working Agreement

## Scope

- Follow the milestone order in `docs/ROADMAP.md`.
- Work on one smallest testable slice at a time.
- Do not add Live2D until the static-image character shell is accepted.
- Keep the Electron renderer focused on presentation and interaction.
- Keep AI, TTS, MCP orchestration, and vision in the Python service.

## Development loop

For each slice:

1. Read the active milestone and its acceptance criteria.
2. Inspect the affected modules before editing.
3. Implement the smallest complete change.
4. Run the relevant format, lint, type-check, and test commands that exist.
5. For visible UI changes, launch and visually verify the result.
6. Update documentation when architecture, configuration, or commands change.
7. Report completed checks and any remaining risks.

Never claim a check passed unless it was run successfully.

## Boundaries

- Expose privileged Electron APIs only through `client/src/preload/`.
- Do not expose Node.js directly to the renderer.
- Keep secrets in local environment files; commit only `.env.example`.
- Require explicit confirmation before destructive filesystem, application, purchase, or account actions.
- Treat all MCP tools as capability-scoped and deny by default.

