import asyncio
import logging
from contextlib import asynccontextmanager
from functools import partial

from fastapi import APIRouter, FastAPI, Response, status
from graphiti_core.nodes import EpisodeType  # type: ignore
from graphiti_core.utils.maintenance.graph_data_operations import clear_data  # type: ignore

from graph_service.dto import AddEntityEdgeRequest, AddEntityNodeRequest, AddMessagesRequest, Message, Result
from graph_service.schemas import get_schema
from graph_service.zep_graphiti import ZepGraphitiDep

logger = logging.getLogger(__name__)


class AsyncWorker:
    def __init__(self):
        self.queue = asyncio.Queue()
        self.task = None

    async def worker(self):
        while True:
            try:
                print(f'Got a job: (size of remaining queue: {self.queue.qsize()})')
                job = await self.queue.get()
                await job()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f'[ERROR AsyncWorker] Job failed with exception: {type(e).__name__}: {e}')
                import traceback
                traceback.print_exc()

    async def start(self):
        self.task = asyncio.create_task(self.worker())

    async def stop(self):
        if self.task:
            self.task.cancel()
            await self.task
        while not self.queue.empty():
            self.queue.get_nowait()


async_worker = AsyncWorker()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await async_worker.start()
    yield
    await async_worker.stop()


router = APIRouter(lifespan=lifespan)


@router.post('/messages')
async def add_messages(
    request: AddMessagesRequest,
    graphiti: ZepGraphitiDep,
    response: Response,
):
    # Get schema if specified
    entity_types = None
    edge_types = None
    edge_type_map = None

    if request.schema_name:
        schema = get_schema(request.schema_name)
        if schema is None:
            return Result(
                message=f'Unknown schema: {request.schema_name}. Available: personal_knowledge',
                success=False,
            )
        entity_types = schema.get('entity_types')
        edge_types = schema.get('edge_types')
        edge_type_map = schema.get('edge_type_map')

    # Ensure Self↔Contact edge exists if contact_name is provided
    if request.contact_name:
        try:
            await graphiti.ensure_self_contact_edge(
                group_id=request.group_id,
                contact_name=request.contact_name,
            )
        except Exception as e:
            logger.error(f'Failed to create Self↔Contact edge: {e}')

    # Combine all messages into a single episode (chain context)
    episode_body = '\n'.join([
        f'{m.role or ""}({m.role_type}): {m.content}'
        for m in request.messages
    ])

    # Use the last message's timestamp as reference time
    reference_time = request.messages[-1].timestamp if request.messages else None

    async def add_chain_episode():
        await graphiti.add_episode(
            group_id=request.group_id,
            name=f'Chain with {len(request.messages)} messages',
            episode_body=episode_body,
            reference_time=reference_time,
            source=EpisodeType.message,
            source_description=f'Conversation chain between Self and {request.contact_name or "User"}',
            entity_types=entity_types,
            edge_types=edge_types,
            edge_type_map=edge_type_map,
        )

    if request.sync:
        # Synchronous mode - process chain and wait for completion
        await add_chain_episode()
        response.status_code = status.HTTP_200_OK
        return Result(message='Chain processed', success=True)
    else:
        # Asynchronous mode - add to queue and return immediately
        await async_worker.queue.put(add_chain_episode)
        response.status_code = status.HTTP_202_ACCEPTED
        return Result(message='Chain added to processing queue', success=True)


@router.post('/entity-node', status_code=status.HTTP_201_CREATED)
async def add_entity_node(
    request: AddEntityNodeRequest,
    graphiti: ZepGraphitiDep,
):
    node = await graphiti.save_entity_node(
        uuid=request.uuid,
        group_id=request.group_id,
        name=request.name,
        summary=request.summary,
    )
    return node


@router.post('/entity-edge', status_code=status.HTTP_201_CREATED)
async def add_entity_edge(
    request: AddEntityEdgeRequest,
    graphiti: ZepGraphitiDep,
):
    edge = await graphiti.create_entity_edge(
        group_id=request.group_id,
        source_name=request.source_name,
        target_name=request.target_name,
        edge_type=request.edge_type,
        fact=request.fact,
    )
    return edge


@router.delete('/entity-edge/{uuid}', status_code=status.HTTP_200_OK)
async def delete_entity_edge(uuid: str, graphiti: ZepGraphitiDep):
    await graphiti.delete_entity_edge(uuid)
    return Result(message='Entity Edge deleted', success=True)


@router.delete('/group/{group_id}', status_code=status.HTTP_200_OK)
async def delete_group(group_id: str, graphiti: ZepGraphitiDep):
    await graphiti.delete_group(group_id)
    return Result(message='Group deleted', success=True)


@router.delete('/episode/{uuid}', status_code=status.HTTP_200_OK)
async def delete_episode(uuid: str, graphiti: ZepGraphitiDep):
    await graphiti.delete_episodic_node(uuid)
    return Result(message='Episode deleted', success=True)


@router.post('/clear', status_code=status.HTTP_200_OK)
async def clear(
    graphiti: ZepGraphitiDep,
):
    await clear_data(graphiti.driver)
    await graphiti.build_indices_and_constraints()
    return Result(message='Graph cleared', success=True)
