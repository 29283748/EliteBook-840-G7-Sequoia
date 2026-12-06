"""Populate the EliteBook Sequoia EFI using upstream GitHub release archives."""
import io
import json
import os
import platform
import secrets
import uuid
import plistlib
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OC = ROOT / "EFI/OC"
RELEASES = [
    ("acidanthera/OpenCorePkg", "1.0.4", r"OpenCore-1\.0\.4-RELEASE\.zip", []),
    ("acidanthera/Lilu", "1.7.1", r".*-RELEASE\.zip", ["Lilu"]),
    ("acidanthera/VirtualSMC", "1.3.6", r".*-RELEASE\.zip", ["VirtualSMC", "SMCBatteryManager", "SMCProcessor"]),
    ("acidanthera/WhateverGreen", "1.7.0", r".*-RELEASE\.zip", ["WhateverGreen"]),
    ("acidanthera/AppleALC", "1.9.5", r".*-RELEASE\.zip", ["AppleALC"]),
    ("acidanthera/NVMeFix", "1.1.2", r".*-RELEASE\.zip", ["NVMeFix"]),
    ("VoodooI2C/VoodooI2C", "v2.9.1", r".*-RELEASE\.zip", ["VoodooI2C", "VoodooI2CHID"]),
    ("acidanthera/VoodooPS2", "2.3.7", r".*-RELEASE\.zip", ["VoodooPS2Controller"]),
    ("OpenIntelWireless/itlwm", "v2.3.0", r"itlwm_v2\.3\.0_stable\.kext\.zip", ["itlwm"]),
]

def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "EliteBook-Sequoia-EFI"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()

def assemble(temp):
    live = OC / "config.plist"
    source_config = live if live.exists() else ROOT / "config.template.plist"
    config = plistlib.loads(source_config.read_bytes())
    for repo, tag, pattern, bundles in RELEASES:
        release = json.loads(download(f"https://api.github.com/repos/{repo}/releases/tags/{tag}"))
        asset, = [a for a in release["assets"] if re.fullmatch(pattern, a["name"], re.I)]
        print("Fetching", asset["name"], flush=True)
        folder = temp / repo.split("/")[1]
        with zipfile.ZipFile(io.BytesIO(download(asset["browser_download_url"]))) as archive:
            archive.extractall(folder)
        if not bundles:
            for name in ("BOOT/BOOTx64.efi", "OC/OpenCore.efi", "OC/Drivers/OpenRuntime.efi"):
                source = next(p for p in folder.rglob("*") if p.as_posix().lower().endswith("/x64/efi/" + name.lower()))
                target = OC.parent / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            binary = {"Linux":"ocvalidate.linux", "Darwin":"ocvalidate", "Windows":"ocvalidate.exe"}[platform.system()]
            validator = next(folder.rglob(binary))
            validator.chmod(0o700)
            if not live.exists():
                name = {"Linux": "macserial.linux", "Darwin": "macserial", "Windows": "macserial.exe"}[platform.system()]
                macserial = next(folder.rglob(name))
                macserial.chmod(0o700)
                identity = config["PlatformInfo"]["Generic"]
                pair = subprocess.check_output(
                    [str(macserial), "-m", identity["SystemProductName"], "-n", "1"], text=True
                ).strip().split("|")
                serial, board = (value.strip() for value in pair)
                if len(serial) != 12 or len(board) != 17:
                    raise ValueError("Unexpected macserial output")
                identity.update(SystemSerialNumber=serial, MLB=board, SystemUUID=str(uuid.uuid4()).upper(),
                                ROM=bytes([2]) + secrets.token_bytes(5))
        for bundle in bundles:
            source = next(p for p in folder.rglob(bundle + ".kext") if (p / "Contents/Info.plist").is_file() and "__MACOSX" not in p.parts)
            shutil.copytree(source, OC / "Kexts" / source.name, dirs_exist_ok=True)
    for entry in config["Kernel"]["Add"]:
        kext = OC / "Kexts" / entry["BundlePath"]
        info = plistlib.loads((kext / entry["PlistPath"]).read_bytes())
        executable = info.get("CFBundleExecutable")
        entry["ExecutablePath"] = "Contents/MacOS/" + executable if executable else ""
        if executable and not (kext / entry["ExecutablePath"]).is_file():
            raise FileNotFoundError(kext / entry["ExecutablePath"])
    candidate = temp / "config.plist"
    candidate.write_bytes(plistlib.dumps(config, sort_keys=False))
    subprocess.run([str(validator), str(candidate)], check=True)
    with tempfile.NamedTemporaryFile(dir=OC, delete=False) as target:
        target.write(candidate.read_bytes())
    os.replace(target.name, live)
    print("Validated EFI folder:", OC.parent)

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        assemble(Path(work))
