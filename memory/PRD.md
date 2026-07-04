# PRD — TableStakes: Invite-Only Multiplayer Card Games

## Original Problem Statement
Web app for small private friend groups (up to 10 players) to play card games online in the browser (iOS/Android/desktop). Private rooms with invite codes, nickname-only identity, real-time gameplay via WebSockets, 3 games (Sevens/Badam Satti, Bluff Master, UNO), scoring, per-room leaderboard, match history, rematch, and built-in rules.

## User Choices
- Identity: nickname + room code only (no login/auth)
- Leaderboard: per room
- No text chat in v1
- UNO kept as standard UNO (private app)
- Design: designer's choice with dark Gen-Z theme → Neo-Tokyo neon/neo-brutalism (green #22C55E, pink #EC4899, yellow #EAB308 on near-black; Outfit/Manrope fonts)

## Architecture
- Frontend: React (CRA + craco), Tailwind, shadcn, framer-motion, sonner. Routes: `/` (Home), `/join/:code`, `/room/:code`, `/rules`
- Backend: FastAPI. REST under `/api` + WebSocket `/api/ws/{code}/{player_id}`
- Rooms held in-memory (`ROOMS` dict) with Mongo persistence (collections: `rooms`, `matches`). Game engines are in-memory per room.
- Player identity: uuid player_id from create/join, stored client-side in localStorage `cardz_room_{CODE}`; reconnect supported.
- Game engines in `/app/backend/game_engines/`: `sevens.py`, `bluff.py`, `uno.py` — common interface: `act(pid, action) -> events`, `view(pid)` (sanitized per player), `scores()`, `winner`.

## Implemented (June 2026 — MVP, tested 100% pass iteration_1)- Room create/join with 6-char invite code, copy code + invite link, max 10 players
- Real-time lobby: presence (online/offline), host crown, kick (lobby only), game selection cards, start (min 2 online)
- Sevens: 7H starter, adjacency validation, validated pass, scoring by remaining pips
- Bluff Master: 1–4 card claims, same-rank rounds, challenge with reveal, pile pickup, pass-around pile burn, final-challenge win rule, scoring by opponents' remaining cards
- UNO: full deck, skip/reverse/draw2/wild/wild4, draw→play-or-keep, direction, UNO alert, reshuffle, standard scoring
- Match end → game_over overlay (round scores + room leaderboard), match saved to Mongo, rematch + back-to-lobby (host)
- Per-room cumulative leaderboard (wins + points) & recent match history in lobby
- Rules: per-game modal (lobby + in-game) and dedicated /rules page with tabs
- Host controls: select game, start, rematch, end game mid-match, kick
- data-testids on all interactive elements

## Code Quality Pass (June 2026 — regression tested, 18/18 pass iteration_2)
- Fixed corrupted JSX in RulesModal.jsx (build blocker) + added DialogDescription (a11y)
- server.py handle_message refactored to MESSAGE_HANDLERS dispatch table; room codes via `secrets`
- Engine refactors: sevens `_play/_pass/_place`, bluff `_validate_play`, uno `_apply_effect`
- Frontend: extracted Lobby subcomponents (InvitePanel/PlayerList/GamePicker/StatsPanels), Bluff RankPicker/BluffCenter, Uno WildColorPicker; stable list keys; eslint-disable notes on intentional hook deps
- Note: `is None` flags and use-toast.js (shadcn template) were false positives — left as-is

## Backlog / Next Tasks- P1: Room state restore of in-progress games after backend restart (engines are in-memory)
- P1: Reassign host if host permanently leaves
- P2: Turn timers / auto-skip inactive players mid-game
- P2: Card play animations (framer-motion layoutId), sound effects
- P2: Text chat in rooms; avatars
- P3: AI bot fill-ins, more games, tournaments
