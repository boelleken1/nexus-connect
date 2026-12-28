import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH).parent
vendor = root / "standalone" / "vendor" / "mongod"

datas = [
    (str(root / "frontend" / "dist"), "web"),
    (str(root / "standalone" / "assets"), "assets"),
]
if vendor.exists():
    datas.append((str(vendor), "mongod"))

hidden = []
for package in ("app", "uvicorn", "websockets", "motor", "pymongo", "cryptography"):
    hidden += collect_submodules(package)
<<<<<<< HEAD
hidden += ["bcrypt", "jwt", "httpx", "multipart", "velopack", "tkinter", "updater", "shell", "control", "intro"]
hidden += collect_submodules("nexus_agent")
=======
hidden += ["bcrypt", "jwt", "httpx", "multipart"]
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
if os.environ.get("NEXUS_BUNDLE_MOCK") == "1":
    hidden += collect_submodules("mongomock") + ["mongomock_motor"]

a = Analysis(
    [str(root / "standalone" / "launcher.py")],
<<<<<<< HEAD
    pathex=[str(root / "backend"), str(root / "desktop-agent"), str(root / "standalone")],
=======
    pathex=[str(root / "backend")],
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    datas=datas,
    hiddenimports=hidden,
    excludes=["pytest", "numpy", "PIL"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NexusConnect",
    console=False,
    icon=str(root / "standalone" / "assets" / "nexus.ico"),
    upx=False,
<<<<<<< HEAD
    version=str(root / "standalone" / "assets" / "version_info.txt"),
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
)
coll = COLLECT(exe, a.binaries, a.datas, name="NexusConnect", upx=False)
