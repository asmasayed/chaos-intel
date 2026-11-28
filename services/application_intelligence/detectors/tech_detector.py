"""
Technology & Framework Detector for CHAOS-INTEL (Person 1).
Identifies languages, web frameworks, databases, caches, and queues from manifests and code.
"""

from __future__ import annotations
from typing import List, Dict, Set, Tuple
from ..analyzers.manifest import DiscoveredManifest
from ..analyzers.ingestion import FileEntry


class DetectedTechnology:
    def __init__(self, name: str, category: str, confidence: float, evidence: str):
        self.name = name
        self.category = category  # "language", "framework", "database", "cache", "queue", "tool"
        self.confidence = confidence
        self.evidence = evidence


class TechDetector:
    """Analyzes discovered manifests and source files to identify tech stacks."""

    TECH_RULES: List[Tuple[str, str, Set[str], str]] = [
        # (TechName, Category, TriggerKeywords/Packages, EvidenceDesc)
        ("FastAPI", "framework", {"fastapi"}, "Declared dependency: fastapi"),
        ("Flask", "framework", {"flask"}, "Declared dependency: flask"),
        ("Django", "framework", {"django"}, "Declared dependency: django"),
        ("Express", "framework", {"express"}, "Declared npm package: express"),
        ("NestJS", "framework", {"@nestjs/core", "@nestjs/common"}, "Declared npm package: @nestjs"),
        ("React", "framework", {"react", "react-dom"}, "Declared npm package: react"),
        ("Next.js", "framework", {"next"}, "Declared npm package: next"),
        ("Spring Boot", "framework", {"spring-boot-starter-web", "org.springframework.boot"}, "Maven/Gradle dependency: spring-boot"),
        ("Gin", "framework", {"github.com/gin-gonic/gin"}, "Go module dependency: gin"),

        # Databases
        ("PostgreSQL", "database", {"psycopg2", "psycopg", "asyncpg", "pg", "postgresql"}, "Database driver detected"),
        ("MySQL", "database", {"mysql", "mysql2", "aiomysql", "pymysql"}, "MySQL driver detected"),
        ("MongoDB", "database", {"pymongo", "mongodb", "mongoose", "motor"}, "MongoDB driver detected"),
        ("SQLite", "database", {"sqlite3", "aiosqlite"}, "SQLite driver detected"),

        # Caches & Queues
        ("Redis", "cache", {"redis", "aioredis", "ioredis"}, "Redis client detected"),
        ("RabbitMQ", "queue", {"pika", "amqplib", "amqp"}, "RabbitMQ / AMQP driver detected"),
        ("Kafka", "queue", {"confluent-kafka", "kafka-python", "kafkajs"}, "Kafka driver detected"),
        ("Celery", "queue", {"celery"}, "Celery distributed task queue detected"),
    ]

    def detect(self, manifests: List[DiscoveredManifest], file_entries: List[FileEntry]) -> List[DetectedTechnology]:
        detected: Dict[str, DetectedTechnology] = {}

        # 1. Detect Languages by file extensions
        extensions = {e.extension for e in file_entries}
        if ".py" in extensions:
            detected["Python"] = DetectedTechnology("Python", "language", 1.0, "Found .py source files")
        if ".ts" in extensions or ".tsx" in extensions:
            detected["TypeScript"] = DetectedTechnology("TypeScript", "language", 1.0, "Found .ts/.tsx source files")
        elif ".js" in extensions or ".jsx" in extensions:
            detected["JavaScript"] = DetectedTechnology("JavaScript", "language", 1.0, "Found .js/.jsx source files")
        if ".go" in extensions:
            detected["Go"] = DetectedTechnology("Go", "language", 1.0, "Found .go source files")
        if ".java" in extensions:
            detected["Java"] = DetectedTechnology("Java", "language", 1.0, "Found .java source files")
        if ".rs" in extensions:
            detected["Rust"] = DetectedTechnology("Rust", "language", 1.0, "Found .rs source files")

        # 2. Check dependencies across all discovered manifests
        all_deps: Set[str] = set()
        for m in manifests:
            deps = m.metadata.get("dependencies", [])
            for d in deps:
                all_deps.add(str(d).lower())

        for tech_name, category, triggers, evidence_msg in self.TECH_RULES:
            matched = triggers.intersection(all_deps)
            if matched:
                detected[tech_name] = DetectedTechnology(
                    name=tech_name,
                    category=category,
                    confidence=0.95,
                    evidence=f"{evidence_msg} ({', '.join(matched)})"
                )

        # 3. Check Docker and Compose presence
        for m in manifests:
            if m.manifest_type == "dockerfile":
                detected["Docker"] = DetectedTechnology("Docker", "tool", 1.0, f"Found Dockerfile: {m.file_path}")
            elif m.manifest_type == "docker_compose":
                detected["Docker Compose"] = DetectedTechnology("Docker Compose", "tool", 1.0, f"Found Compose: {m.file_path}")

        return list(detected.values())
