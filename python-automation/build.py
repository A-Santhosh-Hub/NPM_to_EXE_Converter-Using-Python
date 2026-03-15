#!/usr/bin/env python3
"""
NPM Project → Windows Desktop EXE Converter
Python Automation Engine v1.0
Developed By Santhosh A
"""

import os
import sys
import json
import shutil
import subprocess
import time
import platform
import re
from pathlib import Path
from datetime import datetime

# ─────────────────────────────────────────────
#  ANSI Colors for terminal output
# ─────────────────────────────────────────────
class Colors:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    DIM     = "\033[2m"

def banner():
    print(f"""
{Colors.CYAN}{Colors.BOLD}
╔══════════════════════════════════════════════════════════╗
║        NPM PROJECT → WINDOWS .EXE CONVERTER             ║
║              Production Build Engine v1.0               ║
║                                                          ║
║              Developed By Santhosh A                     ║
╚══════════════════════════════════════════════════════════╝
{Colors.RESET}""")

def log(level, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    icons = {
        "info":    f"{Colors.BLUE}[INFO]{Colors.RESET}",
        "success": f"{Colors.GREEN}[✓ OK]{Colors.RESET}",
        "warn":    f"{Colors.YELLOW}[WARN]{Colors.RESET}",
        "error":   f"{Colors.RED}[ERR ]{Colors.RESET}",
        "step":    f"{Colors.MAGENTA}[STEP]{Colors.RESET}",
        "build":   f"{Colors.CYAN}[BUILD]{Colors.RESET}",
    }
    icon = icons.get(level, f"[{level.upper()}]")
    print(f"{Colors.DIM}{ts}{Colors.RESET} {icon} {msg}")

def separator(title=""):
    width = 60
    if title:
        pad = (width - len(title) - 2) // 2
        print(f"\n{Colors.DIM}{'─'*pad} {Colors.CYAN}{Colors.BOLD}{title}{Colors.RESET}{Colors.DIM} {'─'*pad}{Colors.RESET}\n")
    else:
        print(f"\n{Colors.DIM}{'─'*width}{Colors.RESET}\n")

# ─────────────────────────────────────────────
#  Configuration
# ─────────────────────────────────────────────
ROOT_DIR        = Path(__file__).parent.parent.resolve()
INPUT_DIR       = ROOT_DIR / "input-project"
ELECTRON_DIR    = ROOT_DIR / "electron-runtime"
OUTPUT_DIR      = ROOT_DIR / "output"
BUILD_TOOLS_DIR = ROOT_DIR / "build-tools"
LOGS_DIR        = ROOT_DIR / "logs"
TEMP_DIR        = ROOT_DIR / ".build-temp"

MAX_RETRIES = 3

# ─────────────────────────────────────────────
#  Utility helpers
# ─────────────────────────────────────────────
def run_cmd(cmd, cwd=None, env=None, capture=False, label=""):
    """Run a shell command with retry logic and streaming output."""
    attempt = 0
    while attempt < MAX_RETRIES:
        attempt += 1
        if label:
            log("build", f"{label} (attempt {attempt}/{MAX_RETRIES})")
        try:
            if capture:
                result = subprocess.run(
                    cmd, shell=True, cwd=str(cwd) if cwd else None,
                    capture_output=True, text=True, env=env
                )
                return result.returncode, result.stdout, result.stderr
            else:
                result = subprocess.run(
                    cmd, shell=True, cwd=str(cwd) if cwd else None, env=env
                )
                if result.returncode == 0:
                    return result.returncode, "", ""
                if attempt < MAX_RETRIES:
                    log("warn", f"Command failed (exit {result.returncode}), retrying in 3s...")
                    time.sleep(3)
                else:
                    return result.returncode, "", ""
        except Exception as e:
            log("error", f"Exception running command: {e}")
            if attempt >= MAX_RETRIES:
                return 1, "", str(e)
            time.sleep(2)
    return 1, "", "Max retries exceeded"

def check_tool(name, cmd="--version"):
    """Check if a CLI tool is available."""
    code, out, _ = run_cmd(f"{name} {cmd}", capture=True)
    return code == 0

def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)

def write_log(name, content):
    ensure_dir(LOGS_DIR)
    log_file = LOGS_DIR / f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    log_file.write_text(content, encoding="utf-8")
    return log_file

