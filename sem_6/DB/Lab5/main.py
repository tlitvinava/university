import time
import threading
from components.task_queue import TaskQueue, Task, TaskType
from components.rate_limiter import FixedWindowRateLimiter, SlidingWindowRateLimiter


def handler_send_email(task: Task) -> str:
    print(f"  [SEND EMAIL] Processing email to: {task.payload.get('to')}, subject: {task.payload.get('subject')}")
    time.sleep(0.1)
    return f"Email sent to {task.payload.get('to')}"


def handler_process_order(task: Task) -> str:
    print(f"  [PROCESS ORDER] Order ID: {task.payload.get('order_id')}, amount: ${task.payload.get('amount')}")
    time.sleep(0.2)
    return f"Order {task.payload.get('order_id')} processed"


def handler_write_log(task: Task) -> str:
    print(f"  [WRITE LOG] Level: {task.payload.get('level')}, message: {task.payload.get('message')}")
    return f"Log written: {task.payload.get('message')}"


def demo_task_queue():
    print("\n" + "=" * 60)
    print("DEMO: Task Queue (Producer/Consumer)")
    print("=" * 60)

    queue = TaskQueue()

    queue.register_handler(TaskType.SEND_EMAIL, handler_send_email)
    queue.register_handler(TaskType.PROCESS_ORDER, handler_process_order)
    queue.register_handler(TaskType.WRITE_LOG, handler_write_log)

    print("\n--- Producer: Enqueueing tasks ---")
    queue.add_task(TaskType.SEND_EMAIL, {"to": "user1@example.com", "subject": "Welcome!"}, use_rpush=True)
    queue.add_task(TaskType.PROCESS_ORDER, {"order_id": "ORD-001", "amount": 99.99})
    queue.add_task(TaskType.WRITE_LOG, {"level": "INFO", "message": "User logged in"})
    queue.add_task(TaskType.SEND_EMAIL, {"to": "user2@example.com", "subject": "Notification"})
    queue.add_task(TaskType.PROCESS_ORDER, {"order_id": "ORD-002", "amount": 149.50})

    print(f"\nQueue length: {queue.get_queue_length()}")

    print("\n--- Consumer: Processing tasks (non-blocking) ---")
    consumer_thread = threading.Thread(target=queue.start_consumer, kwargs={"blocking": False})
    consumer_thread.daemon = True
    consumer_thread.start()

    time.sleep(2)
    queue.stop_consumer()

    print(f"\nQueue length after processing: {queue.get_queue_length()}")


def demo_rate_limiting_fixed_window():
    print("\n" + "=" * 60)
    print("DEMO: Rate Limiting (Fixed Window)")
    print("=" * 60)

    limiter = FixedWindowRateLimiter(limit=5, window_size=60)

    print("\n--- Simulating 10 requests for user 'user123' ---")
    for i in range(10):
        allowed, remaining, ttl = limiter.is_allowed("user123")
        status = "ALLOWED" if allowed else "REJECTED"
        print(f"  Request {i + 1}: {status} (remaining: {remaining}, ttl: {ttl}s)")
        time.sleep(0.05)


def demo_rate_limiting_sliding_window():
    print("\n" + "=" * 60)
    print("DEMO: Rate Limiting (Sliding Window with Lua)")
    print("=" * 60)

    limiter = SlidingWindowRateLimiter(limit=5, window_size=60)

    print("\n--- Simulating 10 requests for user 'user456' ---")
    for i in range(10):
        allowed, remaining, ttl = limiter.is_allowed("user456")
        status = "ALLOWED" if allowed else "REJECTED"
        print(f"  Request {i + 1}: {status} (remaining: {remaining}, ttl: {ttl}s)")
        time.sleep(0.05)


def main():
    print("=" * 60)
    print("Lab5: Redis Queue & Rate Limiting Demo")
    print("=" * 60)

    try:
        demo_task_queue()
        demo_rate_limiting_fixed_window()
        demo_rate_limiting_sliding_window()

        print("\n" + "=" * 60)
        print("All demos completed!")
        print("=" * 60)

    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        print("Make sure Redis is running on localhost:6379")


if __name__ == "__main__":
    main()
