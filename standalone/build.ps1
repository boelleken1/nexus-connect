param(
    [string]$MongodUrl = "",
    [string]$MongoSeries = "7.0",
    [string]$Version = "0.1.0"
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

Write-Host "Stamping version $Version"
Set-Content -Path (Join-Path $repo "backend\app\version.py") -Value ("VERSION = `"" + $Version + "`"") -Encoding ascii

Write-Host "1/5 Building the website"
Push-Location frontend
npm ci
npm run build
Pop-Location

Write-Host "2/5 Fetching the MongoDB server"
$vendor = Join-Path $repo "standalone\vendor\mongod"
if (-not (Test-Path (Join-Path $vendor "mongod.exe"))) {
    if (-not $MongodUrl) {
        $feed = Invoke-RestMethod "https://downloads.mongodb.org/current.json"
        $match = $feed.versions | Where-Object { $_.version -like "$MongoSeries.*" -and $_.version -notmatch "rc|alpha|beta" } | Select-Object -First 1
        $entry = $match.downloads | Where-Object { $_.target -eq "windows" -and $_.arch -eq "x86_64" -and $_.edition -eq "base" } | Select-Object -First 1
        if (-not $entry) { throw "Could not find a Windows MongoDB $MongoSeries download in the release feed. Pass -MongodUrl." }
        $MongodUrl = $entry.archive.url
    }
    Write-Host "Downloading $MongodUrl"
    $zip = Join-Path $env:TEMP "mongodb.zip"
    Invoke-WebRequest $MongodUrl -OutFile $zip
    $extract = Join-Path $env:TEMP "mongodb-extract"
    if (Test-Path $extract) { Remove-Item $extract -Recurse -Force }
    Expand-Archive $zip -DestinationPath $extract
    New-Item -ItemType Directory -Force $vendor | Out-Null
    $binary = Get-ChildItem $extract -Recurse -Filter mongod.exe | Select-Object -First 1
    if (-not $binary) { throw "mongod.exe was not found in the download" }
    Copy-Item $binary.FullName $vendor
    $license = Get-ChildItem $extract -Recurse -Filter LICENSE-Community.txt | Select-Object -First 1
    if ($license) { Copy-Item $license.FullName $vendor }
}

Write-Host "3/5 Building the app (PyInstaller, one folder)"
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt -r desktop-agent\requirements.txt -r standalone\requirements-app.txt pyinstaller==6.11.1
$repoUrl = ""
if ($env:GITHUB_REPOSITORY) { $repoUrl = "https://github.com/" + $env:GITHUB_REPOSITORY }
if ($repoUrl) { Set-Content -Path (Join-Path $repo "standalone\assets\update-repo.txt") -Value $repoUrl -Encoding ascii }
python -m PyInstaller --noconfirm --clean --distpath dist --workpath build standalone\nexus_server.spec

Write-Host "4/5 Installing the Velopack packer (vpk)"
dotnet tool update -g vpk
$env:PATH = "$env:PATH;$env:USERPROFILE\.dotnet\tools"

Write-Host "5/5 Packing the installer and update files"
$releases = Join-Path $repo "Releases"
New-Item -ItemType Directory -Force $releases | Out-Null
if ($repoUrl) {
    try { vpk download github --repoUrl $repoUrl --outputDir $releases } catch { Write-Host "No earlier release to download (first release or offline). Continuing." }
}
vpk pack --packId NexusConnectApp --packTitle "Nexus Connect" --packVersion $Version --packDir (Join-Path $repo "dist\NexusConnect") --mainExe NexusConnect.exe --icon (Join-Path $repo "standalone\assets\nexus.ico") --outputDir $releases
Write-Host "Done. The installer and update files are in the Releases folder."
