"""
Custom entity and edge type schemas for Graphiti REST API.

Each schema defines:
- entity_types: dict mapping type names to Pydantic models (docstring = description)
- edge_types: dict mapping edge type names to Pydantic models (docstring = description)
- edge_type_map: dict mapping (source_type, target_type) to list of allowed edge types
"""

from graph_service.schemas.personal_knowledge import (
    PERSONAL_KNOWLEDGE_EDGE_TYPE_MAP,
    PERSONAL_KNOWLEDGE_EDGE_TYPES,
    PERSONAL_KNOWLEDGE_ENTITY_TYPES,
)

# Registry of available schemas
SCHEMAS: dict[str, dict] = {
    'personal_knowledge': {
        'entity_types': PERSONAL_KNOWLEDGE_ENTITY_TYPES,
        'edge_types': PERSONAL_KNOWLEDGE_EDGE_TYPES,
        'edge_type_map': PERSONAL_KNOWLEDGE_EDGE_TYPE_MAP,
    },
}


def get_schema(schema_name: str) -> dict | None:
    """Get schema by name. Returns None if not found."""
    return SCHEMAS.get(schema_name)
