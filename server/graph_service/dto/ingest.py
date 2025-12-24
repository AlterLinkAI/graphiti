from pydantic import BaseModel, Field

from graph_service.dto.common import Message


class AddMessagesRequest(BaseModel):
    group_id: str = Field(..., description='The group id of the messages to add')
    messages: list[Message] = Field(..., description='The messages to add')
    schema_name: str | None = Field(
        default=None,
        description='Name of the predefined schema to use for entity/edge extraction. '
        'Available schemas: personal_knowledge. '
        'If not provided, default Graphiti extraction is used.',
    )
    contact_name: str | None = Field(
        default=None,
        description='Name of the contact for automatic Self↔Contact edge creation. '
        'If provided, creates KNOWS edge between Self and the contact.',
    )
    sync: bool = Field(
        default=False,
        description='If true, wait for all messages to be processed before returning. '
        'If false (default), messages are added to a queue and processed asynchronously.',
    )


class AddEntityNodeRequest(BaseModel):
    uuid: str = Field(..., description='The uuid of the node to add')
    group_id: str = Field(..., description='The group id of the node to add')
    name: str = Field(..., description='The name of the node to add')
    summary: str = Field(default='', description='The summary of the node to add')


class AddEntityEdgeRequest(BaseModel):
    group_id: str = Field(..., description='The group id of the edge')
    source_name: str = Field(..., description='The name of the source node')
    target_name: str = Field(..., description='The name of the target node')
    edge_type: str = Field(..., description='The type of the edge (e.g., KNOWS, OWNS)')
    fact: str = Field(..., description='A natural language description of the relationship')
