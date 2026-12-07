from pathlib import Path

root = Path(SPECPATH).parent

a = Analysis(
    [str(root / "nexus_agent" / "__main__.py")],
    pathex=[str(root)],
    datas=[(str(root / "nexus_agent" / "assets"), "nexus_agent/assets")],
    hiddenimports=["nexus_agent.platform.windows"],
    excludes=["pytest", "numpy", "PIL"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="NexusConnectAgent",
    console=False,
    icon=str(root / "nexus_agent" / "assets" / "nexus.ico"),
    upx=False,
)
