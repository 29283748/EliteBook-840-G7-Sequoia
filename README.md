# macOS Sequoia on the HP EliteBook 840 G7

OpenCore 1.0.4 configuration for macOS Sequoia 15.x on an HP EliteBook 840 G7, board 8723, with an Intel Core i7-10510U. **Hardware boot testing is pending.** The configuration parses and the supplied ACPI tables pass checksum checks. A successful build also runs the matching OpenCore validator. That check covers configuration errors. Booting the installer and testing devices are separate steps.

## Build the EFI

Use Python 3.8 or newer on a computer that can reach GitHub and run the OpenCore release utilities for its operating system. The repository includes the configuration template, seven ACPI tables, HfsPlus.efi, and a USB map. The build downloads the pinned OpenCore and kext releases listed in assemble.py.

1. Clone or download this repository and open a terminal in its root directory.
2. Run the command below. On Windows, use `py -3 assemble.py`.
3. Wait for **Validated EFI folder**. The resulting `EFI/` directory is the folder to copy to your installer USB.

```sh
python3 assemble.py
```

On a fresh clone the builder uses OpenCore's macserial to generate a MacBookPro16,2 identity. Later builds reuse the existing EFI/OC/config.plist, including its identity and local edits. To reuse an identity from a previous installation, securely copy its four PlatformInfo → Generic identity values into a local copy of config.template.plist saved as EFI/OC/config.plist before building. Keep a private backup of that file. Git ignores it and the downloaded release artifacts. Make shared configuration changes in config.template.plist.

## Make the installer and boot it

1. Back up the target disk and its current EFI folder. For the first test, use a spare USB for the installer and a spare disk for the macOS destination. Record the original firmware settings. If Windows uses BitLocker, have its recovery key available before changing firmware settings.
2. Create a **macOS Sequoia 15.x** installer. A full installer created on a Mac avoids depending on wireless access during setup. A recovery installer needs a network connection, so have a macOS-compatible USB Ethernet adapter available. [Installer USB guide](https://dortania.github.io/OpenCore-Install-Guide/installer-guide/)
3. Mount the USB's FAT32 EFI System Partition. Copy the assembled EFI folder to its root. Verify that the partition contains `EFI/BOOT/BOOTx64.efi`, `EFI/OC/OpenCore.efi`, and `EFI/OC/config.plist`. An extra nested EFI directory prevents firmware from finding the loader.
4. In HP firmware setup (Esc, then F10), enable UEFI boot and USB boot and disable firmware Secure Boot for this unsigned loader. Use the HP one-time boot menu (Esc, then F9) to select the USB's UEFI entry.
5. In OpenCore, select the Sequoia installer. Use Disk Utility's **Show All Devices** view to confirm the destination by model and capacity. If erasing a spare destination, choose GUID Partition Map and APFS. Erasing deletes its contents.
6. Continue booting from the same USB through the installation restarts. Select **macOS Installer** while that entry is present and the installed Sequoia volume when setup finishes. Keep the USB available until repeat boots and your required devices work.

## Hardware checks

| Component | Configuration and first test |
| --- | --- |
| Intel UHD graphics, 8086:9b41 | WhateverGreen and the Comet Lake framebuffer settings. Check the internal display, acceleration, brightness, and external displays. |
| Realtek ALC285 | AppleALC layout 11. Test speakers, headphone switching, and microphone separately. |
| Samsung MZVLQ512HALU-000H1 NVMe | NVMeFix is included. Internal SSD detection and stability are unverified. If setup stalls at storage initialization, test with a separate supported drive. |
| Intel wireless | itlwm requires HeliPort after installation. Download it before the first boot if Wi-Fi is your only connection. Bluetooth support is outside this configuration. [HeliPort releases](https://github.com/OpenIntelWireless/HeliPort/releases) |
| Keyboard and touchpad | VoodooPS2 and VoodooI2C are configured. Test typing, clicking, and gestures. Keep a USB keyboard and mouse handy during installation. |
| USB and power | The USB map uses this machine's reported firmware port addresses. Verify both USB-A ports at USB 2 and USB 3 speeds, USB-C in both orientations, webcam, battery reporting, sleep, and wake. |

## Troubleshooting

- **Build stops during a download.** Check access to api.github.com and GitHub release downloads, then rerun the builder. Use the EFI only after validation succeeds.
- **USB absent from the HP boot menu.** Check UEFI boot, firmware Secure Boot, and the EFI partition layout in step 3.
- **Installer missing in OpenCore.** Press Space to show auxiliary entries. Confirm the installer is Sequoia and the USB contains the installer files as well as the EFI partition.
- **Boot stalls.** Verbose boot is enabled. Photograph the last screen, record the Sequoia point release and firmware version, and check the failing stage in the [OpenCore troubleshooting guide](https://dortania.github.io/OpenCore-Install-Guide/troubleshooting/troubleshooting.html).
- **Return to your existing OS.** Remove the test USB and select the original OS from the HP boot menu. Restore any firmware settings it requires.

## Sources

The EliteBook ACPI tables, HFS driver, and model-specific settings derive from the [EliteBook G7 EFI, tag 11.2.3](https://github.com/adrianjagielak/HP-Elitebook-850-G7-Hackintosh/tree/11.2.3). The Sequoia configuration uses the [OpenCore 1.0.4 schema and utilities](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.4). The builder records each kext's upstream project and exact version in its RELEASES list.
