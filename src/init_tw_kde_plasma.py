#!/usr/bin/env python3
# ------------------------------------------------------------------------------------------------------------------------------
# Init-TW-KDE-Plasma v3.5.1 (Capability-Aware Package Verification, Fixed Packman URL, Summary List Bug & DBus User Restart)
# openSUSE Tumbleweed KDE Plasma Post-Install Initializer.
# Author: Trodskovich (Updated)
# Requires python3-newt, newt, and python3-PyYAML (or python313-PyYAML) preinstalled. Run as ROOT.
# ------------------------------------------------------------------------------------------------------------------------------

import os
import sys
import pwd
import subprocess

# 1. Enforce Dependency Checks Before Importing Third-Party Libraries
missing_deps = []
try:
    import yaml
except ImportError:
    missing_deps.append("python3-PyYAML")

try:
    from snack import SnackScreen, GridForm, ButtonBar, Textbox, CheckboxTree, snackArgs
except ImportError:
    missing_deps.append("python3-newt")

if missing_deps:
    print(f"\033[91mError: Missing dependencies. Please run: sudo zypper in {' '.join(missing_deps)}\033[0m")
    sys.exit(1)

# Enforce Root Execution
if os.geteuid() != 0:
    print("\033[91mError: This script must be run as root (sudo).\033[0m")
    sys.exit(1)

subprocess.call(["clear"])


class blkColors:
    Header = "\033[95m"
    Blue = "\033[94m"
    Green = "\033[92m"
    Warning = "\033[93m"
    Error = "\033[91m"
    EndC = "\033[0m"
    Bold = "\033[1m"
    Underline = "\033[4m"


CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "packages.yaml")

try:
    with open(CONFIG_FILE, "r") as f:
        packages = yaml.safe_load(f) or {}
except FileNotFoundError:
    print(f"\033[91mError: Configuration file '{CONFIG_FILE}' not found.\033[0m")
    sys.exit(1)
except yaml.YAMLError as e:
    print(f"\033[91mError: '{CONFIG_FILE}' contains YAML syntax errors:\n{e}\033[0m")
    sys.exit(1)

invalid_packages_tracker = []


def get_target_user():
    """Reliably resolves the non-root desktop user even when invoked via sudo or su -."""
    real_user = os.environ.get("SUDO_USER")
    if not real_user or real_user == "root":
        try:
            real_user = os.getlogin()
        except Exception:
            real_user = None

    if not real_user or real_user == "root":
        for user in pwd.getpwall():
            if 1000 <= user.pw_uid < 60000 and os.path.isdir(user.pw_dir):
                return user.pw_name
        return "root"
    return real_user


def welcome():
    screen = SnackScreen()
    bb = ButtonBar(screen, (("Continue", "continue"), ("Cancel", "cancel")))
    tb = Textbox(
        65,
        4,
        "Python Script to Initialize New openSUSE Tumbleweed Installation,\nlike Installing Applications, Enabling & Starting Services, \nand Performing Distribution Update.",
    )
    g = GridForm(screen, "TW-Init - by Trodskovich", 1, 4)
    g.add(tb, 0, 2)
    g.add(bb, 0, 3, growx=1)
    result = g.runOnce()
    screen.finish()
    return bb.buttonPressed(result)


def add_repo():
    screen = SnackScreen()
    bb = ButtonBar(screen, (("Add", "add"), ("Cancel", "cancel")))
    tb = Textbox(
        52,
        5,
        "Multimedia Applications and Codecs require the Packman Repository to work correctly.\nDo you want to add the Packman repo now?",
        0,
        1,
    )
    g = GridForm(screen, "Packman Repo", 1, 4)
    g.add(tb, 0, 2)
    g.add(bb, 0, 3, growx=1)
    result = g.runOnce()
    screen.finish()
    return bb.buttonPressed(result)


def select_packages():
    screen = SnackScreen()
    ct = CheckboxTree(height=20, scroll=1)

    package_list = packages.get("Packages", {})

    for idx, key in enumerate(package_list):
        ct.append(key)
        if package_list[key]:
            for val in package_list[key]:
                ct.addItem(val, (idx, snackArgs["append"]))
                ct.setEntryValue(val)

    bb = ButtonBar(screen, (("Next", "next"), ("Cancel", "cancel")))
    g = GridForm(screen, "Packages", 1, 4)
    g.add(ct, 0, 2)
    g.add(bb, 0, 3, growx=1)

    result = g.runOnce()
    screen.finish()

    if bb.buttonPressed(result) == "cancel":
        return "cancel", []

    category_headers = set(package_list.keys())
    selected_list = [item for item in ct.getSelection() if item not in category_headers]

    if not selected_list:
        return "next", []

    screen = SnackScreen()
    bb = ButtonBar(screen, (("Next", "next"), ("Cancel", "cancel")))
    tb = Textbox(
        80,
        10,
        "The packages selected to install are:\n\n" + ", ".join(selected_list),
        1,
        1,
    )
    g = GridForm(screen, "Selected Packages", 1, 4)
    g.add(tb, 0, 2)
    g.add(bb, 0, 3, growx=1)

    conf_result = g.runOnce()
    screen.finish()
    return bb.buttonPressed(conf_result), selected_list


