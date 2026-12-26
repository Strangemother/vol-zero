#!/usr/bin/env python3
"""Prepare the platform toolchain, build the kernel, and run it in QEMU."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
WINDOWS_FIRST_TIME_PROMPT = (
    PROJECT_ROOT / "tools" / "static" / "windows-first-time.txt"
)
sys.path.insert(0, str(PROJECT_ROOT))

from tools.nim import ensure_nim


PACKAGES = [
    "build-essential",
    "git",
    "curl",
    "xorriso",
    "qemu-system-x86",
    "gdisk",
    "mtools",
]

REQUIRED_COMMANDS = [
    "make",
    "cc",
    "ld",
    "git",
    "curl",
    "xorriso",
    "qemu-system-x86_64",
]


def run(command: list[str], *, env: dict[str, str] | None = None) -> None:
    print(f"+ {' '.join(command)}", flush=True)
    subprocess.run(command, check=True, env=env)


def apt_prefix() -> list[str]:
    if os.geteuid() == 0:
        return []
    if shutil.which("sudo") is None:
        raise RuntimeError("sudo is required to install packages when not running as root")
    return ["sudo"]


def install_packages() -> None:
    prefix = apt_prefix()
    run(prefix + ["apt-get", "update"])
    run(prefix + ["apt-get", "install", "-y", *PACKAGES])


def verify_commands() -> None:
    missing = [command for command in REQUIRED_COMMANDS if shutil.which(command) is None]
    if missing:
        raise RuntimeError("Missing commands after installation: " + ", ".join(missing))


def run_windows_wsl_setup() -> int:
    powershell = shutil.which("pwsh") or shutil.which("powershell")
    if powershell is None:
        print(
            "PowerShell was not found. See docs/windows-wsl.md for the "
            "Windows setup.",
            file=sys.stderr,
        )
        return 1

    script = PROJECT_ROOT / "tools" / "windows" / "ensure-wsl.ps1"
    command = [
        powershell,
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
    ]
    print(f"+ {' '.join(command)}", flush=True)
    try:
        return subprocess.run(command, check=False).returncode
    except OSError as error:
        print(f"Could not start the WSL setup helper: {error}", file=sys.stderr)
        return 1


def main() -> int:
    os.chdir(PROJECT_ROOT)

    if sys.platform == "win32":
        try:
            prompt = WINDOWS_FIRST_TIME_PROMPT.read_text(encoding="utf-8")
        except OSError as error:
            print(
                f"Could not read {WINDOWS_FIRST_TIME_PROMPT}: {error}",
                file=sys.stderr,
            )
            return 1
        setup_result = run_windows_wsl_setup()
        if setup_result != 0:
            print(
                "Automatic WSL setup did not complete. Follow "
                "docs/windows-wsl.md for the manual steps.",
                file=sys.stderr,
            )
        sys.stderr.write(prompt)
        sys.stderr.flush()
        return 1

    print("Installing build and QEMU dependencies...", flush=True)
    install_packages()

    print("Checking the configured toolchain...", flush=True)
    verify_commands()
    ensure_nim()

    environment = os.environ.copy()
    environment.setdefault("HOST_CC", "cc")
    qemu_flags = ["-m", "2G", "-display", "none", "-monitor", "none", "-serial", "stdio"]

    print("Building the kernel and bootable ISO...", flush=True)
    run(["make", "all"], env=environment)

    print("Starting QEMU. Press Ctrl+C to stop the intentionally halted kernel.", flush=True)
    run(["make", "run", "QEMUFLAGS=" + " ".join(qemu_flags)], env=environment)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        raise SystemExit(130)
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(f"\nBootstrap failed: {error}", file=sys.stderr)
        raise SystemExit(1)
