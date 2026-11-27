from redis import Redis
from rq import Queue, Worker
from rq.job import Job
import os
from typing import Any, Callable, Dict, Optional
import logging
from multiprocessing import Process
import shlex

from utilities.redis_startup_check import resolve_redis_url

logger = logging.getLogger(__name__)


def _redis_connection_kwargs():
    return dict(
        socket_timeout=int(os.getenv("REDIS_SOCKET_TIMEOUT", "300")),
        socket_connect_timeout=int(os.getenv("REDIS_SOCKET_CONNECT_TIMEOUT", "300")),
        retry_on_timeout=os.getenv("REDIS_RETRY_ON_TIMEOUT", "true").lower() == "true",
    )


def worker_main(queue_name):
    """Worker process function that runs RQ worker"""
    redis_conn = Redis.from_url(resolve_redis_url(), **_redis_connection_kwargs())
    worker = Worker([queue_name], connection=redis_conn, job_timeout="36h")
    worker.work(with_scheduler=True)

class TaskQueueService:
    """Service for handling task queues using Redis Queue (RQ)"""
    
    _instance = None
    _initialized = False
    _redis_conn = None
    _queue = None
    _worker_processes = []
    _queue_name = "network_construction_queue"
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TaskQueueService, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not TaskQueueService._initialized:
            self._initialize_redis()
            TaskQueueService._initialized = True

    @classmethod
    def _initialize_redis(cls):
        """Initialize Redis connection if not already initialized"""
        if cls._redis_conn is None:
            cls._redis_conn = Redis.from_url(
                resolve_redis_url(),
                **_redis_connection_kwargs(),
            )
            # Get timeout from environment variable or default to 36h
            default_timeout = os.getenv('RQ_DEFAULT_TIMEOUT', '36h')
            cls._queue = Queue(cls._queue_name, connection=cls._redis_conn, default_timeout=default_timeout)

    @classmethod
    def start_rq_dashboard(cls):
        """Start the RQ dashboard"""
        os.system(f"rq-dashboard -u {shlex.quote(resolve_redis_url())}")

    @classmethod
    def start_worker(cls):
        """Start a worker in a separate process"""
        worker_process = Process(
            target=worker_main,
            args=(cls._queue_name,)
        )
        worker_process.daemon = False
        worker_process.start()
        cls._worker_processes.append(worker_process)
        logger.info(f"Started worker process {worker_process.pid}")

    @classmethod
    def stop_workers(cls):
        """Stop all worker processes"""
        for process in cls._worker_processes:
            process.terminate()
            process.join()
        cls._worker_processes.clear()
        logger.info("All worker processes stopped")

    @classmethod
    def initialize_workers(cls, num_workers: int = 1):
        """Initialize multiple worker processes"""
        cls._initialize_redis()  # Ensure Redis is initialized
        logger.info(f"Initializing {num_workers} workers")
        for _ in range(num_workers):
            cls.start_worker()

    @classmethod
    def enqueue_task(cls, task_function: Callable, *args, **kwargs) -> Dict[str, Any]:
        """
        Enqueue a task to be processed by RQ workers.
        
        Args:
            task_function: The function to be executed
            *args: Positional arguments for the task function
            **kwargs: Keyword arguments for the task function
            
        Returns:
            Dict containing job information including id, status, etc.
        """
        try:
            if cls._queue is None:
                cls._initialize_redis()
                
            job = cls._queue.enqueue(task_function, *args, job_timeout="36h", **kwargs)
            
            return {
                "id": job.id,
                "status": job.get_status(),
                "queue_name": cls._queue_name,
                "queue_position": len(cls._queue)
            }
        except Exception as e:
            logger.error(f"Failed to enqueue task: {str(e)}")
            raise

    @classmethod
    def get_job_status(cls, job_id: str) -> str:
        """
        Get the status of a specific job
        
        Args:
            job_id: The ID of the job to check
            
        Returns:
            str: Current status of the job
        """
        if cls._redis_conn is None:
            cls._initialize_redis()
            
        job = Job.fetch(job_id, connection=cls._redis_conn)
        return job.get_status()
    
    @classmethod
    def get_queue_position(cls, job_id: str) -> int:
        """
        Get the position of a specific job in the queue
        
        Args:
            job_id: The ID of the job to check
            
        Returns:
            int: Position of the job in the queue
        """
        if cls._redis_conn is None:
            cls._initialize_redis()
            
        job = Job.fetch(job_id, connection=cls._redis_conn)
        job_position = job.get_position()

        if job_position is None:
            return None
        else:
            return job_position + 1
        
    @classmethod
    def get_num_workers(cls):
        """Get the number of workers"""
        return len(cls._worker_processes)
