# Nexus Connect

Broadcast tool for **Emergency Hamburg (EH)** private servers on Roblox. You pick a saved broadcast, press **Run**, and your desktop agent prepares the command on your own PC. EH always means the Roblox game, never a real-world emergency system.

## How a broadcast works

1. Pick a saved broadcast (or write a new one) and press **Run**. The backend needs your desktop agent online, otherwise it refuses with a clear message.
2. The agent shows a countdown with Cancel, then copies the command to the clipboard and brings Roblox to the front. The broadcast is now **prepared**, not sent.
3. You paste the command in game and press Enter yourself, then click **I ran it** in the agent. Only then does the broadcast show as **sent**.

The command comes from one setting, **Settings, Broadcast command**. The default is `message broadcast @all {message}`, and `{message}` is replaced with the text from the app. This text was taken from the project owner's description. It could not be checked against the Emergency Hamburg wiki (the wiki was unreachable while this was built), so check it in game and edit it in Settings if the wiki says otherwise.

There is no Roblox or EH API in use. The agent does not inject, read game memory, or touch anti-cheat. Nexus Connect cannot see inside the game, so "sent" means you confirmed it, nothing more. Optional auto-paste and hotkey options in the agent are off by default and unverified. See `desktop-agent/README.md`.

## Accounts and roles

| Role | Can |
| --- | --- |
| viewer | See broadcasts and history |
| broadcaster | Also run, save, retry and cancel broadcasts |
| admin | Also manage viewers and broadcasters |
| owner | Everything, including settings, other owners, and transferring ownership |

- The first owner can only be created on the computer that runs the server, and only while no accounts exist.
- Only an owner can create or promote another owner, and must type their own password to do it. **Transfer ownership** (Settings, People) makes someone else an owner and turns you into an admin. The last active owner can never be removed or disabled.
- New accounts created through sign-up always start as viewers.

## Signing in

- **Email**: sign up with email and password, then confirm a 6-digit code sent by email (valid 15 minutes, 5 tries). Needs the owner to fill in the mail server under **Settings, Email**, and has a test button. "Sent" only means the mail server accepted the message.
- **Google**: paste the Google client ID in Settings, Who can sign in. Web application client with your site as authorized origin.
- **Microsoft**: register an app in Microsoft Entra (personal accounts allowed), add the redirect URL shown in Settings (installed app: `http://127.0.0.1:8080/auth/microsoft`), and paste client ID and secret. An email is trusted only for personal Microsoft accounts.
- **Discord**: Discord Developer Portal application, redirect `http://127.0.0.1:8080/auth/discord`, scopes `identify email`.
- Apple sign-in was removed.
- Sign-in settings are stored in the database on the server and are never sent back to the browser (secrets are write-only). Nothing is kept in the browser except the session.

The Google, Microsoft and Discord flows were tested here with test tokens and stand-ins, not against the live providers.

## Host or join, and "only in the app"

On first start the Windows app asks **Host** or **Join**.

- **Host**: you are the owner and this computer runs the server and database. The app opens in its own window. As owner you can also open the site in a normal browser.
- **Join**: you enter the address the owner gave you and the app opens that server in its own window (an Edge or Chrome app window with a separate profile). Joining needs the host to be reachable from the internet, for example through a tunnel or a port forward. Nexus Connect does not set that up, and that step was not tested.

By default everyone except owners must use the app: the server refuses other browsers with "app_required". The app window tells the server who it is through its user-agent. **This is a convenience check, not a security barrier**, because anyone who knows the marker can fake it. The owner can switch it off in Settings, App access. Nothing in this project tries to get around a school or work network filter.

## Install on Windows

The installer `NexusConnectSetup.exe` bundles the server, MongoDB (127.0.0.1 only), the app launcher and the agent. Data lives in `%LOCALAPPDATA%\NexusConnect` and survives uninstalling. It is unsigned, so SmartScreen warns, and managed computers (for example school laptops) may block it.

Build it on Windows with `BUILD-WINDOWS.bat`, or run the `build-installer` GitHub Actions workflow. Neither has been run end to end by the author of this change.

## Updates

Set the GitHub repository (`owner/name`) under **Settings, Updates**. The server checks the latest release at most once an hour and shows an Update banner when its version is newer. See `UPDATING-ON-GITHUB.md` for the full step by step.

## Develop

```
cd backend && pip install -r requirements.txt pytest httpx mongomock-motor && pytest
cd frontend && npm ci && npm run dev
cd desktop-agent && pytest
```

The dev server on port 5173 proxies `/api`, `/health` and `/ws` to the backend on port 8000, which needs a MongoDB at `MONGO_URI`. `docker-compose.yml` is an optional alternative and has not been run.

## Known limits

- One backend process only: WebSocket and rate-limit state are in memory.
- The Windows installer, the app window, and the GitHub workflow are unverified on a real Windows machine.
- Real email delivery, Google/Microsoft/Discord sign-in and the host reachable from outside were not tested live.
