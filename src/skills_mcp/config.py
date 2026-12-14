"""Configuration for the Skills MCP server."""

from dataclasses import dataclass


@dataclass
class Config:
    dir_path: str = "/data/skills"
    host: str = "127.0.0.1"
    port: int = 8000
    transport: str = "stdio"
    debug: bool = False
    log_level: str = "INFO"
