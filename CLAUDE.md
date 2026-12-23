# CLAUDE.md

Dayzle: a web platform with six daily puzzle games: Cuvântăl (a Romanian Wordle), a Queens-style
logic game, a "Make the Target" math game, a 5-question trivia quiz, a GeoGuesser for Romania and
Grupuri (find 4 hidden groups among 16 words, like NYT Connections).

- `backend/`: REST API. Python 3.14, Django 6.1, Django REST Framework, PostgreSQL 16,
  drf-spectacular.
- `frontend/`: Vue 3 SPA. Vite, TypeScript, Vue Router, Pinia, TanStack Query, PrimeVue (Aura
  theme), PrimeIcons, Google Maps JavaScript API (GeoGuesser), vue-i18n. Node 24, npm, exact pins.

## MVP scope

The first demo is the games only; README "MVP scope" lists the decisions. Key points:
players are guests (`guest_id` in the Django session) or signed in with Google (the account's
`player_id`, the same everywhere), play-once per player; puzzles are
hand-authored in Django admin as a `DailyPuzzle(game, date)` calendar row plus a per-game
content model (except Geo, whose day is made from random locations on first open); only
today's puzzle is playable; one `GameResult` per player and puzzle holds progress and the final
`score` (higher is better) and server-measured `duration_ms` (active time only: heartbeats
every 15 s while the game is visible, gaps capped at 30 s). Subscribers and admins (the
`IsSubscriber` permission from `apps.common.permissions`) can practice: rounds kept in
`results.PracticeGame`, never in `GameResult`, so practice never counts (Word, Logic, Math and
Geo, listed in `PRACTICE_GAMES` in `frontend/src/shared/games.ts`; Trivia and Grupuri have none,
since their content is written by hand). Archive, leaderboards, stats and friends are deferred:
don't build them unless asked.

## Git commits

- Never add AI attribution: no `Co-Authored-By: Claude ...` trailer in commit messages and no
  "Generated with Claude Code" line in PR descriptions.

## Running things

A local `.env` copied from `.env.example` is required at the repo root. Don't assume which Python
or Node the host has: the project needs Python 3.14 and Node 24. There are two ways to run it.

**Everything in Docker Compose**, from the repo root:

```bash
docker compose up --build -d
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_dev
docker compose exec backend pytest
docker compose exec backend ruff check .
docker compose exec backend ruff format --check .
```

**Only the database in Docker** (`docker compose up -d db`), with the backend in a Python 3.14
venv and the frontend on Node 24. Set the host in `DATABASE_URL` to `localhost` instead of `db`.
Settings don't read `.env` by themselves, so load it into the shell or the IDE's run
configuration first. See README "Running without Docker".

`seed_dev` runs only with `DEBUG` on. It creates the admin login `admin` / `admin` and fills the
next 7 days for every game with a seed hook. Geo needs `GOOGLE_MAPS_SERVER_KEY` in `.env` to
generate its location bank (nothing from Google is committed); without it, Geo is skipped. To
play Geo in the browser, `frontend/.env` also needs `VITE_GOOGLE_MAPS_BROWSER_KEY`, a separate
key for the Maps JavaScript API (Street View and maps). Google's terms don't allow Street View
next to a non-Google map, so Geo uses Google Maps, not Leaflet.

URLs: frontend http://localhost:5173 (a game's landing page is at `/games/word`, the game at
`/games/word/play`), API http://localhost:8000/api/v1/, OpenAPI docs
http://localhost:8000/api/docs/, admin http://localhost:8000/admin/.

CI runs on every PR: `.github/workflows/backend.yml` (job `test`: ruff check, ruff format --check,
migrate, pytest against a Postgres service) and `.github/workflows/frontend.yml` (job `check`:
lint, type-check, test, build).

## Dependencies

**Backend:** managed with pip-tools. Edit `backend/requirements/base.in` (runtime) or `dev.in`
(dev/test), then recompile inside the container so pins resolve for Python 3.14:

```bash
docker compose run --rm backend pip-compile --strip-extras requirements/base.in
docker compose run --rm backend pip-compile --strip-extras requirements/dev.in
```

