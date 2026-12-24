import json
import logging
import socket

import pika

from app.core.config import settings

logger = logging.getLogger(__name__)
EXECUTION_QUEUE = "jkaiverse.executions"


def publish_execution(execution_id: str) -> bool:
    if not settings.rabbitmq_url:
        return False
    try:
        params = pika.URLParameters(settings.rabbitmq_url)
        params.socket_timeout = 3
        params.blocked_connection_timeout = 3
        connection = pika.BlockingConnection(params)
        try:
            channel = connection.channel()
            channel.queue_declare(queue=EXECUTION_QUEUE, durable=True)
            channel.basic_publish(
                exchange="",
                routing_key=EXECUTION_QUEUE,
                body=json.dumps({"execution_id": execution_id}),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=pika.DeliveryMode.Persistent,
                ),
                mandatory=True,
            )
        finally:
            connection.close()
        return True
    except (pika.exceptions.AMQPError, OSError, socket.timeout):
        logger.exception(
            "Could not publish execution wake-up for %s; database polling remains active",
            execution_id,
        )
        return False
