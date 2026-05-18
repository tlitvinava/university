import json
import uuid
import time
import logging
from enum import Enum
from dataclasses import dataclass, asdict
from typing import Optional, Callable, Any
from redis_client import redis_client
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TaskType(Enum):
    SEND_EMAIL = "send_email"
    PROCESS_ORDER = "process_order"
    WRITE_LOG = "write_log"


@dataclass
class Task:
    task_id: str
    task_type: str
    payload: dict
    created_at: float

    @classmethod
    def create(cls, task_type: TaskType, payload: dict) -> "Task":
        return cls(
            task_id=str(uuid.uuid4()),
            task_type=task_type.value,
            payload=payload,
            created_at=time.time()
        )

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, json_str: str) -> "Task":
        data = json.loads(json_str)
        return cls(**data)


class Producer:
    def __init__(self, queue_name: str = None):
        self.queue_name = queue_name or Config.QUEUE_NAME
        self.redis = redis_client.client

    def enqueue(self, task: Task, use_rpush: bool = False) -> str:
        if use_rpush:
            self.redis.rpush(self.queue_name, task.to_json())
            logger.info(f"Enqueued (RPUSH) task {task.task_id} of type {task.task_type}")
        else:
            self.redis.lpush(self.queue_name, task.to_json())
            logger.info(f"Enqueued (LPUSH) task {task.task_id} of type {task.task_type}")
        return task.task_id

    def enqueue_batch(self, tasks: list[Task], use_rpush: bool = False) -> list[str]:
        task_ids = []
        pipe = self.redis.pipeline()
        for task in tasks:
            if use_rpush:
                pipe.rpush(self.queue_name, task.to_json())
            else:
                pipe.lpush(self.queue_name, task.to_json())
            task_ids.append(task.task_id)
        pipe.execute()
        logger.info(f"Enqueued {len(tasks)} tasks")
        return task_ids

    def get_queue_length(self) -> int:
        return self.redis.llen(self.queue_name)


class Consumer:
    def __init__(self, queue_name: str = None):
        self.queue_name = queue_name or Config.QUEUE_NAME
        self.redis = redis_client.client
        self.handlers: dict[str, Callable] = {}
        self._running = False

    def register_handler(self, task_type: TaskType, handler: Callable[[Task], Any]):
        self.handlers[task_type.value] = handler
        logger.info(f"Registered handler for task type: {task_type.value}")

    def _process_task(self, task: Task) -> bool:
        handler = self.handlers.get(task.task_type)
        if handler:
            try:
                result = handler(task)
                logger.info(f"Task {task.task_id} processed successfully: {result}")
                return True
            except Exception as e:
                logger.error(f"Task {task.task_id} failed: {e}")
                return False
        else:
            logger.warning(f"No handler for task type: {task.task_type}")
            return False

    def start_blocking(self, timeout: int = 0):
        self._running = True
        logger.info(f"Consumer started, waiting for tasks on queue: {self.queue_name}")

        while self._running:
            result = self.redis.blpop(self.queue_name, timeout=timeout)
            if result:
                _, task_json = result
                task = Task.from_json(task_json)
                logger.info(f"Received task: {task.task_id} ({task.task_type})")
                self._process_task(task)

    def start_non_blocking(self):
        self._running = True
        logger.info(f"Consumer started (non-blocking), processing tasks on queue: {self.queue_name}")

        while self._running:
            result = self.redis.lpop(self.queue_name)
            if result:
                task = Task.from_json(result)
                logger.info(f"Received task: {task.task_id} ({task.task_type})")
                self._process_task(task)
            else:
                time.sleep(0.5)

    def stop(self):
        self._running = False
        logger.info("Consumer stopped")


class TaskQueue:
    def __init__(self, queue_name: str = None):
        self.queue_name = queue_name or Config.QUEUE_NAME
        self.producer = Producer(queue_name)
        self.consumer = Consumer(queue_name)

    def add_task(self, task_type: TaskType, payload: dict, use_rpush: bool = False) -> str:
        task = Task.create(task_type, payload)
        return self.producer.enqueue(task, use_rpush)

    def register_handler(self, task_type: TaskType, handler: Callable[[Task], Any]):
        self.consumer.register_handler(task_type, handler)

    def start_consumer(self, blocking: bool = True, timeout: int = 0):
        if blocking:
            self.consumer.start_blocking(timeout=timeout)
        else:
            self.consumer.start_non_blocking()

    def stop_consumer(self):
        self.consumer.stop()

    def get_queue_length(self) -> int:
        return self.producer.get_queue_length()
