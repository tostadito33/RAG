from __future__ import annotations

import subprocess
import unittest
from unittest.mock import Mock, patch

from src.retrieval.hybrid.ngrok import (
    NgrokConfig,
    NgrokStartupError,
    build_ngrok_command,
    public_url_from_tunnels,
    start_ngrok_tunnel,
)


class NgrokTunnelTests(unittest.TestCase):
    def test_build_ngrok_command_uses_local_url_and_options(self) -> None:
        command = build_ngrok_command(
            "ngrok",
            "http://127.0.0.1:7860",
            region="eu",
            domain="chat.example.ngrok.app",
        )

        self.assertEqual(
            command,
            [
                "ngrok",
                "http",
                "http://127.0.0.1:7860",
                "--region=eu",
                "--domain=chat.example.ngrok.app",
            ],
        )

    def test_public_url_from_tunnels_prefers_matching_https_tunnel(self) -> None:
        payload = {
            "tunnels": [
                {"public_url": "http://ignored.ngrok-free.app", "config": {"addr": "http://127.0.0.1:7860"}},
                {"public_url": "https://chat.ngrok-free.app", "config": {"addr": "http://localhost:7860"}},
            ]
        }

        url = public_url_from_tunnels(payload, local_url="http://127.0.0.1:7860")

        self.assertEqual(url, "https://chat.ngrok-free.app")

    def test_public_url_from_tunnels_rejects_payload_without_https_tunnel(self) -> None:
        with self.assertRaises(NgrokStartupError):
            public_url_from_tunnels({"tunnels": []}, local_url="http://127.0.0.1:7860")

    @patch("src.retrieval.hybrid.ngrok.wait_for_public_url", return_value="https://chat.ngrok-free.app")
    @patch("src.retrieval.hybrid.ngrok.subprocess.Popen")
    @patch("src.retrieval.hybrid.ngrok.shutil.which", return_value="C:/tools/ngrok.exe")
    def test_start_ngrok_tunnel_starts_process_and_returns_tunnel(self, _which, popen, _wait) -> None:
        process = Mock()
        process.poll.return_value = None
        popen.return_value = process

        tunnel = start_ngrok_tunnel(NgrokConfig(port=7860, startup_timeout_seconds=1))

        self.assertEqual(tunnel.public_url, "https://chat.ngrok-free.app")
        self.assertEqual(tunnel.local_url, "http://127.0.0.1:7860")
        popen.assert_called_once()
        self.assertEqual(popen.call_args.args[0][:3], ["C:/tools/ngrok.exe", "http", "http://127.0.0.1:7860"])


if __name__ == "__main__":
    unittest.main()