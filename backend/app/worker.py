import logging
import threading
import time
import uuid

import pika

from app.core.broker import EXECUTION_QUEUE
from app.core.config import settings
from app.core.observability import (
    configure_logging,
    configure_tracing,
    start_worker_metrics_server,
)
from app.db.database import init_database
from app.features.executions.service import run_next_execution

logger = logging.getLogger(__name__)


def _consume_wakeups(wakeup: threading.Event) -> None:
    if not settings.rabbitmq_url:
        return
    while True:
        try:
            params = pika.URLParameters(settings.rabbitmq_url)
            params.heartbeat = 600
            params.blocked_connection_timeout = 30
            connection = pika.BlockingConnection(params)
            channel = connection.channel()
            channel.queue_declare(queue=EXECUTION_QUEUE, durable=True)

            def on_message(channel, method, properties, body):
                channel.basic_ack(delivery_tag=method.delivery_tag)
                wakeup.set()

            channel.basic_consume(
                queue=EXECUTION_QUEUE,
                on_message_callback=on_message,
                auto_ack=False,
            )
            logger.info("Connected to RabbitMQ execution wake-up queue")
            channel.start_consuming()
        except (pika.exceptions.AMQPError, OSError):
            logger.exception("RabbitMQ consumer disconnected; retrying")
            time.sleep(2)
        finally:
            if "connection" in locals() and connection.is_open:
                connection.close()


def main() -> None:
    configure_logging()
    configure_tracing()
    init_database()
    start_worker_metrics_server()
    wakeup = threading.Event()
    if settings.rabbitmq_url:
        threading.Thread(
            target=_consume_wakeups,
            args=(wakeup,),
            name="rabbitmq-wakeups",
            daemon=True,
        ).start()

    worker_id = f"worker_{uuid.uuid4().hex[:12]}"
    while True:
        wakeup.wait(timeout=0.5)
        wakeup.clear()
        while run_next_execution(worker_id):
            pass


if __name__ == "__main__":
    main()
