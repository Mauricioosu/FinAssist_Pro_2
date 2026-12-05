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
OLLAMA_URL = "http://localhost:11434"
MODEL_NAME = "llama3:8b"

SERVER_START_TIMEOUT = 30
DOWNLOAD_TIMEOUT = (10, 60)


def is_ollama_installed() -> bool:
    """Check whether Ollama is available in the system PATH."""
    return shutil.which("ollama") is not None


def is_server_running() -> bool:
    """Check whether the local Ollama server is available."""
    try:
        response = requests.get(OLLAMA_URL, timeout=2)
        return response.status_code == 200

    except requests.RequestException:
        return False


def download_file(url: str, destination: Path) -> None:
    """Download a file with progress tracking and HTTP validation."""
    temporary_file = destination.with_suffix(destination.suffix + ".part")

    try:
        with requests.get(
            url,
            stream=True,
            timeout=DOWNLOAD_TIMEOUT,
        ) as response:
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))

            with (
                temporary_file.open("wb") as file,
                tqdm(
                    desc=destination.name,
                    total=total_size,
                    unit="B",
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
    """Install Ollama on Windows or provide installation guidance."""
    if platform.system() != "Windows":
        print("❌ Ollama não está instalado.")
        print("Instale utilizando as instruções oficiais:")
        print("https://ollama.com/download")
        sys.exit(1)

    installer = Path("OllamaSetup.exe").resolve()

    try:
        print("⬇️ Baixando instalador oficial do Ollama...")

        download_file(
            OLLAMA_INSTALLER_URL,
            installer,
        )

        print("🚀 Iniciando instalador do Ollama...")

        subprocess.run(
            [str(installer)],
            check=True,
        )

        if not is_ollama_installed():
            print("⚠️ Ollama ainda não está disponível no PATH.")
            print("Reabra o terminal após concluir a instalação.")
            sys.exit(1)

    except (
        requests.RequestException,
        OSError,
        ValueError,
        subprocess.SubprocessError,
    ):
        logger.exception("Ollama installation failed.")
        sys.exit(1)

    finally:
        try:
            installer.unlink(missing_ok=True)

        except OSError:
            logger.warning(
                "Could not remove the installer.",
                exc_info=True,
            )


def start_ollama_server() -> None:
    """Start Ollama and wait until the server becomes available."""
    if is_server_running():
        print("✅ Servidor Ollama já está ativo.")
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
        logger.exception("Could not start the Ollama server.")
        sys.exit(1)

    deadline = time.monotonic() + SERVER_START_TIMEOUT

    while time.monotonic() < deadline:
        if is_server_running():
            print("✅ Servidor Ollama iniciado.")
            return

        time.sleep(1)

    logger.error("Ollama server startup timed out.")
    sys.exit(1)


def check_and_pull_model() -> None:
    """Ensure that the required AI model is installed."""
    print(f"🧠 Verificando modelo de IA ({MODEL_NAME})...")

    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
            timeout=30,
        )

        installed_models = {
            line.split()[0] for line in result.stdout.splitlines()[1:] if line.strip()
        }

    except (
        OSError,
        UnicodeError,
        subprocess.SubprocessError,
    ):
        logger.exception("Could not list installed Ollama models.")
        sys.exit(1)

    if MODEL_NAME in installed_models:
        print("✅ Modelo IA já está pronto.")
        return

    print(f"⬇️ Baixando modelo {MODEL_NAME}...")

    try:
        subprocess.run(
            ["ollama", "pull", MODEL_NAME],
            check=True,
        )

        print("✅ Download da IA concluído!")

    except (
        OSError,
        subprocess.SubprocessError,
    ):
        logger.exception("Could not download the AI model.")
        sys.exit(1)


def launch_chainlit() -> None:
    """Launch the FinAssist web interface."""
    base_path = Path(__file__).resolve().parent
    target_app = base_path / "src" / "app.py"

    if not target_app.is_file():
        logger.error("Application file not found: %s", target_app)
        sys.exit(1)

    os.environ["CHAINLIT_HEADLESS"] = "true"
    os.environ["CHAINLIT_PORT"] = "8000"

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

    except KeyboardInterrupt:
        logger.info("Application stopped by the user.")

    except (
        OSError,
        subprocess.SubprocessError,
    ):
        logger.exception("Could not launch FinAssist.")
        sys.exit(1)


def main() -> None:
    """Initialize dependencies and launch FinAssist Pro 2."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    print("=" * 45)
    print("   💰 BEM-VINDO AO FINASSIST PRO 2 💰")
    print("=" * 45)

    if not is_ollama_installed():
        install_ollama()

    start_ollama_server()
    check_and_pull_model()

    print("\n🌟 TUDO PRONTO! Abrindo seu Assistente Financeiro...")

    launch_chainlit()


if __name__ == "__main__":
    main()