Never edit the `.txt` files by hand. Commit `.in` and `.txt` together.

**Frontend:** npm with exact pins (`.npmrc` has `save-exact=true`). Commit `package-lock.json`.

- TypeScript stays on 5.x: TypeScript 7 has no JS API, which `vue-tsc`, `typescript-eslint` and
  `openapi-typescript` need.
- `primevue` stays on 4.x, `@primeuix/themes` on 2.x and `primeicons` on 7.x, the last MIT
  versions. Their next major versions are under the PrimeUI license, which requires a key.

## Settings

`backend/config/settings/{base,dev,prod}.py`, selected via `DJANGO_SETTINGS_MODULE`. All
configuration comes from environment variables via django-environ (`DATABASE_URL`,
`DJANGO_SECRET_KEY`, ...). `TIME_ZONE = "Europe/Bucharest"`, `USE_TZ = True`.

`dev.py` trusts the Vite dev server in `CSRF_TRUSTED_ORIGINS`: cookies are shared across ports on
localhost, so an admin login reaches the game too, which makes Django check CSRF on its requests.

## Architecture: modular monolith

Apps live in `backend/apps/`: `common`, `accounts`, `social`, `puzzles`, `results`,
`games/{word,logic,math,trivia,geo,groups}`, `leaderboards`, `stats`, `subscriptions`. App labels
for games are prefixed (`games_word`, `games_math`, ...).

Every app uses the same layout:

- `models.py`: database models
- `services.py`: write operations and business rules
- `selectors.py`: read queries
- `api/serializers.py`, `api/views.py`, `api/urls.py`
- `tests/`

Each app's `api/urls.py` is mounted by `config/urls.py` under `/api/v1/<app>/` (games under
`/api/v1/games/<game>/`). OpenAPI is served at `/api/schema/` and `/api/docs/`.

### Shared building blocks for games

- `common`: `today_in_romania()` (only source of the game day), `get_guest_id(request)` (the
  signed-in user's `player_id`, else the session's guest id),
  `DomainError` + `exception_handler` (errors as `{"error": {"code", "message", "details"}}`),
  `TimeStampedModel`.
- `puzzles`: `DailyPuzzle`, `register_game(...)` in each game's `AppConfig.ready()`
  (`scheduled_by_admin=False` for a game that makes its own days),
  `get_playable_puzzle(game, day)` (`NoPuzzleError` 404, `ArchiveUnavailableError` 403), the
  `<game_day:day>` URL converter (`today` or ISO date), `manage.py seed_dev`.
- `results`: `GameResult`, `start_or_resume`, `save_progress`, `complete` (`AlreadyPlayedError`
  409). `save_progress` and `complete` count active time, so games never compute a duration.
  `POST /api/v1/results/<game>/<game_day:day>/heartbeat/` is shared by all games
  (`NotStartedError` 404 before the game is opened). `GET /api/v1/results/<game>/today/` reads
  the player's status (not started, in progress, or the result) without starting the game; the
  landing pages use it.
- Frontend: see the Frontend section.
- Step-by-step for a new game: CONTRIBUTING "How to build a game".

### Dependency direction (enforced in review, not by tooling)

- `games/*` depend on `puzzles` and `results`, never on each other.
- `leaderboards` and `stats` only read from `results`.
- `common` imports from no other app.
- No circular imports.

## Code style

- ruff with line length 100, target py314; rules E, W, F, I, B, UP, DJ. Migrations are excluded.
- Backend tests use pytest + pytest-django; put them in each app's `tests/` package.

## Frontend

Run frontend tools with Node 24: on the host, or in the `frontend` compose service
(`docker compose exec frontend npm run lint`).

- Scripts: `dev`, `build`, `preview`, `test`, `lint`, `format`, `type-check`, `generate:api`.
- Feature-based layout in `frontend/src/`: `app/`, `api/` (only place that talks to the backend),
  `shared/`, `features/<name>/` (public entry `index.ts`), `locales/`, `tests/`.
