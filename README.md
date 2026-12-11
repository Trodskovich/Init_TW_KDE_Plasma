# Init-TW-KDE-Plasma 
## openSUSE Tumbleweed KDE Plasma Post-Install Initializer

[![Platform](https://img.shields.io/badge/Platform-openSUSE%20Tumbleweed-73BA25?logo=opensuse&logoColor=white)](https://get.opensuse.org/tumbleweed/)
[![Desktop](https://img.shields.io/badge/Desktop-KDE%20Plasma%206-1D99F3?logo=kde&logoColor=white)](https://kde.org/plasma-desktop/)
[![Language](https://img.shields.io/badge/Language-Python%203-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

An interactive, text-based **TUI (Text User Interface) deployment utility** designed for field technicians and power users to instantly initialize fresh openSUSE Tumbleweed KDE Plasma desktop installations. Driven entirely by an external YAML configuration profile, it streamlines software installation, enables systemd timers, configures antivirus protection, and tunes pro-audio environments.

---

## ⚡ Quick Start

Open a terminal or switch to a text-only TTY, install the lightweight TUI runtime dependencies, and run the initializer as **root**:

```bash
sudo zypper in -y git python3-newt newt python3-PyYAML && \
git clone https://github.com/Trodskovich/Init_TW_KDE_Plasma.git && \
cd Init_TW_KDE_Plasma/src && \
sudo python3 init_tw_kde_plasma.py
```

---

## 🛠️ Features & Architecture

* **Interactive TUI Flow:** Uses a responsive `newt`/`snack` menu framework that functions smoothly over native, text-only TTY consoles as well as desktop terminal emulators.
* **Completely Data-Driven:** Zero hardcoded package arrays or system commands. Software lists, shell preferences, and systemd units are isolated inside a clean `packages.yaml` profile.
* **Capability-Aware Package Validation:** Checks both exact RPM names and virtual capabilities (`--whatprovides`), cross-references choices against live repository metadata, skips deprecated or unavailable packages gracefully, and completes installation without aborting.
* **Targeted Vendor Migration:** Adds the Packman mirror at priority `90` and executes a controlled distribution upgrade (`zypper dup --allow-vendor-change`) to switch multimedia codecs cleanly without compromising core system stability.
* **Pro-Audio & Antivirus Setup:** Deploys a custom PipeWire low-latency matrix (`48000`/`96000` Hz clock rates, `64` min-quantum) and enables ClamAV antivirus daemons (`clamd`) and automated signature updates (`freshclam.timer`).
* **Technician Scorecard Report:** Prints a structured console summary report at the end of execution to verify Packman status and confirm every queued package installed cleanly.

---

## 🤷 Why Not Ansible?

While Ansible excels at managing large-scale server fleets or headless cloud infrastructure, it is a heavy fit for **walk-up, on-site desktop deployments**:
1. **Zero Bootstrap Overhead:** Ansible requires pre-installing control frameworks, collections, and SSH configurations on a freshly imaged workstation. `Init-TW-Python3` runs natively with three lightweight system packages.
2. **Interactive Client Customization:** Desktop users have varying software needs. The visual checkbox tree lets you toggle categories or individual apps on the spot before committing changes.

---

## 📂 Configuration Mapping (`packages.yaml`)

All deployment behavior is controlled in `packages.yaml` alongside the script:

```yaml
# Software categories displayed in the TUI checkbox tree
Packages:
  Multimedia_Codecs:
    - ffmpeg
    - gstreamer-plugins-libav
    - vlc-codecs
  Multimedia_Applications:
    - vlc
    - obs-studio
    - kdenlive

# Shell and post-install commands ({USER} resolves to the primary non-root desktop user)
System_Mods:
  User_Commands:
    - "chsh -s /usr/bin/fish {USER}"
  Root_Commands:
    - "chsh -s /usr/bin/fish root"
    - "freshclam"

# Systemd units and actions (split automatically into systemctl arguments)
Services:
  clamd: "enable --now"
  freshclam.timer: "enable --now"
```

---

## 📊 Deployment Summary Example

When initialization completes, the console outputs a post-install verification report:

```text
============================================================
          TW-INIT POST-INSTALL SUMMARY REPORT          
============================================================
Packman Repository : [ACTIVE]

Package Status Check:
------------------------------
  ✓ ffmpeg                         [SUCCESS]
  ✓ vlc                            [SUCCESS]
  ✓ obs-studio                     [SUCCESS]
  ⚠ deprecated-pkg                 [NOT IN REPO]
------------------------------
Total Progress: 3/4 Packages Configured.
============================================================
```

---

## ⚖️ License

GNU General Public License v3.0. See `LICENSE` for more information.
