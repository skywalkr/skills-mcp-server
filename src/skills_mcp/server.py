"""Serve a directory of agent skills over MCP."""

import argparse
import logging
import os
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.server.transforms import ResourcesAsTools
from fastmcp.skills.provider import SkillsDirectoryProvider

from skills_mcp.config import Config


def create_mcp_server(config: Config) -> FastMCP:
    """Create a server backed by the configured skills directory."""
    directory = Path(config.dir_path).expanduser()
    if not directory.is_dir():
        raise ValueError(f"Skills directory does not exist or is not a directory: {directory}")

    server = FastMCP(
        "Skills",
        providers=[SkillsDirectoryProvider(directory, reload=True)],
        instructions=(
            "Discover skills through the Skills extension or list_resources. "
            "Read SKILL.md and supporting files through their skill:// resource URIs. "
            "Tool-only clients can use list_resources and read_resource. "
            "Content is read-only."
        ),
    )
    server.add_transform(ResourcesAsTools(server))
    return server


async def create_mcp_server_async(config: Config) -> FastMCP:
    """Create a server from an asynchronous context."""
    return create_mcp_server(config)


def main() -> None:
    defaults = Config()
    parser = argparse.ArgumentParser(description="Serve a directory of agent skills over MCP.")
    parser.add_argument(
        "--directory", dest="dir_path", default=os.environ.get("DIR_PATH", defaults.dir_path),
        help="Skills directory (default: DIR_PATH or /data/skills)",
    )
    parser.add_argument(
        "--transport", choices=("stdio", "streamable-http"),
        default=os.environ.get("SERVER_TRANSPORT", defaults.transport),
        help="MCP transport (default: SERVER_TRANSPORT or stdio)",
    )
    parser.add_argument(
        "--host", default=os.environ.get("SERVER_HOST", defaults.host),
        help="HTTP bind host (default: SERVER_HOST or 127.0.0.1)",
    )
    parser.add_argument(
        "--port", type=int, default=os.environ.get("SERVER_PORT", str(defaults.port)),
        help="HTTP port (default: SERVER_PORT or 8000)",
    )
    parser.add_argument(
        "--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        default=os.environ.get("LOG_LEVEL", defaults.log_level),
        help="Logging level (default: LOG_LEVEL or INFO)",
    )
    parser.add_argument(
        "--debug", action="store_true",
        default=os.environ.get("SERVER_DEBUG", "").lower() == "true",
        help="Enable debug logging",
    )
    args = parser.parse_args()
    if args.transport not in ("stdio", "streamable-http"):
        parser.error("transport must be stdio or streamable-http")
    if args.log_level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        parser.error("invalid log level")
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    if not Path(args.dir_path).expanduser().is_dir():
        parser.error(f"skills directory does not exist or is not a directory: {args.dir_path}")

    config = Config(**vars(args))
    logging.basicConfig(level="DEBUG" if config.debug else config.log_level)
    mcp = create_mcp_server(config)
    if config.transport == "stdio":
        mcp.run(transport="stdio", show_banner=False)
    else:
        mcp.run(
            transport="http",
            host=config.host,
            port=config.port,
            path="/mcp",
            stateless_http=True,
            log_level="debug" if config.debug else config.log_level.lower(),
            show_banner=False,
        )


if __name__ == "__main__":
    main()
