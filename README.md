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
- There is exactly one owner. Nobody can be promoted to owner by an invite or a role change. **Transfer ownership** (Settings, People) hands it to someone else with your password, and you become an admin.
- There is no "create user with a password" and the app sends no email at all. The owner or an admin **invites an email address** with a role (Settings, People) and tells the person to sign in with Google or Discord using that address. The role is applied when that provider reports the address as verified, so only real accounts exist. Admins cannot act on peers or above.
- Self sign-up (Settings, Who can sign in) gives anyone with a Google or Discord account the viewer role. Invites work even when it is off.

## Signing in

Google and Discord only. The owner account made in first-time setup can also sign in with its username and password (**Owner? Sign in with a password**), so you can never be locked out before Google or Discord is set up. Email sign-up, confirmation codes and the mail server settings were removed. Both providers use the OAuth code flow with a **client ID and a client secret**, entered by the owner in Settings, Who can sign in. Secrets are write-only and never sent back to the browser.

- **Google**: Google Cloud Console, Credentials, OAuth client (Web application). Add the redirect URI shown (with a Copy button) in Settings, for example `http://127.0.0.1:8080/auth/google`.
- **Discord**: Developer Portal, your application, OAuth2, Redirects. Add the redirect shown in Settings, for example `http://127.0.0.1:8080/auth/discord`. "invalid OAuth2 redirect_uri" means that URL does not match the portal letter for letter.
- Both flows were tested here with stand-ins, not against the live providers.

## Light and dark mode

Settings, Preferences, or the sun/moon button in the header: System, Light or Dark. Dark follows the logo purple.

## Phones and other devices

The layout works from 320 px wide. A phone counts as "the app" when installed to the home screen (the site is a PWA and sends `X-Nexus-App: pwa`). Like the desktop marker this is a soft check, not a security barrier. The desktop app window is limited to 1 window and a minimum of 900x600.

## Profile

Click your avatar in the header: display name, a profile picture (resized in the browser), sign out.

## Starting the app

There is no Host/Join window. Nexus Connect starts this computer as the server. If a server address was saved earlier in `shell.json` (in the app's data folder), it opens that address instead. Start it with `--reset` to forget the saved address and host again.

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
- Real email delivery, Google/Discord sign-in and the host reachable from outside were not tested live.
<<<<<<< HEAD
=======

## Agent on the same computer

When Nexus Connect runs on the computer where you play, the desktop agent connects by itself. Start it and nothing else is needed: no pairing code and no password. It retries until the server is up. Because it trusts the local machine, it serves the owner's broadcasts only. A broadcaster who plays on another PC still uses a pairing code (Settings, Agent pairing).

The agent remembers Roblox for a few seconds after a missed scan and falls back to finding the game window by process, so brief detection gaps no longer show "not found".

## Signing up

New accounts are open by default, so anyone can sign in with Google or Discord without linking first. The owner can close sign-up in Settings; an owner who closed it earlier must switch the toggle back on.

## Startup animation

The intro (`frontend/public/startup.mp4`) is rendered by `tools/startup-animation/render.py` from `logo.json` (vector-traced logo). Run `python render.py full out.mp4` for the 1920x1080, 60 fps master, or `python render.py stills 6.3 8.9` for preview frames. It has no sound track yet.
>>>>>>> 1754911 (Nexus Connect v0.1.4)
