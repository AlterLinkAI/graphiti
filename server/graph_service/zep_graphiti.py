import logging
from typing import Annotated

from fastapi import Depends, HTTPException
from graphiti_core import Graphiti  # type: ignore
from graphiti_core.edges import EntityEdge  # type: ignore
from graphiti_core.errors import EdgeNotFoundError, GroupsEdgesNotFoundError, NodeNotFoundError
from graphiti_core.llm_client import LLMClient  # type: ignore
from graphiti_core.nodes import EntityNode, EpisodicNode, get_entity_node_from_record  # type: ignore
from graphiti_core.utils.datetime_utils import utc_now  # type: ignore

from graph_service.config import ZepEnvDep
from graph_service.dto import FactResult

logger = logging.getLogger(__name__)


class ZepGraphiti(Graphiti):
    def __init__(self, uri: str, user: str, password: str, llm_client: LLMClient | None = None):
        super().__init__(uri, user, password, llm_client)

    async def save_entity_node(self, name: str, uuid: str, group_id: str, summary: str = ''):
        new_node = EntityNode(
            name=name,
            uuid=uuid,
            group_id=group_id,
            summary=summary,
        )
        await new_node.generate_name_embedding(self.embedder)
        await new_node.save(self.driver)
        return new_node

    async def get_entity_edge(self, uuid: str):
        try:
            edge = await EntityEdge.get_by_uuid(self.driver, uuid)
            return edge
        except EdgeNotFoundError as e:
            raise HTTPException(status_code=404, detail=e.message) from e

    async def delete_group(self, group_id: str):
        try:
            edges = await EntityEdge.get_by_group_ids(self.driver, [group_id])
        except GroupsEdgesNotFoundError:
            logger.warning(f'No edges found for group {group_id}')
            edges = []

        nodes = await EntityNode.get_by_group_ids(self.driver, [group_id])

        episodes = await EpisodicNode.get_by_group_ids(self.driver, [group_id])

        for edge in edges:
            await edge.delete(self.driver)

        for node in nodes:
            await node.delete(self.driver)

        for episode in episodes:
            await episode.delete(self.driver)

    async def delete_entity_edge(self, uuid: str):
        try:
            edge = await EntityEdge.get_by_uuid(self.driver, uuid)
            await edge.delete(self.driver)
        except EdgeNotFoundError as e:
            raise HTTPException(status_code=404, detail=e.message) from e

    async def delete_episodic_node(self, uuid: str):
        try:
            episode = await EpisodicNode.get_by_uuid(self.driver, uuid)
            await episode.delete(self.driver)
        except NodeNotFoundError as e:
            raise HTTPException(status_code=404, detail=e.message) from e

    async def get_entity_node_by_name(self, name: str, group_id: str) -> EntityNode | None:
        """Get an entity node by name within a group."""
        query = """
        MATCH (n:Entity {name: $name, group_id: $group_id})
        RETURN
            n.uuid AS uuid,
            n.name AS name,
            n.group_id AS group_id,
            n.created_at AS created_at,
            n.summary AS summary,
            labels(n) AS labels,
            properties(n) AS attributes
        """
        records, _, _ = await self.driver.execute_query(
            query, params={'name': name, 'group_id': group_id}
        )
        if records and len(records) > 0:
            return get_entity_node_from_record(records[0], self.driver.provider)
        return None

    async def get_or_create_entity_node(
        self,
        name: str,
        group_id: str,
        labels: list[str] | None = None,
    ) -> EntityNode:
        """Get an entity node by name or create it if it doesn't exist."""
        existing = await self.get_entity_node_by_name(name, group_id)
        if existing is not None:
            return existing

        from uuid import uuid4

        node = EntityNode(
            uuid=str(uuid4()),
            name=name,
            group_id=group_id,
            labels=labels or [],
            summary='',
        )
        await node.generate_name_embedding(self.embedder)
        await node.save(self.driver)
        logger.info(f'Created entity node: {name} in group {group_id}')
        return node

    async def ensure_self_contact_edge(
        self,
        group_id: str,
        contact_name: str,
        self_name: str = 'Self',
    ) -> EntityEdge | None:
        """Ensure Self and Contact nodes exist and are connected with KNOWS edge."""
        # Get or create Self node
        self_node = await self.get_or_create_entity_node(
            name=self_name,
            group_id=group_id,
            labels=['Self'],
        )

        # Get or create Contact node
        contact_node = await self.get_or_create_entity_node(
            name=contact_name,
            group_id=group_id,
            labels=['Person'],
        )

        # Check if KNOWS edge already exists
        try:
            existing_edges = await EntityEdge.get_between_nodes(
                self.driver, self_node.uuid, contact_node.uuid
            )
            for edge in existing_edges:
                if edge.name == 'KNOWS':
                    logger.debug(f'KNOWS edge already exists: {self_name} -> {contact_name}')
                    return edge
        except Exception:
            pass

        # Create KNOWS edge
        edge = EntityEdge(
            source_node_uuid=self_node.uuid,
            target_node_uuid=contact_node.uuid,
            name='KNOWS',
            group_id=group_id,
            fact=f'{self_name} общается с {contact_name}',
            episodes=[],
            created_at=utc_now(),
        )
        await edge.generate_embedding(self.embedder)
        await edge.save(self.driver)
        logger.info(f'Created KNOWS edge: {self_name} -> {contact_name}')
        return edge

    async def create_entity_edge(
        self,
        group_id: str,
        source_name: str,
        target_name: str,
        edge_type: str,
        fact: str,
    ) -> EntityEdge:
        """Create an edge between two entity nodes by their names."""
        # Find source node
        source_node = await self.get_entity_node_by_name(source_name, group_id)
        if source_node is None:
            raise HTTPException(status_code=404, detail=f'Source node not found: {source_name}')

        # Find target node
        target_node = await self.get_entity_node_by_name(target_name, group_id)
        if target_node is None:
            raise HTTPException(status_code=404, detail=f'Target node not found: {target_name}')

        # Check if edge already exists
        existing_edges = await EntityEdge.get_between_nodes(
            self.driver, source_node.uuid, target_node.uuid
        )
        for edge in existing_edges:
            if edge.name == edge_type:
                # Edge already exists, return it
                return edge

        # Create new edge
        edge = EntityEdge(
            source_node_uuid=source_node.uuid,
            target_node_uuid=target_node.uuid,
            name=edge_type,
            group_id=group_id,
            fact=fact,
            episodes=[],
            created_at=utc_now(),
        )

        # Generate embedding
        await edge.generate_embedding(self.embedder)

        # Save edge
        await edge.save(self.driver)

        return edge


