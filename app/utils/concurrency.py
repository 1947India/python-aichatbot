import asyncio
from typing import List, Callable, Any, Awaitable
from app.core.config import settings
from app.core.logging import logger

async def run_tasks_concurrently(
    tasks: List[Callable[..., Awaitable[Any]]],
    max_workers: int = settings.MAX_WORKERS
) -> List[Any]:
    """
    Runs a list of asynchronous tasks concurrently with a limited number of workers.
    """
    results = []
    semaphore = asyncio.Semaphore(max_workers)

    async def run_single_task(task_func: Callable[..., Awaitable[Any]]):
        async with semaphore:
            try:
                result = await task_func()
                return result
            except Exception as e:
                logger.error(f"Error in concurrent task: {e}")
                return None # Or raise, depending on desired error handling

    aws = [run_single_task(task) for task in tasks]
    results = await asyncio.gather(*aws)
    return results
