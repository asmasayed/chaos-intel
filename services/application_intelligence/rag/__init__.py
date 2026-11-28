"""
Contextual Codebase RAG & Semantic Remediation Engine for CHAOS-INTEL (Person 1).
Indexes repository source files to retrieve context-aware architectural snippets and code diffs.
"""

from .codebase_indexer import CodebaseSemanticIndexer, CodeChunk, ContextualRemediationResult

__all__ = ["CodebaseSemanticIndexer", "CodeChunk", "ContextualRemediationResult"]