# ─────────────────────────────────────────────
#  Step 1: Prerequisites Check
# ─────────────────────────────────────────────
def check_prerequisites():
    separator("PREREQUISITES CHECK")
    ok = True

    tools = [
        ("node",  "node --version",  "Node.js"),
        ("npm",   "npm --version",   "NPM"),
    ]

    for tool, cmd, label in tools:
        code, out, _ = run_cmd(cmd, capture=True)
        if code == 0:
            version = out.strip().splitlines()[0] if out.strip() else "unknown"
            log("success", f"{label}: {version}")
        else:
            log("error", f"{label} not found — please install it and retry")
            ok = False

    if platform.system() != "Windows":
        log("warn", "Running on non-Windows system. EXE packaging will be cross-compiled.")
        log("info", "Install Wine + electron-builder for cross-compilation if needed.")

    if not ok:
        sys.exit(1)

# ─────────────────────────────────────────────
#  Step 2: Validate Input Project
# ─────────────────────────────────────────────
def validate_input_project():
    separator("PROJECT VALIDATION")

    # Allow override via CLI arg
    project_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else INPUT_DIR

    if not project_dir.exists():
        log("error", f"Input project not found at: {project_dir}")
        log("info",  f"Place your NPM project in: {INPUT_DIR}")
        log("info",  "Or run:  python build.py /path/to/your/project")
        sys.exit(1)

    pkg_path = project_dir / "package.json"
    if not pkg_path.exists():
        log("error", "No package.json found — not a valid NPM project")
        sys.exit(1)

    try:
        with open(pkg_path, "r", encoding="utf-8") as f:
            pkg = json.load(f)
    except json.JSONDecodeError as e:
        log("error", f"package.json is malformed: {e}")
        sys.exit(1)

    app_name    = pkg.get("name", "MyApplication")
    app_version = pkg.get("version", "1.0.0")
    app_desc    = pkg.get("description", "Desktop Application")

    # Detect project type
    deps    = pkg.get("dependencies", {})
    dev_deps = pkg.get("devDependencies", {})
    all_deps = {**deps, **dev_deps}
    scripts  = pkg.get("scripts", {})

    project_type = "vanilla"
    if "react" in all_deps or "react-dom" in all_deps:
        project_type = "react"
    elif "vue" in all_deps:
        project_type = "vue"
    elif "vite" in all_deps or "@vitejs/core" in all_deps:
        project_type = "vite"
    elif "webpack" in all_deps or "webpack-cli" in all_deps:
        project_type = "webpack"
    elif "next" in all_deps:
        project_type = "next"

    # Detect build script
    build_script = None
    for candidate in ["build", "build:prod", "dist", "compile"]:
        if candidate in scripts:
            build_script = candidate
            break

    # Detect build output directory
    build_output = None
    for candidate in ["dist", "build", "out", "public", ".next", "www"]:
        if (project_dir / candidate).exists():
            build_output = candidate
            break
    if not build_output and build_script:
        build_output = "dist"  # default assumption

    log("success", f"Project:     {app_name} v{app_version}")
    log("info",    f"Type:        {project_type.upper()}")
    log("info",    f"Description: {app_desc}")
    log("info",    f"Build script: npm run {build_script}" if build_script else "Build script: [none found — static project]")
    log("info",    f"Build output: /{build_output}" if build_output else "Build output: [will use project root]")

    return {
        "dir":          project_dir,
        "pkg":          pkg,
        "name":         app_name,
        "version":      app_version,
        "description":  app_desc,
        "type":         project_type,
        "build_script": build_script,
        "build_output": build_output or ".",
        "scripts":      scripts,
    }

# ─────────────────────────────────────────────
#  Step 3: Install Dependencies
# ─────────────────────────────────────────────
def install_project_deps(project):
    separator("INSTALLING PROJECT DEPENDENCIES")
    project_dir = project["dir"]
    nm = project_dir / "node_modules"

    if nm.exists():
        log("info", "node_modules already exists — running npm ci for clean install")
        code, _, err = run_cmd("npm ci --prefer-offline", cwd=project_dir,
                               label="npm ci", capture=True)
        if code != 0:
            log("warn", "npm ci failed, falling back to npm install")
            code, _, err = run_cmd("npm install", cwd=project_dir,
                                   label="npm install")
    else:
        log("info", "Installing dependencies...")
        code, _, err = run_cmd("npm install", cwd=project_dir,
                               label="npm install")

    if code != 0:
        log("error", "Dependency installation failed")
        write_log("npm-install", err)
        sys.exit(1)

    log("success", "Dependencies installed")