async def get_graphiti(settings: ZepEnvDep):
    client = ZepGraphiti(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password,
    )

    # Configure LLM client
    if settings.openai_base_url is not None:
        client.llm_client.config.base_url = settings.openai_base_url
    if settings.openai_api_key is not None:
        client.llm_client.config.api_key = settings.openai_api_key
    if settings.model_name is not None:
        client.llm_client.model = settings.model_name
    if settings.small_model_name is not None:
        client.llm_client.small_model = settings.small_model_name

    # Configure embedder
    if settings.openai_base_url is not None:
        client.embedder.config.base_url = settings.openai_base_url
        client.embedder.client = client.embedder.client.__class__(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )
    if settings.openai_api_key is not None:
        client.embedder.config.api_key = settings.openai_api_key
    if settings.embedding_model_name is not None:
        client.embedder.config.embedding_model = settings.embedding_model_name

    # Configure cross-encoder (reranker)
    if settings.openai_base_url is not None:
        client.cross_encoder.config.base_url = settings.openai_base_url
        client.cross_encoder.client = client.cross_encoder.client.__class__(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )
    if settings.openai_api_key is not None:
        client.cross_encoder.config.api_key = settings.openai_api_key
    if settings.reranker_model_name is not None:
        client.cross_encoder.config.model = settings.reranker_model_name

    try:
        yield client
    finally:
        await client.close()


async def initialize_graphiti(settings: ZepEnvDep):
    client = ZepGraphiti(
        uri=settings.neo4j_uri,
        user=settings.neo4j_user,
        password=settings.neo4j_password,
    )
    await client.build_indices_and_constraints()


def get_fact_result_from_edge(edge: EntityEdge):
    return FactResult(
        uuid=edge.uuid,
        name=edge.name,
        fact=edge.fact,
        valid_at=edge.valid_at,
        invalid_at=edge.invalid_at,
        created_at=edge.created_at,
        expired_at=edge.expired_at,
    )


ZepGraphitiDep = Annotated[ZepGraphiti, Depends(get_graphiti)]
