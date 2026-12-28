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
<<<<<<< HEAD
| user | See broadcasts and history, and run, save, retry and cancel broadcasts |
| owner | Everything a user can, plus settings, sign-in providers, people, invites, updates, and transferring ownership |

- There are only these two roles. Old roles (viewer, broadcaster, admin) were turned into user when the app started the first time after this change.
- The first owner can only be created on the computer that runs the server, and only while no accounts exist.
- There is exactly one owner per server. Nobody can be promoted to owner by an invite or a role change; if an old database had several owners, the oldest stays owner and the others became users. **Transfer ownership** (Settings, People) hands it to someone else with your password, and you become a user.
- There is no "create user with a password" and the app sends no email at all. The owner **invites a Discord username** (Settings, People) and tells the person to sign in with Discord. No email address is requested or stored for sign-in.
- Self sign-up (Settings, Who can sign in) gives anyone with a Discord account the user role. Invites work even when it is off.

## One server, many people

Everything you set in Settings (sign-in providers, sign-up on or off, the command, people) is stored on the **server**, and it applies to everyone who uses that server. Each installed copy of the app starts its own server with its own database and its own owner. A friend who installs the app and opens it therefore gets an empty server of their own and sees none of your settings.

For a friend to use **your** server, open it from their browser or the app on your address (a tunnel or port forward that reaches your PC), or on the first screen of a fresh install choose **Connect to that server** and enter your address. That copy then connects to yours and never creates a second owner. `--reset` on the command line returns it to hosting itself.

## Signing in

Sign in with Discord first. Afterwards connect Google in Settings, Linked sign-in, so either one works. Only the scopes `identify` (Discord) and `openid profile` (Google) are asked for, never email. The owner account made in first-time setup can also sign in with its username and password (**Owner? Sign in with a password**), so you can never be locked out before Discord is set up. Email sign-up, confirmation codes and the mail server settings were removed. Both providers use the OAuth code flow with a **client ID and a client secret**, entered by the owner in Settings, Who can sign in. Secrets are write-only and never sent back to the browser.
=======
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
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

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

<<<<<<< HEAD
The installer `NexusConnectApp-win-Setup.exe` (made by Velopack) bundles the server, MongoDB (127.0.0.1 only), the app launcher and the agent. The program lives in `%LOCALAPPDATA%\NexusConnectApp`; your data lives in `%LOCALAPPDATA%\NexusConnect` and is never touched by updates or uninstalling. It is unsigned, so SmartScreen warns, and managed computers (for example school laptops) may block it. Installs made with the old Inno installer cannot update themselves: install the new one once.

Build it on Windows with `BUILD-WINDOWS.bat` (installs Node, Python 3.12 and the .NET 8 SDK with winget if missing), or run the `build-installer` GitHub Actions workflow. The PyInstaller build is one-folder (`dist\NexusConnect`), which Velopack packs with `vpk pack`. Neither has been run end to end on Windows by the author of this change.

Manual build, step by step: `powershell -File standalone\build.ps1 -Version 0.2.0`, then publish with `vpk upload github --repoUrl https://github.com/boelleken1/nexus-connect --token <token> --publish --releaseName "Nexus Connect 0.2.0" --tag v0.2.0 --outputDir Releases` (check `vpk upload github --help` for the exact flags of your vpk version).

## Updates

Nexus Connect updates itself through Velopack, with GitHub Releases as the source (the repository must be public). It checks a few seconds after startup, and Settings, This computer, has **Check for updates**. States shown: Checking for updates, You're running the latest version, Update available, Downloading update (with progress), Installing update, Restarting Nexus Connect. Downloads are retried; a failed or damaged download never installs; if installing fails the app keeps running unchanged. A downloaded update that you did not install yet is installed when you quit. Updates only run in the installed app; a copy started from source shows "Updates work in the installed app".

The older banner that only looks at GitHub is still used when the app is opened in a plain browser.
=======
The installer `NexusConnectSetup.exe` bundles the server, MongoDB (127.0.0.1 only), the app launcher and the agent. Data lives in `%LOCALAPPDATA%\NexusConnect` and survives uninstalling. It is unsigned, so SmartScreen warns, and managed computers (for example school laptops) may block it.

Build it on Windows with `BUILD-WINDOWS.bat`, or run the `build-installer` GitHub Actions workflow. Neither has been run end to end by the author of this change.

## Updates

Set the GitHub repository (`owner/name`) under **Settings, Updates**. The server checks the latest release at most once an hour and shows an Update banner when its version is newer. See `UPDATING-ON-GITHUB.md` for the full step by step.
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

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
<<<<<<< HEAD
- Live Discord and Google sign-in (only tested with faked providers) and the host reachable from outside were not tested live.

## The agent is part of the app

There is no separate agent to start and no pairing on the computer that runs Nexus Connect. The app watches for Roblox every 2 seconds. When Roblox is running (also when it was already running at startup) the agent starts by itself; when Roblox has been closed for about 6 seconds it stops; when Roblox returns it starts again. It stops when you quit the app and cannot run twice (a lock file stops a second copy). A crash or a lost connection is retried with a growing delay (3 to 60 seconds). The state (Waiting for Roblox, Starting, Running, Problem) shows in the small control window and in Settings, This computer.

Because it trusts the local machine, the local agent serves the owner's broadcasts only. A user who plays on another PC still uses a pairing code (Settings, Agent on another computer). A copy that joined someone else's server asks for that pairing code once in its control window.