# ─────────────────────────────────────────────
#  Step 4: Build the Web Project
# ─────────────────────────────────────────────
def build_web_project(project):
    separator("BUILDING WEB PROJECT")
    project_dir  = project["dir"]
    build_script = project["build_script"]

    if not build_script:
        log("info", "No build script detected — using project as-is (static project)")
        return

    log("build", f"Running: npm run {build_script}")
    env = os.environ.copy()
    env["NODE_ENV"] = "production"
    env["GENERATE_SOURCEMAP"] = "false"
    env["INLINE_RUNTIME_CHUNK"] = "false"

    code, out, err = run_cmd(
        f"npm run {build_script}",
        cwd=project_dir,
        env=env,
        label=f"npm run {build_script}",
        capture=True
    )

    write_log("npm-build", out + "\n--- STDERR ---\n" + err)

    if code != 0:
        log("error", "Web project build failed")
        log("error", "See logs/ for detailed output")
        # Print last 20 lines for quick diagnosis
        lines = (out + err).splitlines()
        for line in lines[-20:]:
            print(f"    {Colors.RED}{line}{Colors.RESET}")
        sys.exit(1)

    log("success", "Web project built successfully")

    # Verify output
    output_path = project_dir / project["build_output"]
    if not output_path.exists() or not any(output_path.iterdir()):
        log("warn", f"Build output directory '{project['build_output']}' appears empty")
    else:
        files = list(output_path.rglob("*"))
        size  = sum(f.stat().st_size for f in files if f.is_file())
        log("info", f"Build output: {len(files)} files, {size//1024} KB")

# ─────────────────────────────────────────────
#  Step 5: Prepare Electron Runtime
# ─────────────────────────────────────────────
def prepare_electron_runtime(project):
    separator("PREPARING ELECTRON RUNTIME")
    ensure_dir(TEMP_DIR)

    # Copy electron-runtime template
    electron_src = ELECTRON_DIR
    electron_dest = TEMP_DIR / "electron-app"

    if electron_dest.exists():
        shutil.rmtree(electron_dest)

    shutil.copytree(str(electron_src), str(electron_dest))
    log("success", "Electron runtime template copied")

    # Copy built web project into electron-app/webapp
    webapp_dest = electron_dest / "webapp"
    if webapp_dest.exists():
        shutil.rmtree(webapp_dest)

    project_dir   = project["dir"]
    build_output  = project["build_output"]
    source_path   = project_dir / build_output if build_script_exists(project) else project_dir

    shutil.copytree(str(source_path), str(webapp_dest),
                    ignore=shutil.ignore_patterns(
                        "node_modules", ".git", ".env*",
                        "*.log", ".DS_Store"
                    ))

    file_count = len(list(webapp_dest.rglob("*")))
    log("success", f"Web assets copied ({file_count} items)")

    # Write electron package.json with project metadata
    electron_pkg = {
        "name":        sanitize_name(project["name"]),
        "version":     project["version"],
        "description": project["description"],
        "main":        "src/main.js",
        "scripts": {
            "start":   "electron .",
            "dist":    "electron-builder --win --x64",
            "dist:portable": "electron-builder --win portable"
        },
        "build": {
            "appId":       f"com.desktop.{sanitize_name(project['name'])}",
            "productName": project["name"],
            "directories": {
                "output": str(OUTPUT_DIR)
            },
            "win": {
                "target": [
                    {"target": "nsis",     "arch": ["x64"]},
                    {"target": "portable", "arch": ["x64"]}
                ],
                "icon": "assets/icon.ico"
            },
            "nsis": {
                "oneClick":               False,
                "allowToChangeInstallationDirectory": True,
                "createDesktopShortcut":  True,
                "createStartMenuShortcut": True,
                "shortcutName":          project["name"]
            },
            "files": [
                "src/**/*",
                "preload/**/*",
                "webapp/**/*",
                "assets/**/*",
                "node_modules/**/*",
                "package.json"
            ],
            "compression": "maximum",
            "asar": True,
            "asarUnpack": [
                "webapp/assets/videos/**/*"
            ]
        },
        "dependencies": {},
        "devDependencies": {
            "electron":         "^28.0.0",
            "electron-builder": "^24.0.0"
        }
    }

    pkg_path = electron_dest / "package.json"
    with open(pkg_path, "w", encoding="utf-8") as f:
        json.dump(electron_pkg, f, indent=2)

    log("success", "Electron package.json configured")

    # Patch main.js with actual app title
    main_js = electron_dest / "src" / "main.js"
    if main_js.exists():
        content = main_js.read_text(encoding="utf-8")
        content = content.replace("__APP_NAME__", project["name"])
        content = content.replace("__APP_VERSION__", project["version"])
        main_js.write_text(content, encoding="utf-8")
        log("success", "main.js patched with app metadata")

    return electron_dest

def build_script_exists(project):
    return project.get("build_script") is not None

def sanitize_name(name):
    return re.sub(r'[^a-z0-9\-]', '-', name.lower()).strip('-')

