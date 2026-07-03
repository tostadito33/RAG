from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

logger = logging.getLogger(__name__)
DEFAULT_NGROK_API_URL = "http://127.0.0.1:4040"


@dataclass(frozen=True)
class NgrokConfig:
    port: int
    host: str = "127.0.0.1"
    executable: str = "ngrok"
    api_url: str = DEFAULT_NGROK_API_URL
    region: str | None = None
    domain: str | None = None
    startup_timeout_seconds: float = 30.0


@dataclass(frozen=True)
class NgrokTunnel:
    public_url: str
    local_url: str
    process: subprocess.Popen[str]

    def close(self) -> None:
        if self.process.poll() is not None:
            return
        self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)


class NgrokStartupError(RuntimeError):
    pass


def start_ngrok_tunnel(config: NgrokConfig) -> NgrokTunnel:
    executable = _resolve_ngrok_executable(config.executable)
    local_url = _local_target_url(config.host, config.port)
    command = build_ngrok_command(
        executable,
        local_url,
        region=config.region,
        domain=config.domain,
    )
    logger.info("Iniciando ngrok: %s", " ".join(command))
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=os.environ.copy(),
    )
    try:
        public_url = wait_for_public_url(
            config.api_url,
            local_url=local_url,
            process=process,
            timeout_seconds=config.startup_timeout_seconds,
        )
        return NgrokTunnel(public_url=public_url, local_url=local_url, process=process)
    except Exception:
        _terminate_process(process)
        raise


def build_ngrok_command(
    executable: str,
    local_url: str,
    *,
    region: str | None = None,
    domain: str | None = None,
) -> list[str]:
    command = [executable, "http", local_url]
    if region:
        command.append(f"--region={region}")
    if domain:
        command.append(f"--domain={domain}")
    return command


def wait_for_public_url(
    api_url: str,
    *,
    local_url: str,
    process: subprocess.Popen[str] | None = None,
    timeout_seconds: float = 30.0,
) -> str:
    deadline = time.monotonic() + timeout_seconds
    last_error: str | None = None
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            output = _read_process_output(process)
            raise NgrokStartupError(f"ngrok termino antes de publicar el tunel. Salida: {output or 'sin salida'}")
        try:
            payload = _read_ngrok_api(api_url)
            return public_url_from_tunnels(payload, local_url=local_url)
        except (NgrokStartupError, URLError, OSError, TimeoutError) as exc:
            last_error = str(exc)
            time.sleep(0.5)
    raise NgrokStartupError(f"No se pudo obtener la URL publica de ngrok en {timeout_seconds:.0f}s. Ultimo error: {last_error}")


def public_url_from_tunnels(payload: dict[str, Any], *, local_url: str) -> str:
    tunnels = payload.get("tunnels")
    if not isinstance(tunnels, list):
        raise NgrokStartupError("La API local de ngrok no devolvio una lista de tuneles.")
    normalized_local = _normalize_url(local_url)
    fallback: str | None = None
    for tunnel in tunnels:
        if not isinstance(tunnel, dict):
            continue
        public_url = tunnel.get("public_url")
        config = tunnel.get("config") if isinstance(tunnel.get("config"), dict) else {}
        address = str(config.get("addr") or "")
        if isinstance(public_url, str) and public_url.startswith("https://"):
            if _normalize_url(address) == normalized_local:
                return public_url
            fallback = fallback or public_url
    if fallback:
        return fallback
    raise NgrokStartupError("ngrok esta activo, pero no hay ningun tunel HTTPS disponible.")


def _read_ngrok_api(api_url: str) -> dict[str, Any]:
    with urlopen(f"{api_url.rstrip('/')}/api/tunnels", timeout=2) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise NgrokStartupError("Respuesta inesperada de la API local de ngrok.")
    return data


def _resolve_ngrok_executable(executable: str) -> str:
    if os.path.sep in executable or (os.path.altsep and os.path.altsep in executable):
        if os.path.exists(executable):
            return executable
        raise FileNotFoundError(f"No se encontro el ejecutable de ngrok: {executable}")
    resolved = shutil.which(executable)
    if resolved:
        return resolved
    raise FileNotFoundError(
        "No se encontro 'ngrok' en PATH. Instala ngrok o usa --ngrok-bin con la ruta al ejecutable."
    )


def _local_target_url(host: str, port: int) -> str:
    target_host = "127.0.0.1" if host in {"", "0.0.0.0", "::"} else host
    return f"http://{target_host}:{port}"


def _normalize_url(url: str) -> str:
    return url.rstrip("/").replace("localhost", "127.0.0.1")


def _terminate_process(process: subprocess.Popen[str]) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def _read_process_output(process: subprocess.Popen[str]) -> str:
    if process.stdout is None:
        return ""
    try:
        return process.stdout.read().strip()
    except Exception:
        return ""