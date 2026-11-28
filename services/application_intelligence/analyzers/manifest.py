"""
Manifest and Configuration Discoverer for CHAOS-INTEL (Person 1).
Extracts declared dependencies, services, ports, and configurations without running code.
"""

from __future__ import annotations
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from .ingestion import FileEntry


class DiscoveredManifest:
    def __init__(self, manifest_type: str, file_path: str, raw_content: str, metadata: Dict[str, Any]):
        self.manifest_type = manifest_type
        self.file_path = file_path
        self.raw_content = raw_content
        self.metadata = metadata


class ManifestDiscoverer:
    """Discovers and parses package manifests, Dockerfiles, and API specifications."""

    MANIFEST_PATTERNS = {
        "npm": re.compile(r"(^|/)package\.json$", re.IGNORECASE),
        "python_reqs": re.compile(r"(^|/)requirements.*\.txt$", re.IGNORECASE),
        "python_pyproject": re.compile(r"(^|/)pyproject\.toml$", re.IGNORECASE),
        "go_mod": re.compile(r"(^|/)go\.mod$", re.IGNORECASE),
        "java_maven": re.compile(r"(^|/)pom\.xml$", re.IGNORECASE),
        "java_gradle": re.compile(r"(^|/)build\.gradle.*$", re.IGNORECASE),
        "rust_cargo": re.compile(r"(^|/)Cargo\.toml$", re.IGNORECASE),
        "dockerfile": re.compile(r"(^|/)Dockerfile(\..+)?$", re.IGNORECASE),
        "docker_compose": re.compile(r"(^|/)docker-compose.*\.ya?ml$", re.IGNORECASE),
        "openapi": re.compile(r"(^|/)(openapi|swagger).*\.(ya?ml|json)$", re.IGNORECASE),
    }

    def discover(self, file_entries: List[FileEntry]) -> List[DiscoveredManifest]:
        manifests: List[DiscoveredManifest] = []

        for entry in file_entries:
            path_str = entry.relative_path
            for m_type, pattern in self.MANIFEST_PATTERNS.items():
                if pattern.search(path_str):
                    content = entry.read_text()
                    parsed_meta = self._parse_manifest_metadata(m_type, path_str, content)
                    manifests.append(
                        DiscoveredManifest(
                            manifest_type=m_type,
                            file_path=path_str,
                            raw_content=content,
                            metadata=parsed_meta,
                        )
                    )
                    break
        return manifests

    def _parse_manifest_metadata(self, m_type: str, file_path: str, content: str) -> Dict[str, Any]:
        metadata: Dict[str, Any] = {"dependencies": [], "ports": [], "declared_services": []}

        if m_type == "npm":
            try:
                data = json.loads(content)
                metadata["name"] = data.get("name", "")
                deps = list(data.get("dependencies", {}).keys())
                dev_deps = list(data.get("devDependencies", {}).keys())
                metadata["dependencies"] = deps + dev_deps
                metadata["scripts"] = list(data.get("scripts", {}).keys())
            except Exception:
                pass

        elif m_type == "python_reqs":
            deps = []
            for line in content.splitlines():
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("-"):
                    pkg_match = re.match(r"^([a-zA-Z0-9_\-\.]+)", line)
                    if pkg_match:
                        deps.append(pkg_match.group(1).lower())
            metadata["dependencies"] = deps

        elif m_type == "python_pyproject":
            deps = []
            # Lightweight extraction for pyproject dependencies
            for line in content.splitlines():
                line = line.strip()
                if line.startswith('"') or line.startswith("'"):
                    m = re.match(r"['\"]([a-zA-Z0-9_\-\.]+)", line)
                    if m:
                        deps.append(m.group(1).lower())
            metadata["dependencies"] = deps

        elif m_type == "go_mod":
            deps = []
            in_require = False
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("require ("):
                    in_require = True
                    continue
                if in_require and line == ")":
                    in_require = False
                    continue
                if in_require or line.startswith("require "):
                    parts = line.replace("require ", "").split()
                    if parts:
                        deps.append(parts[0])
            metadata["dependencies"] = deps

        elif m_type == "dockerfile":
            # Extract EXPOSE ports
            ports = []
            for line in content.splitlines():
                if line.strip().upper().startswith("EXPOSE "):
                    parts = line.strip().split()[1:]
                    for p in parts:
                        match = re.match(r"^(\d+)", p)
                        if match:
                            ports.append(int(match.group(1)))
            metadata["ports"] = ports

        elif m_type == "docker_compose":
            # Extract services and ports from docker-compose
            services = []
            ports = []
            for line in content.splitlines():
                # Detect service keys (indented under services:)
                if re.match(r"^  [a-zA-Z0-9_\-]+:", line) and not line.strip().startswith("services:"):
                    svc_name = line.strip().split(":")[0]
                    services.append(svc_name)
                # Detect published ports e.g. "8000:8000"
                port_match = re.search(r"['\"]?(\d+):(\d+)['\"]?", line)
                if port_match:
                    ports.append(int(port_match.group(1)))
            metadata["declared_services"] = services
            metadata["ports"] = list(set(ports))

        elif m_type == "openapi":
            try:
                endpoints = []
                if file_path.endswith(".json"):
                    data = json.loads(content)
                    paths = data.get("paths", {})
                    for path_url, methods in paths.items():
                        for method in methods.keys():
                            if method.upper() in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                                endpoints.append(f"{method.upper()} {path_url}")
                else:
                    # Simple regex extraction for yaml paths
                    for line in content.splitlines():
                        if line.startswith("  /") and line.strip().endswith(":"):
                            endpoints.append(line.strip()[:-1])
                metadata["endpoints"] = endpoints
            except Exception:
                pass

        return metadata
