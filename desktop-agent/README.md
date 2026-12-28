# Nexus Connect Desktop Agent (Windows 10/11)

Prepares broadcasts for Emergency Hamburg on your own PC. **It never runs a command for you.** You paste and run it in the game, then confirm in the agent.

## What it does

<<<<<<< HEAD
1. Connect the agent. Inside the Nexus Connect app it starts by itself when Roblox runs, with no pairing. The standalone agent exe needs this: on the website open Settings, Agent on another computer, press **Get a pairing code** (any user) and type the code into the agent. This works for Discord and Google accounts, which have no password. The code is needed only the first time: the agent then remembers this computer (the key is stored on this PC, encrypted for your Windows user, and kept 90 days from the last use). Press **Sign out** in the agent to forget the computer. Disabling the account stops it too. Accounts with a password can still sign in with it via "Use a password instead". The agent gets its own token that cannot call the web API.
=======
1. Connect the agent. On the website open Settings, Desktop agent pairing, press **Get a pairing code** (broadcaster or higher) and type the code into the agent. This works for Google and Discord accounts, which have no password. The code is needed only the first time: the agent then remembers this computer (the key is stored on this PC, encrypted for your Windows user, and kept 90 days from the last use). Press **Sign out** in the agent to forget the computer. Lowering or disabling the account's role stops it too. Accounts with a password can still sign in with it via "Use a password instead". The agent gets its own token that cannot call the web API.
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

**Roblox not detected?** Press **Check Roblox** in the agent. It lists the windows it sees and why each one did or did not match. The agent only reads window titles, window classes and process names. It never touches the game.
2. When you press Run on a broadcast, the backend checks your role and the command setting and that your agent is online, then pushes a job over `/ws/agent`.
3. The agent claims it, checks that a Roblox window exists, and shows a 10 second countdown with a **Cancel** button. Cancelling in the window or in the web app stops the job immediately and nothing is copied.
4. After the countdown it copies the command to the clipboard and brings Roblox to the front. The broadcast shows as **prepared**, not sent.
5. You open the EH command panel, paste, run it, and click **I ran it**. The broadcast is then stored as sent by you (`agent-operator`). **Discard** cancels it.
6. Your previous clipboard text is restored afterwards, but only if the clipboard still holds the command.

## Safety behavior

- Jobs are bound to your user and this agent id. Stale, duplicate, foreign or jobs whose command setting changed are refused by the backend, and the agent ignores job ids it has already handled.
- Connection loss before the command is copied cancels the job. Closing the agent during the countdown cancels it. Closing it after the command was copied marks it failed with an "unknown outcome" note.
- If the agent crashes, the next start fails any job it left half-way (`agent_restarted`) so nothing is silently re-sent.
- No injection, memory access or anti-cheat interaction. It reads window titles and process names, uses the clipboard, and optionally sends keyboard input.

## What stays manual

- Opening the EH command panel, pasting, and pressing Enter. The agent never presses Enter.
- Confirming that the command ran. Nexus Connect cannot see inside the game.
- Knowing that EH is the experience you are in. The agent only sees a Roblox window titled "Roblox".

Two options are **off by default** and unverified against the real game:

- "Send a paste keystroke" sends Ctrl+V to the foreground window if it is the Roblox window.
- "Command panel hotkey" (for example `ctrl+shift+p`) is pressed before the paste. Only ctrl, shift, alt and one key are allowed. Enter, the Windows key, Delete and Backspace are rejected. Use it only if EH really has such a hotkey. Nexus Connect does not know of one.

## Run from source (Windows)

```
cd desktop-agent
pip install -r requirements.txt
python -m nexus_agent
```

## Build the .exe

<<<<<<< HEAD
On Windows with Python 3.12: `powershell -File packaging\build.ps1`, output `dist\NexusConnectAgent.exe`. The `.exe` is unsigned, so SmartScreen may warn.
=======
On Windows with Python 3.12: `powershell -File packaging\build.ps1`, output `dist\NexusConnectAgent.exe`. The repo also has `.github/workflows/build-agent.yml`, which builds it on a Windows runner. The `.exe` is unsigned, so SmartScreen may warn.
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

Settings and the agent id are stored in `%APPDATA%\NexusConnectAgent`, logs in `agent.log` there. Passwords are never stored.

## Tests

```
pip install -r requirements.txt pytest ruff
pip install -r ../backend/requirements.txt mongomock-motor
python -m pytest
```

The tests start the real backend (with an in-memory database) and drive the real controller, API client and WebSocket with a fake game window, clipboard and UI. They cover the happy path, cancel, web cancel, missing game, clipboard and focus failures, duplicates, cross-user isolation, restart recovery, reconnect, shutdown, auth and disabled accounts.

## Not verified

The Windows code (window search, focus, clipboard, SendInput) and the packaged `.exe` have only been compile- and import-checked on Linux. They have not been run on Windows or against Roblox/EH. Test the countdown, focus and clipboard on your PC before relying on it. Windows restricts which app may take the foreground, so focus can fail; the command is then still on the clipboard and the window says so.