# ─────────────────────────────────────────────
#  Step 6: Install Electron Dependencies
# ─────────────────────────────────────────────
def install_electron_deps(electron_dest):
    separator("INSTALLING ELECTRON DEPENDENCIES")
    log("info", "Installing Electron + electron-builder (this may take a few minutes)...")

    env = os.environ.copy()
    env["ELECTRON_MIRROR"] = "https://npmmirror.com/mirrors/electron/"

    code, out, err = run_cmd(
        "npm install --prefer-offline",
        cwd=electron_dest,
        env=env,
        label="npm install (electron)",
        capture=True
    )

    if code != 0:
        log("warn", "Offline install failed, trying online...")
        code, out, err = run_cmd(
            "npm install",
            cwd=electron_dest,
            env=env,
            label="npm install (electron online)"
        )
        if code != 0:
            log("error", "Electron dependency installation failed")
            write_log("electron-install", out + err)
            sys.exit(1)

    log("success", "Electron dependencies installed")

# ─────────────────────────────────────────────
#  Step 7: Package EXE
# ─────────────────────────────────────────────
def package_exe(electron_dest, project):
    separator("PACKAGING WINDOWS EXECUTABLE")
    ensure_dir(OUTPUT_DIR)

    log("build", "Running electron-builder — this will take 2–5 minutes...")
    log("info",  "Packaging target: Windows x64 NSIS Installer + Portable EXE")

    env = os.environ.copy()
    env["CSC_IDENTITY_AUTO_DISCOVERY"] = "false"  # Skip code signing
    env["DEBUG"] = "electron-builder"

    code, out, err = run_cmd(
        f"npx electron-builder --win --x64 --config.directories.output={OUTPUT_DIR}",
        cwd=electron_dest,
        env=env,
        label="electron-builder",
        capture=True
    )

    write_log("electron-builder", out + "\n--- STDERR ---\n" + err)

    if code != 0:
        log("warn", "NSIS build failed, trying portable EXE...")
        code, out, err = run_cmd(
            f"npx electron-builder --win portable --x64 --config.directories.output={OUTPUT_DIR}",
            cwd=electron_dest,
            env=env,
            label="electron-builder portable",
            capture=True
        )
        write_log("electron-builder-portable", out + "\n--- STDERR ---\n" + err)

        if code != 0:
            log("error", "EXE packaging failed. Check logs/ for details.")
            sys.exit(1)

    # Verify output
    exe_files = list(OUTPUT_DIR.glob("**/*.exe"))
    if not exe_files:
        log("error", "No .exe found in output/")
        sys.exit(1)

    log("success", f"EXE generated: {len(exe_files)} file(s)")
    return exe_files

# ─────────────────────────────────────────────
#  Step 8: Final Report
# ─────────────────────────────────────────────
def final_report(project, exe_files, start_time):
    separator("BUILD COMPLETE")
    elapsed = time.time() - start_time

    print(f"""
{Colors.GREEN}{Colors.BOLD}  ██████╗  ██████╗ ███╗   ██╗███████╗██╗
  ██╔══██╗██╔═══██╗████╗  ██║██╔════╝██║
  ██║  ██║██║   ██║██╔██╗ ██║█████╗  ██║
  ██║  ██║██║   ██║██║╚██╗██║██╔══╝  ╚═╝
  ██████╔╝╚██████╔╝██║ ╚████║███████╗██╗
  ╚═════╝  ╚═════╝ ╚═╝  ╚═══╝╚══════╝╚═╝{Colors.RESET}
""")

    log("success", f"Application:  {project['name']} v{project['version']}")
    log("success", f"Build time:   {elapsed:.1f} seconds")
    log("success", f"Output dir:   {OUTPUT_DIR}")
    print()

    for exe in exe_files:
        size_mb = exe.stat().st_size / (1024 * 1024)
        print(f"  {Colors.CYAN}📦  {exe.name}{Colors.RESET}  ({size_mb:.1f} MB)")

    print(f"""
{Colors.DIM}  The generated .exe is fully self-contained.
  No Node.js or external dependencies required on target machine.
  Developed By Santhosh A — https://a-santhosh-hub.github.io/in/{Colors.RESET}
""")

# ─────────────────────────────────────────────
#  MAIN ENTRY POINT
# ─────────────────────────────────────────────
def main():
    start_time = time.time()
    banner()

    check_prerequisites()
    project      = validate_input_project()
    install_project_deps(project)
    build_web_project(project)
    electron_dest = prepare_electron_runtime(project)
    install_electron_deps(electron_dest)
    exe_files    = package_exe(electron_dest, project)
    final_report(project, exe_files, start_time)

if __name__ == "__main__":
    main()