def is_pkg_installed(pkg):
    """Checks both exact RPM package name and virtual capabilities (Provides)."""
    exact = subprocess.call(["rpm", "-q", pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if exact == 0:
        return True
    provides = subprocess.call(["rpm", "-q", "--whatprovides", pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return provides == 0


def is_pkg_available(pkg):
    """Checks if an exact package name or virtual capability exists in enabled repos."""
    exact = subprocess.call(
        ["zypper", "--non-interactive", "info", pkg],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if exact == 0:
        return True
    provides = subprocess.call(
        ["zypper", "--non-interactive", "se", "--provides", "--match-exact", pkg],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return provides == 0


def verify_packages(requested_list):
    """Filters out already installed packages/capabilities and skips missing ones instead of crashing."""
    global invalid_packages_tracker
    invalid_packages_tracker = []

    print(blkColors.Blue + "\nChecking local system and validating package choices...\n" + blkColors.EndC)

    needed_packages = [pkg for pkg in requested_list if not is_pkg_installed(pkg)]

    if not needed_packages:
        return True, []

    valid_packages = []
    for pkg in needed_packages:
        if is_pkg_available(pkg):
            valid_packages.append(pkg)
        else:
            invalid_packages_tracker.append(pkg)

    if invalid_packages_tracker:
        print(blkColors.Warning + "\n[WARNING] The following package(s) were not found online and will be SKIPPED:" + blkColors.EndC)
        for missing in invalid_packages_tracker:
            print(f"  ⚠ {missing:<30} [{blkColors.Warning}SKIPPED / NOT IN REPO{blkColors.EndC}]")
        print("")

    return True, valid_packages


def mod_services():
    services_dict = packages.get("Services", {})
    if services_dict:
        print(blkColors.Blue + "\nManaging systemd service structures...\n" + blkColors.EndC)
        for service_name, action in services_dict.items():
            systemd_cmd = ["systemctl"] + str(action).split() + [str(service_name)]
            print(f"  [systemd] Execution: {' '.join(systemd_cmd)}")
            subprocess.call(systemd_cmd)

    print(blkColors.Green + "✓ All Service States applied successfully.\n" + blkColors.EndC)
    return True



def mod_conf():
    print(blkColors.Blue + "\nExecuting generic system configuration mods...\n" + blkColors.EndC)

    mods = packages.get("System_Mods", {})
    real_user = get_target_user()

    user_cmds = mods.get("User_Commands", [])
    if user_cmds:
        for cmd in user_cmds:
            formatted_cmd = cmd.replace("{USER}", real_user)
            print(f"  Running User Mods: {formatted_cmd}")
            subprocess.call(formatted_cmd, shell=True)

    root_cmds = mods.get("Root_Commands", [])
    if root_cmds:
        for cmd in root_cmds:
            print(f"  Running Root Mods: {cmd}")
            subprocess.call(cmd, shell=True)
    return True


def tune_pipewire():
    print(blkColors.Blue + "\nTuning PipeWire Audio Server for Low-Latency & Pro Codecs...\n" + blkColors.EndC)

    os.makedirs("/etc/pipewire", exist_ok=True)

    if not os.path.exists("/etc/pipewire/pipewire.conf") and os.path.exists("/usr/share/pipewire/pipewire.conf"):
        subprocess.call(["cp", "/usr/share/pipewire/pipewire.conf", "/etc/pipewire/"])

    if os.path.exists("/etc/pipewire/pipewire.conf"):
        subprocess.call([
            "sed", "-i",
            "s/#default.clock.rate          = 48000/default.clock.rate          = 48000/g",
            "/etc/pipewire/pipewire.conf",
        ])
        subprocess.call([
            "sed", "-i",
            r"s/#default.clock.allowed-rates  = \[ 48000 \]/default.clock.allowed-rates  = [ 48000 96000 ]/g",
            "/etc/pipewire/pipewire.conf",
        ])
        subprocess.call([
            "sed", "-i",
            "s/#default.clock.min-quantum   = 32/default.clock.min-quantum   = 64/g",
            "/etc/pipewire/pipewire.conf",
        ])

    real_user = get_target_user()
    if real_user != "root":
        subprocess.call(
            ["systemctl", "--user", "-M", f"{real_user}@", "restart", "pipewire", "pipewire-pulse", "wireplumber"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    print(blkColors.Green + "✓ PipeWire Pro-Audio tuning matrix applied successfully.\n" + blkColors.EndC)
    return True


def dup():
    screen = SnackScreen()
    bb = ButtonBar(screen, (("Yes", "yes"), ("No", "no")))
    tb = Textbox(
        70,
        4,
        "It's recommended to run the Distribution Update after Initialization.\nDo you want to run Distribution Update after Initialization?",
    )
    g = GridForm(screen, "Distribution Update", 1, 4)
    g.add(tb, 0, 2)
    g.add(bb, 0, 3, growx=1)
    result = g.runOnce()
    screen.finish()
    return bb.buttonPressed(result)


def print_summary(requested_packages, packman_added):
    """Verifies actual system environment states and prints out a deployment report card."""
    global invalid_packages_tracker
    print("\n" + "=" * 60)
    print(blkColors.Bold + blkColors.Header + "          TW-INIT POST-INSTALL SUMMARY REPORT          " + blkColors.EndC)
    print("=" * 60)

    packman_status = (
        f"{blkColors.Green}ACTIVE{blkColors.EndC}"
        if packman_added
        else f"{blkColors.Warning}SKIPPED / NOT ADDED{blkColors.EndC}"
    )
    print(f"Packman Repository : [{packman_status}]")

    print("\n" + blkColors.Bold + "Package Status Check:" + blkColors.EndC)
    print("-" * 30)

    total_requested = len(requested_packages) + len(invalid_packages_tracker)

    if total_requested == 0:
        print("No new packages were queued for installation.")
    else:
        success_count = 0

        for pkg in requested_packages:
            if not pkg.strip():
                continue
            if is_pkg_installed(pkg):
                print(f"  ✓ {pkg:<30} [{blkColors.Green}SUCCESS{blkColors.EndC}]")
                success_count += 1
            else:
                print(f"  ✗ {pkg:<30} [{blkColors.Error}FAILED{blkColors.EndC}]")

        for pkg in invalid_packages_tracker:
            print(f"  ⚠ {pkg:<30} [{blkColors.Warning}NOT IN REPO{blkColors.EndC}]")

        print("-" * 30)
        print(f"Total Progress: {success_count}/{total_requested} Packages Configured.")
    print("=" * 60 + "\n")


def init():
    if welcome() == "cancel":
        print(blkColors.Error + "\nTW-Init Cancelled\n" + blkColors.EndC)
        return

    pkad = add_repo()
    inpk, selected_packages = select_packages()
    chkdup = dup()

    # 1. Handle Repository Configuration
    packman_success = False
    if pkad == "add":
        repo_check = subprocess.call(
            ["zypper", "lr", "packman"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if repo_check == 0:
            print(blkColors.Green + "\nPackman Repo already exists.\n" + blkColors.EndC)
            packman_success = True
        else:
            repo_err = subprocess.call([
                "zypper", "--gpg-auto-import-keys", "ar", "-cfp", "90",
                "https://ftp.gwdg.de/pub/linux/packman/suse/openSUSE_Tumbleweed/",
                "packman",
            ])
            if repo_err == 0:
                print(blkColors.Green + "\nPackman Repo Added\n" + blkColors.EndC)
                packman_success = True
            else:
                print(blkColors.Error + "\nFailed to add Packman Repo\n" + blkColors.EndC)
    else:
        print(blkColors.Warning + "\nPackman Repo Skipped\n" + blkColors.EndC)

    print(blkColors.Blue + "\nRefreshing Repos...\n" + blkColors.EndC)
    subprocess.call(["zypper", "--gpg-auto-import-keys", "refresh"])

    # 2. Install Selected Packages
    actual_install_list = []
    if inpk == "cancel" or not selected_packages:
        print(blkColors.Warning + "\nPackage Selection Skipped or Cancelled\n" + blkColors.EndC)
    else:
        status, valid_pkg_list = verify_packages(selected_packages)

        if status and not valid_pkg_list:
            print(blkColors.Green + "✓ No new packages need downloading (All active options already configured).\n" + blkColors.EndC)
        else:
            print(blkColors.Blue + "Installing Validated Packages...\n" + blkColors.EndC)
            subprocess.call(["zypper", "--non-interactive", "in"] + valid_pkg_list)
            actual_install_list = valid_pkg_list

    # 3. Setup Services and Configurations
    mod_services()
    mod_conf()
    tune_pipewire()

    # 4. Final Sweeping Global Vendor Change Update
    if chkdup == "no":
        print(blkColors.Warning + "\nDistribution Update Cancelled\n" + blkColors.EndC)
    else:
        print(blkColors.Blue + "\nStarting Distribution Update & Vendor Migration...\n" + blkColors.EndC)
        subprocess.call(["zypper", "--non-interactive", "dup", "-l", "--allow-vendor-change"])
        print(blkColors.Green + "\nDistribution Update Complete\n" + blkColors.EndC)

    # 5. Output the visual summary card to the console
    print_summary(actual_install_list, packman_success)


if __name__ == "__main__":
    init()
