# How to update Nexus Connect on GitHub

<<<<<<< HEAD
Updating means: change the code, bump nothing by hand, push, tag a new version, wait for GitHub to build the release, and everyone with the installed app gets the update by itself. Your repository is `boelleken1/nexus-connect`.
=======
Updating means: change the code, bump nothing by hand, push, tag a new version, wait for GitHub to build the installer, and everyone with the app gets an Update banner. Your repository is `boelleken1/nexus-connect`.
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

## One-time check

- Settings, Actions, General: Workflow permissions set to "Read and write permissions".
<<<<<<< HEAD
- The repository must be public, because the app reads the releases without a login.
=======
- In the app, Settings, Updates: repository `boelleken1/nexus-connect`.
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

## Every update

Open a terminal (cmd or PowerShell) in the project folder.

1. See what changed:
   `git status`
2. Add and save the changes:
   `git add -A`
   `git commit -m "Describe what you changed"`
3. Upload them:
   `git push`
4. Pick the next version number. Versions count up and are never reused: after `v0.1.0` use `v0.1.1` for a small fix, `v0.2.0` for a bigger change.
5. Tag and upload the tag (this starts the build):
   `git tag v0.1.1`
   `git push origin v0.1.1`
6. On GitHub open the **Actions** tab and the `build-installer` run. It takes roughly 10 to 20 minutes. Green check means it worked. The workflow stamps the version from the tag, so you do not edit `version.py`.
<<<<<<< HEAD
7. Open **Releases**. The new release should contain `NexusConnectApp-win-Setup.exe` and files ending in `.nupkg` and `releases.win.json`. If it is only a draft, press Publish.
8. Installed copies check a few seconds after they start, and Settings, This computer, has Check for updates. The app downloads the update itself (with progress) and shows Restart to update; your data in `%LOCALAPPDATA%\NexusConnect` is kept. Installs made with the old Inno installer must be reinstalled once with the new setup file.
=======
7. Open **Releases**. The new release should contain `NexusConnectSetup.exe`. If it is only a draft, press Publish.
8. Within about an hour (the server caches GitHub for an hour) the app shows the Update banner. Press Update, run the downloaded installer, and your data is kept.
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

## If something goes wrong

- Build is red: open the failed step in Actions and read the last lines. Fix, push, then tag a **new** version. Do not reuse the old tag.
- Banner never appears: check the repository name in Settings, Updates, that the release is published (not draft or pre-release), and that its version is higher than the installed one.
- Wrong tag pushed: delete the release on GitHub, then `git tag -d v0.1.1` and `git push origin :refs/tags/v0.1.1`, and use the next number instead.
- The installer is unsigned, so Windows shows a SmartScreen warning. On a school computer it can be blocked by the school's rules, and that is for the school to change.
