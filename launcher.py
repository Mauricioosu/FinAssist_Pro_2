import logging
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests
from tqdm import tqdm

logger = logging.getLogger(__name__)

OLLAMA_INSTALLER_URL = "https://ollama.com/download/OllamaSetup.exe"

MODEL_NAME = "llama3:8b"
OLLAMA_URL = "http://localhost:11434"


def is_ollama_installed() -> bool:
    """Check whether the Ollama executable is available."""

    return shutil.which("ollama") is not None


def is_server_running() -> bool:
    """Check whether the local Ollama server is available."""

    try:
        response = requests.get(
            OLLAMA_URL,
            timeout=2,
        )
        return response.status_code == 200

    except requests.RequestException:
        return False


def download_file(url: str, filename: str) -> None:
    """Download a file with progress and HTTP validation."""

    destination = Path(filename)
    temporary_file = destination.with_suffix(destination.suffix + ".part")

    try:
        with requests.get(
            url,
            stream=True,
            timeout=(10, 60),
        ) as response:
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))

            with (
                temporary_file.open("wb") as file,
                tqdm(
                    desc=filename,
                    total=total_size,
                    unit="iB",
                    unit_scale=True,
                    unit_divisor=1024,
                ) as progress,
            ):
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        file.write(chunk)
                        progress.update(len(chunk))

        temporary_file.replace(destination)

    finally:
        temporary_file.unlink(missing_ok=True)


def install_ollama() -> None:
    """Install Ollama on supported operating systems."""

    if platform.system() != "Windows":
        print("⚠️ Instale o Ollama seguindo as instruções oficiais:")
        print("https://ollama.com/download")
        sys.exit(1)

    installer = Path("OllamaSetup.exe").resolve()

    try:
        print("⬇️ Baixando instalador oficial do Ollama...")

        download_file(
            OLLAMA_INSTALLER_URL,
            str(installer),
        )

        print("🚀 Iniciando instalação do Ollama...")

        subprocess.run(
            [str(installer)],
            check=True,
        )

        if not is_ollama_installed():
            print("Reinicie o terminal ou o computador para atualizar o PATH.")
            sys.exit(1)

    except (
        requests.RequestException,
        OSError,
        ValueError,
        subprocess.SubprocessError,
    ):
        logger.error("Ollama installation failed.")
        sys.exit(1)

    finally:
        try:
            installer.unlink(missing_ok=True)

        except OSError:
            logger.warning("Could not remove the installer.")


def start_ollama_server() -> None:
    """Start Ollama and wait until the server is ready."""

    if is_server_running():
        return

    print("🔄 Iniciando servidor Ollama...")

    creation_flags = (
        subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0
    )

    try:
        subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
        )

    except OSError:
        logger.error("Could not start Ollama server.")
        sys.exit(1)

    deadline = time.monotonic() + 30

    while time.monotonic() < deadline:
        if is_server_running():
            print("✅ Servidor Ollama disponível.")
            return

        time.sleep(1)

    logger.error("Ollama server startup timed out.")
    sys.exit(1)


def check_and_pull_model() -> None:
    """Ensure the configured AI model is available."""

    print(f"🧠 Verificando modelo {MODEL_NAME}...")

    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            check=True,
        )

        installed_models = {
            line.split()[0] for line in result.stdout.splitlines()[1:] if line.strip()
        }

        if MODEL_NAME in installed_models:
            print("✅ Modelo IA já está pronto.")
            return

    except (
        OSError,
        UnicodeError,
        subprocess.SubprocessError,
    ):
        logger.error("Could not list installed Ollama models.")
        sys.exit(1)

    print(f"⬇️ Baixando modelo {MODEL_NAME}...")

    try:
        subprocess.run(
            ["ollama", "pull", MODEL_NAME],
            check=True,
        )

        print("✅ Download da IA concluído!")

    except (OSError, subprocess.SubprocessError):
        logger.error("Ollama model download failed.")
        sys.exit(1)


def main() -> None:
    """Initialize dependencies and launch FinAssist."""

    logging.basicConfig(
        level=logging.INFO,
        format=("%(asctime)s | %(levelname)s | %(name)s | %(message)s"),
    )

    print("=" * 45)
    print("   💰 FINASSIST PRO 2 💰")
    print("=" * 45)

    if not is_ollama_installed():
        install_ollama()

    start_ollama_server()
    check_and_pull_model()

    print("🌟 Tudo pronto! Iniciando FinAssist...")

    os.environ["CHAINLIT_HEADLESS"] = "true"
    os.environ["CHAINLIT_PORT"] = "8000"

    base_path = Path(
        getattr(
            sys,
            "_MEIPASS",
            Path(__file__).resolve().parent,
        )
    )

    target_app = base_path / "src" / "app.py"

    if not target_app.is_file():
        logger.error("Chainlit application file not found.")
        sys.exit(1)

    try:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "chainlit",
                "run",
                str(target_app),
                "--headless",
                "--port",
                "8000",
            ],
            check=True,
        )

    except (OSError, subprocess.SubprocessError):
        logger.error("FinAssist application startup failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
