# Nexus Connect

Communication and server-management platform for **Emergency Hamburg (EH)** private servers on Roblox. Authorized users monitor server status and send server-specific broadcasts. EH always means the Roblox game, never a real-world emergency system.

## Read this first: the EH integration

No supported, authorized way to talk to Emergency Hamburg is implemented. Nothing in this project calls a Roblox or EH API, and none has been invented.

- `RealEHService` (`backend/app/services/eh_service.py`) is a deliberate stub. Every call raises `IntegrationUnavailable`. The UI shows "Integration unavailable" and broadcasts stay `pending`. Nothing is ever reported as sent.
- `MockEHService` simulates servers for development and testing. Deliveries it confirms are stored with `deliveryMode: "mock"` and labelled "Simulated" in History.
- A broadcast becomes `sent` only when the active service returns `confirmed=True`.
- `EH_MODE=mock` is refused at startup when `ENVIRONMENT=production`.

To add the real integration later, implement the eight methods of `RealEHService` against a legitimate channel. Nothing else needs to change.

## Desktop agent delivery (Windows)

Because no supported EH integration exists, servers can use `delivery: "agent"`. A Windows desktop agent (`desktop-agent/`) prepares the command on your own PC and **you run it in game yourself**.

1. You send a broadcast from the web app. The backend checks your role, your access to that server and that your agent is online, then queues a job.
2. The agent claims the job, checks that a Roblox window exists, and shows a 10 second countdown with a Cancel button. Cancel (or cancelling in the web app) stops everything. Nothing is copied before the countdown ends.
3. The agent copies the server's command to the clipboard and brings the Roblox window forward. The broadcast is now `prepared`. It is **not** sent.
4. You open the EH command panel, paste and run the command, then click "I ran it". Only then is the broadcast stored as `sent` with `deliveryMode: "agent-operator"`, shown in History as operator-confirmed. Nexus Connect cannot see inside the game, so this is your confirmation, not a verified delivery.

The command text comes from the template you enter per server. Nexus Connect does not know EH's command syntax. Automatic paste and a command-panel hotkey exist in the agent but are off by default, labelled experimental and unverified, and the agent never presses Enter. See `desktop-agent/README.md` for install, build and limits.

## Signing in

- **Email or username and password.** Admins create accounts and can add an email address to them.
- **Discord.** Create an application in the Discord Developer Portal, add the redirect URL shown under Settings, Sign-in providers (for the installed app: `http://127.0.0.1:8080/auth/discord`), and paste the client ID and client secret there. The server uses Discord's standard OAuth2 code flow with the `identify` and `email` scopes, a single-use state value, and only trusts an email Discord marks as verified. The secret is stored in the database and never returned by the API. Not yet tested against real Discord, only against a stand-in.
- **Google and Apple.** Enter the Google client ID, Apple Services ID and Apple redirect URL under Settings, Sign-in providers (admins only, stored in the database). The `GOOGLE_CLIENT_ID`, `APPLE_CLIENT_ID` and `APPLE_REDIRECT_URI` environment variables still work as a fallback. The backend verifies the provider's ID token signature, issuer, audience, expiry and a single-use server-issued nonce. Buttons show "not set up" until configured.
- A Google or Apple login signs in only an existing account: one that already has that identity linked, or whose email matches the provider's verified email. Users can link or unlink providers under Settings. Set `SSO_ALLOW_SIGNUP=true` to let unknown verified emails create a viewer with no server access.
- You must create your own Google OAuth client (Web application, authorized JavaScript origin = your site URL) and Apple Services ID. Those cannot be created for you, and the Google and Apple flows have only been tested here with locally signed test tokens, not against the live providers.

## Stack

React, TypeScript, Vite, Tailwind CSS. Python 3.12, FastAPI, Uvicorn, Motor, Pydantic. MongoDB 7, a separate database from the Nexus bot's `nexus.db`. No SQLite, PostgreSQL or hosted backend.

## Install on Windows (one file, no .env)

Run **`NexusConnectSetup.exe`**. It installs for your user only (no admin rights), then:

1. Starts Nexus Connect: a bundled MongoDB that listens on this computer only (127.0.0.1, port 27018), plus the server and website on `http://127.0.0.1:8080`. A small window shows the address and opens your browser.
2. First run shows a **setup page** where you create the owner account. After that this page is closed for good.
3. The signing secret is generated on first start and stored in the database. Google and Apple client IDs are entered in **Settings, Sign-in providers**. There is no `.env` and no password in any file.
4. Start Menu has "Nexus Connect Agent" for the Windows desktop agent (see `desktop-agent/README.md`). Use `http://127.0.0.1:8080` as its server address.

Data lives in `%LOCALAPPDATA%\NexusConnect` (database, `server.log`, `mongod.log`) and is kept when you uninstall. Back that folder up. To open the app from another device you would need to put your own TLS reverse proxy in front, since the server only listens locally.

**Building the installer** needs Windows. Easiest: unzip the project on your Windows laptop and double-click `BUILD-WINDOWS.bat`. It installs Node.js, Python and Inno Setup with winget if they are missing (then asks you to run it once more), builds everything, and opens the folder with `NexusConnectSetup.exe`. Alternatively run the `build-installer` GitHub Actions workflow, or `powershell -File standalone\build.ps1` on a Windows PC with Node 20, Python 3.12 and Inno Setup 6. The result is `standalone\Output\NexusConnectSetup.exe`. It bundles MongoDB Community Server (SSPL license, included as `LICENSE-Community.txt` when found). The installer is unsigned, so Windows SmartScreen will warn.

Local database safety: the bundled MongoDB has no password because it only accepts connections from this computer. Any program running on the same PC could connect to it. Treat the PC as the trust boundary.

### Updates

