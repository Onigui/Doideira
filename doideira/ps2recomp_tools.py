"""Instalação local da revisão do PS2Recomp usada pelo Doideira."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


SOURCE_URL = "https://github.com/ran-j/PS2Recomp.git"
REVISION = "ccc1655f4fe015b1615eb1a5d63e15acf6d69561"
TOOL_NAMES = ("ps2_analyzer", "ps2_recomp")
EXE = ".exe" if os.name == "nt" else ""
DEFAULT_CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache")) / "Doideira"
CACHE_VERSION = "v1"


class RecompileError(ValueError):
    """Não foi possível preparar ou recompilar a entrada de PS2."""


def run_logged(command: list[str], directory: Path, log: Path, env: dict | None = None) -> None:
    with log.open("ab") as stream:
        result = subprocess.run(command, cwd=directory, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RecompileError(f"{Path(command[0]).name} terminou com código {result.returncode}. Consulte {log}.")


def build_environment() -> dict:
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join((str(Path(sys.executable).parent), env.get("PATH", "")))
    if os.name == "nt":
        # Vale para o Git iniciado pelo CMake e seus submódulos, sem alterar o Git do usuário.
        index = int(env.get("GIT_CONFIG_COUNT", "0"))
        env.update({f"GIT_CONFIG_KEY_{index}": "core.longpaths", f"GIT_CONFIG_VALUE_{index}": "true"})
        env["GIT_CONFIG_COUNT"] = str(index + 1)
    return env


def prepare_tools(cache: Path) -> Path:
    cache = cache.expanduser().resolve()
    installed = cache / "ps2recomp" / CACHE_VERSION / REVISION
    if installed.is_dir():
        if not all((installed / file).is_file() for file in ["source.json", *(name + EXE for name in TOOL_NAMES)]):
            raise RecompileError(f"Instalação incompleta do PS2Recomp em {installed}. Use outro cache.")
        return installed

    env = build_environment()
    git = shutil.which("git", path=env["PATH"])
    cmake = shutil.which("cmake", path=env["PATH"])
    if not git or not cmake:
        raise RecompileError("A instalação do PS2Recomp precisa de Git, CMake e um compilador C++20.")
    installed.parent.mkdir(parents=True, exist_ok=True)
    # Manter o build fora do cache evita caminhos muito longos em dependências do Windows.
    with tempfile.TemporaryDirectory(prefix="d2-") as work, tempfile.TemporaryDirectory(
        prefix="ps2recomp-", dir=installed.parent
    ) as staging:
        workspace = Path(work)
        bundle = Path(staging) / "tools"
        bundle.mkdir()
        with tempfile.NamedTemporaryFile(prefix="ps2recomp-", suffix=".log", dir=cache, delete=False) as file:
            log = Path(file.name)
        print(f"Preparando PS2Recomp {REVISION[:12]}. Log: {log}", file=sys.stderr, flush=True)
        source = workspace / "src"
        build = workspace / "build"
        compiler_options = workspace / "windows.cmake"
        compiler_options.write_text("if(MINGW)\n  add_link_options(-static)\nendif()\n", encoding="ascii")
        commands = [
            [git, "init", "--quiet", str(source)],
            [git, "-C", str(source), "fetch", "--depth=1", SOURCE_URL, REVISION],
            [git, "-C", str(source), "checkout", "--quiet", "--detach", "FETCH_HEAD"],
            [
                cmake, "-S", str(source), "-B", str(build), "-DCMAKE_BUILD_TYPE=Debug",
                "-DPS2X_BUILD_RUNTIME=OFF", "-DPS2X_BUILD_STUDIO=OFF", "-DPS2X_BUILD_TEST=OFF",
                f"-DCMAKE_PROJECT_PS2RetroX_INCLUDE={compiler_options.as_posix()}",
                "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded$<$<CONFIG:Debug>:Debug>",
            ],
            [cmake, "--build", str(build), "--config", "Debug", "--parallel", "4", "--target", *TOOL_NAMES],
        ]
        for command in commands:
            run_logged(command, workspace, log, env)
        for module, name in zip(("ps2xAnalyzer", "ps2xRecomp"), TOOL_NAMES, strict=True):
            binary = build / module / (name + EXE)
            if not binary.is_file():
                binary = build / module / "Debug" / (name + EXE)
            if not binary.is_file():
                raise RecompileError(f"Build não gerou {name}. Consulte {log}.")
            packaged = bundle / binary.name
            shutil.copy2(binary, packaged)
            probe_env = {**env, "PATH": os.defpath} if os.name == "nt" else env
            probe = subprocess.run([str(packaged)], cwd=workspace, env=probe_env, capture_output=True)
            if probe.returncode not in (0, 1) or not (probe.stdout or probe.stderr):
                raise RecompileError(f"O executável {name} não iniciou após o build. Consulte {log}.")
        shutil.copy2(source / "LICENSE", bundle / "LICENSE")
        shutil.copy2(log, bundle / "build.log")
        (bundle / "source.json").write_text(
            json.dumps({"repository": SOURCE_URL, "revision": REVISION}, indent=2) + "\n", encoding="utf-8"
        )
        try:
            bundle.rename(installed)
        except OSError:
            if not all((installed / (name + EXE)).is_file() for name in TOOL_NAMES):
                raise
        log.unlink()
    return installed
