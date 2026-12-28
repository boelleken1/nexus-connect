# Why antivirus flags Nexus Connect, and what to do about it

Edge SmartScreen, Windows Defender and Bitdefender flag the installer because it matches three things they treat as risky:

1. It is not code-signed. An unsigned program from a publisher nobody has heard of gets a warning by default. This is the biggest cause.
2. It is a PyInstaller program. Many real viruses are built the same way, so scanners are suspicious of the packaging itself.
3. The agent copies text to the clipboard, brings a window to the front and sends a paste keystroke. Scanners watch for exactly that behaviour.

The app does nothing hidden. The source is in this repository, and the agent never presses Enter and never touches the game's memory.

## What is already done

- UPX compression is off (it triggers many scanners).
- The program has a proper name, description and version in its file properties.
- The installer is built by GitHub Actions from the public source.

## What actually removes the warnings

1. Sign the program. Options: SignPath Foundation (free signing for open source projects, apply on their site), or a paid Microsoft Artifact Signing / code signing certificate. Signed builds still need a little time to build reputation with SmartScreen.
2. Report each build as a false positive:
   - Microsoft: upload the installer at https://www.microsoft.com/wdsi/filesubmission and choose "I believe this file is safe".
   - Bitdefender: use their false positive submission form on bitdefender.com.
3. Keep the same file name and publisher between releases so reputation carries over.

Until then, people who trust the source can still install: Edge "Keep", then "Show more" and "Keep anyway"; Defender "More info" then "Run anyway". Never turn off antivirus for it.