- `eslint-plugin-boundaries` (v7 policy API) forbids cross-feature imports, deep imports into a
  feature from outside, and shared/api importing features. Components and views may not import
  `@/api` or PrimeVue. The boundaries rule is off in `*.test.ts`, so tests can use `src/tests`.
  Full rules in the root `CONTRIBUTING.md`.
- `src/api/generated/schema.d.ts` is generated by `npm run generate:api` and committed. Inside
  compose, pass `API_SCHEMA_URL=http://backend:8000/api/schema/`. The script uses POSIX shell
  syntax, so on Windows run it through Docker, WSL or Git Bash.
- All user-facing strings go through vue-i18n (`ro` is the default locale, `en` the second); add
  them to both `ro.json` and `en.json`.
- Feature tests go in the feature's `tests/`; `src/api`, `src/app` and `src/shared` keep them next
  to the file. `mountWithPlugins` in `src/tests/utils.ts` mounts with the app's plugins.

### Shared frontend pieces

- `src/api/http.ts`: `http` and `ApiError`.
- `src/shared/components`: `AppButton`, `AppCard`, `AppDialog`, `AppMessage`, `AppSelect`,
  `AppSpinner` wrap PrimeVue; use them instead of PrimeVue, and add a wrapper for any other
  component you need.
  Also `GameShell` (pass `game` for a game's frame: its tinted page, sticker and back link),
  `ResultCard`, `ErrorState`, `LockedPage`, `NewGameConfirm`, `GameRules` (a
  game's rules) and `HowToPlay` (the "?" button in a game's top row that opens them).
  `ShareButton` and `Timer` are still placeholders.
- `src/shared/games.ts`: the game keys, icons and rules. The rules' numbers mirror each game's
  `rules.py`; change both together.
- `src/shared/composables/useHeartbeat.ts`: beats every 15 s while active and the page is visible.
- `src/shared/stores/theme.ts`: light, dark or auto, remembered in the browser.
- `src/app/layouts/AppHeader.vue`: only the theme and RO/EN controls.

### Colors and icons

The look is "Sticker Book" (design canvas: https://claude.ai/artifact/BXKRgmW882gra3dTzDUo1P,
page Sticker Book): the Baloo 2 font (`@fontsource-variable/baloo-2`; the canvas uses Fredoka,
which lacks ă, ș and ț), a white page with a dot grid, white cards with an outline and a solid
shadow under them, and one pastel per game.

Colors come from the `--dz-*` variables in `src/app/styles/theme.css`; don't write colors in
components. `src/app/theme/preset.ts` and `src/app/styles/primevue.css` make PrimeVue components
follow them. Every variable has a light and a dark value:

- `--dz-ink`: main buttons (PrimeVue's primary), the selected tab, headings.
- `--dz-primary`, `--dz-accent`: a green and a pink for design (highlights, decoration).
- `--dz-primary-strong`, `--dz-accent-strong`: stand out from the page. Green for confirmations
  and pink for errors, which are pink text with no background.
- `--dz-game-<key>` (`-shadow`, `-strong`, `-page`, `-dot`): each game's color. Put
  `gameThemeClass(key)` from `src/shared/games.ts` on an element to use them as `--dz-game`,
  `--dz-game-shadow`, ... inside it.
- `--dz-shadow-card`, `--dz-shadow-chip`, `--dz-radius-*`: the sticker shapes; `.dz-card` and
  `.dz-chip` in `main.css` apply them.

Dark mode is the `.app-dark` class on `<html>`. Icons are PrimeIcons classes (`pi pi-sun`).

## Docs and workflow

- There is a single `README.md` and a single `CONTRIBUTING.md`, both in the repo root, covering
  backend and frontend. Don't add per-folder READMEs.
- `main` is protected (ruleset `protect-main`): work on a branch and open a PR using the template.
  PRs need one approval from a teammate and passing `test` (Backend CI) and `check` (Frontend CI).
- PRs are squash-merged only (repository setting), so the PR title becomes the commit message.
  When a PR is stacked on another, rebase it onto `main` after the first one merges.
