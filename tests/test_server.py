import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport


SKILL = "---\nname: example\ndescription: An example skill.\n---\n"


class ServerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        skill = self.directory / "example"
        skill.mkdir()
        (skill / "SKILL.md").write_text(SKILL + "Original instructions.\n")
        (skill / "reference.txt").write_text("Supporting information.\n")

    async def assert_skill_available(self, client):
        resources = await client.list_resources()
        uris = {str(resource.uri) for resource in resources}
        self.assertIn("skill://example/SKILL.md", uris)
        content = await client.read_resource("skill://example/reference.txt")
        self.assertEqual(content[0].text, "Supporting information.\n")
        tools = {tool.name for tool in await client.list_tools()}
        self.assertTrue({"list_resources", "read_resource"} <= tools)
        result = await client.call_tool(
            "read_resource", {"uri": "skill://example/SKILL.md"}
        )
        self.assertIn("Original instructions.", str(result))

    async def test_stdio_serves_requested_directory(self):
        transport = StdioTransport(
            sys.executable,
            ["-m", "skills_mcp.server", "--directory", str(self.directory)],
            env={"DIR_PATH": str(self.directory / "missing")},
        )
        async with Client(transport) as client:
            await self.assert_skill_available(client)

    async def test_http_and_reload(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = os.environ.copy()
        env["DIR_PATH"] = str(self.directory)
        process = subprocess.Popen(
            [
                sys.executable, "-m", "skills_mcp.server", "--transport", "streamable-http",
                "--port", str(port),
            ],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        try:
            deadline = time.monotonic() + 15
            while True:
                if process.poll() is not None:
                    self.fail(f"HTTP server exited: {process.stderr.read().decode()}")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                        break
                except OSError:
                    if time.monotonic() >= deadline:
                        self.fail("HTTP server did not start")
                    time.sleep(0.05)
            async with Client(f"http://127.0.0.1:{port}/mcp") as client:
                await self.assert_skill_available(client)
                (self.directory / "example" / "reference.txt").write_text("Updated.\n")
                content = await client.read_resource("skill://example/reference.txt")
                self.assertEqual(content[0].text, "Updated.\n")
        finally:
            process.terminate()
            process.wait(timeout=10)
            process.stderr.close()

    def test_invalid_directory_fails(self):
        result = subprocess.run(
            [
                sys.executable, "-m", "skills_mcp.server", "--directory",
                str(self.directory / "missing"),
            ],
            capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("skills directory does not exist", result.stderr)


if __name__ == "__main__":
    unittest.main()
