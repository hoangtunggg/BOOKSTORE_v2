import json
import logging
import pika
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from app.models import BehaviorEvent

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Consume behavior events from RabbitMQ and persist to BehaviorEvent table.'

    def handle(self, *args, **options):
        queue_name = settings.RABBITMQ_QUEUE
        parameters = pika.URLParameters(settings.RABBITMQ_URL)
        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()
        channel.queue_declare(queue=queue_name, durable=True)

        self.stdout.write(self.style.SUCCESS(f'Listening queue: {queue_name}'))

        def callback(ch, method, properties, body):
            try:
                payload = json.loads(body.decode('utf-8'))
                event_id = payload.get('event_id')
                if not event_id:
                    raise ValueError('event_id is required')

                BehaviorEvent.objects.get_or_create(
                    event_id=event_id,
                    defaults={
                        'event_type': payload.get('event_type', 'view_item'),
                        'event_time': payload.get('event_time', timezone.now()),
                        'user_id': payload.get('user_id'),
                        'session_id': payload.get('session_id', 'unknown-session'),
                        'product_id': payload.get('product_id'),
                        'category_id': payload.get('category_id'),
                        'brand_id': payload.get('brand_id'),
                        'query_text': payload.get('query_text', ''),
                        'payload': payload.get('payload', {}),
                        'weight': float(payload.get('weight', 1.0)),
                    },
                )
                ch.basic_ack(delivery_tag=method.delivery_tag)
            except Exception as exc:
                logger.exception('Failed processing event: %s', exc)
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

        channel.basic_qos(prefetch_count=20)
        channel.basic_consume(queue=queue_name, on_message_callback=callback)
        channel.start_consuming()
