import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, TypeVar

_MAX_ML_WORKERS = max(2, min(4, (os.cpu_count() or 2)))

ml_executor = ThreadPoolExecutor(
    max_workers=_MAX_ML_WORKERS,
    thread_name_prefix="powerleau-ml-worker"
)

# Semaphore prevents more tasks from being submitted than there are workers,
# avoiding a deadlock where all workers are blocked waiting on sub-tasks.
_ml_semaphore = asyncio.Semaphore(_MAX_ML_WORKERS)

T = TypeVar("T")


async def run_in_executor(fn: Callable[[], T]) -> T:
    """Submit a blocking callable to the ML executor with backpressure."""
    async with _ml_semaphore:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(ml_executor, fn)