The agent remembers Roblox for a few seconds after a missed scan and falls back to finding the game window by process.

## Pasting the command

With auto-paste on, the default command is pasted in three steps: `message broadcast ` (with the trailing space), `@all ` (with the trailing space), then your message. The agent never presses Enter, so you still confirm the command in the game. If a paste fails, the whole command is left on the clipboard. A custom command template that is not of the form `<word> <word> @<target> <message>` is pasted as one piece, and with auto-paste off the whole command is just copied. Whether Emergency Hamburg accepts it is not verified.

## Signing up

New accounts are open by default, so anyone can sign in with Discord. The owner can close sign-up in Settings; an owner who closed it earlier must switch the toggle back on.

## Startup animation

On launch the app plays a borderless, fullscreen intro (1920x1080, 60 fps, 11.8 s, with sound) before the main window opens, while the services start behind it. It is played by Edge or Chrome in kiosk mode with its own profile, sized to the screen with `object-fit: cover`, so it fills any resolution or aspect ratio without borders or a title bar. Esc, Space, Enter or a click skips it, and the launcher closes it itself after 13.3 s. Set `NEXUS_NO_INTRO=1` to skip it. Order: animation, services start, update check, Roblox detection, agent auto-start, main window (nothing blocks the window).

The master (`standalone/assets/intro/startup.mp4`) is rendered by `tools/startup-animation/render.py` from `logo.json` (the vector-traced logo, source image `logo-source.jpg`): `python render.py full out.mp4`, preview frames with `python render.py stills 6.3 8.9`. The sound is an original synthesised track from `sound.py` (`python sound.py out.wav`), mixed in with ffmpeg. The website copy `frontend/public/startup.mp4` is the silent 1280x720 version and is skipped inside the app.


## Layout and media

The app has a left sidebar (Home, Broadcast, History, Settings; the profile, theme switch and connection status sit at the bottom). On a phone the sidebar becomes a bottom bar. Home greets you and links to Broadcast, History, Settings and "Resume last broadcast".

The pictures, videos and the GIF in `frontend/public/media/` are original, generated by `tools/media/make_media.py` (needs opencv-python-headless, pillow and numpy). Run it again to remake them.

## Achievements and themes

There are 13 achievements (Settings has the themes and an About section; the Achievements page appears in the sidebar after the first unlock). They are stored per account in MongoDB (`achievements`, `eggProgress`), so they survive restarts and updates. The server decides what counts: the agent-only ones (Ghost in the Machine, Beyond the Application) are sent by the agent over its existing WebSocket, and the final secret is checked server-side.

| Achievement | How to unlock | Theme |
| --- | --- | --- |
| First Contact | Click the logo 7 times in a row | Golden Nexus |
| Retro Revival | Type `retro` outside a text field | Retro Revival |
| The Konami Secret | Up Up Down Down Left Right Left Right B A | none |
| Curious Explorer | Click the version number in About 10 times | none |
| Developer's Access | Type `dev` outside a text field | none |
| The Hidden Frequency | With Dark selected, click the theme selector 5 times | Nexus Aurora |
| Ghost in the Machine | Click the agent's connection status 3 times while connected | Ghost Protocol |
| The Forgotten Message | Hold the copyright line in About for 5 seconds | none |
| The Matrix | Shift+Alt+N, then Shift+Alt+E, then Shift+Alt+O | Matrix |
| Digital Archaeologist | Click the faint dot next to the copyright line in About | Legacy |
| Beyond the Application | Click the sidebar status pill 4 times and the agent title 5 times | Beyond |
| Digital Time Traveller | Open the oldest Version history entry, then click the original logo | Nostalgia |
| The Final Secret | Collect the first 11 above (not Time Traveller), read the symbols, enter the code | none |

Christmas and Normal are always available. Locked themes cannot be selected, and the server refuses to save one that is not unlocked.

The Nostalgia theme uses the original Nexus logo (`frontend/public/archive/nexus-original.jpg`) and the navy, magenta and blue from it. There is no screenshot of the old interface in the project, so its top navigation and dashboard are a simple reconstruction, not a copy. The text of the final message (`FINAL_MESSAGE` in `frontend/src/eggs/Overlays.tsx`) and the forgotten message are placeholders to edit.
=======
- Real email delivery, Google/Discord sign-in and the host reachable from outside were not tested live.

## Agent on the same computer

When Nexus Connect runs on the computer where you play, the desktop agent connects by itself. Start it and nothing else is needed: no pairing code and no password. It retries until the server is up. Because it trusts the local machine, it serves the owner's broadcasts only. A broadcaster who plays on another PC still uses a pairing code (Settings, Agent pairing).

The agent remembers Roblox for a few seconds after a missed scan and falls back to finding the game window by process, so brief detection gaps no longer show "not found".

## Signing up

New accounts are open by default, so anyone can sign in with Google or Discord without linking first. The owner can close sign-up in Settings; an owner who closed it earlier must switch the toggle back on.

## Startup animation

The intro (`frontend/public/startup.mp4`) is rendered by `tools/startup-animation/render.py` from `logo.json` (vector-traced logo). Run `python render.py full out.mp4` for the 1920x1080, 60 fps master, or `python render.py stills 6.3 8.9` for preview frames. It has no sound track yet.
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