Set the GitHub repository (`owner/name`) under **Settings, Updates** (admins). The server asks GitHub for the latest published release at most once an hour. When its version is newer than the running one, everyone signed in sees a banner with an **Update** button that opens the download of `NexusConnectSetup.exe` from that release. Running that installer upgrades the existing install in place and keeps your data. It does not install silently: you start the installer yourself.

To publish an update: raise nothing by hand, just push a tag such as `v0.2.0`. The `build-installer` workflow builds the installer with that version and attaches `NexusConnectSetup.exe` to a GitHub release. Locally, `powershell -File standalone\build.ps1 -Version 0.2.0` stamps the version the same way. The update check only reads public release data and has not been run against a real repository yet.

## Run with Docker (optional)

```
docker compose up -d --build
```

No file is required. Pass settings as real environment variables in your shell or Docker host (`MONGO_ROOT_USER`, `MONGO_ROOT_PASSWORD`, `CORS_ORIGINS`, optional `JWT_SECRET`, `HTTP_PORT`). `.env.example` only lists the names; you may use a `.env` file if you prefer, but nothing needs one. Set `CORS_ORIGINS` to the exact origin you open in the browser, for example `http://rack-host:8080`. WebSocket connections from other origins are refused.

If `JWT_SECRET` is empty, a secret is generated and stored in MongoDB. If no account exists, the website shows the setup page on first visit. `BOOTSTRAP_USERNAME` and `BOOTSTRAP_PASSWORD` still work as an alternative.

Only the frontend port (`HTTP_PORT`, default 8080) is published. The backend and MongoDB stay on the internal Docker network. Put TLS in front of the frontend for any use beyond a trusted LAN.

## Run for development

```
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/uvicorn app.main:app --reload
```

```
cd frontend
npm install
npm run dev
```

The dev server on port 5173 proxies `/api`, `/health` and `/ws` to the backend on port 8000. You need a MongoDB instance reachable at `MONGO_URI`.

Tests use an in-memory Mongo stand-in:

```
cd backend
pip install pytest httpx mongomock-motor
pytest
```

## Roles

| Role | Can do |
| --- | --- |
| viewer | See assigned servers and their history |
| broadcaster | Viewer, plus send, schedule, retry and remove broadcasts on assigned servers |
| admin | Broadcaster on every server, plus manage servers and users at or below their own role |
| developer | Admin, plus the Developer panel |

Every check is enforced on the server. The UI only hides what the API would refuse.

## Broadcast lifecycle

`draft` (saved, not sent) → `pending` (waiting for the server or the scheduled time) → `sending` → `sent` or `failed`.

Agent delivery adds `countdown` and `prepared` between `pending` and `sent`, plus `cancelled`. A job the agent can no longer vouch for (agent crash, shutdown after copying, no confirmation in time) is marked `failed` with wording that says the outcome is unknown.

Pending broadcasts are delivered by the background poller once the server reports online and any scheduled time has passed. If the backend restarts mid-delivery, the broadcast is marked `failed` with a note that delivery state is unknown, because a retry could duplicate it.

## Security summary

- bcrypt password hashing, 12 character minimum, constant-shape login failures
- JWT sessions with server-side revocation on logout, and all sessions invalidated on password change
- Per-IP rate limiting, with a stricter limit on login
- Strict Pydantic models that reject unknown fields, with length limits
- WebSocket: origin check, token sent as the first message (never in the URL), expiry enforced, sockets closed when a user is changed or disabled
- Per-server scoping on every REST route and every WebSocket event
- Agent tokens carry a separate scope: they cannot call the web API, and web tokens cannot use the agent API or socket. Jobs are bound to one user, one server and one agent id, and are refused when stale or when the server's command template changed after queueing.
- Google and Apple sign-in: RS256 only, signature, issuer, audience and expiry checked, single-use server-side nonce, no account auto-creation unless enabled, an email never links to an account that already has a different identity at that provider.
- Audit log for sign-ins, user and server changes, and broadcast actions
- Secrets only from environment variables. Log output masks Mongo URIs. The Developer panel never returns configuration values.
- Security headers and a CSP on the frontend. MongoDB auth is on and its port is not published. The backend container is non-root and read-only.

## Known limitations

- `NexusConnectSetup.exe` has not been built or run: it needs Windows. What was checked here: the server freezes with PyInstaller on Linux and, started from that frozen build, serves the website, creates the owner on first run and logs to a file. Not checked: downloading and launching the real Windows `mongod.exe`, the Inno Setup script, the launcher window on Windows, and uninstall/upgrade behavior. The MongoDB download step looks up the latest 7.0 build from MongoDB's release feed and fails with a clear message (or accepts a manual URL) if the feed layout differs.
- The Windows agent (window focus, clipboard, countdown windows, the `.exe`) was unit-tested and smoke-tested under a virtual display here, and its logic runs against the real backend in tests. It has not been run on Windows or against the real game. Build it on Windows (see `desktop-agent/README.md`).
- The agent can detect the Roblox window, not which experience is open. It cannot confirm that EH is the game in front of you or that your command ran.
- Magic-link email sign-in is not implemented (it needs an outgoing mail service).
- Single process only. WebSocket fan-out, rate limits and mock state live in memory, so run one backend worker. Scaling out would need a shared pub/sub layer such as Redis.
- The `broadcastTemplates` collection and its index exist, but there is no API or UI for templates yet.
- Sessions are bearer tokens held in `sessionStorage`. The CSP limits XSS exposure, but a cookie-based session would be the stricter choice.
- The Docker images have not been built or run in the environment this was written in. `docker-compose.yml` passes `docker compose config`. The backend is covered by the automated tests and the frontend type-checks, builds and was exercised in a browser against a mock-backed API.
