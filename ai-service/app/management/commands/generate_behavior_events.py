import random
import uuid
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from app.models import BehaviorEvent


ACTION_WEIGHTS = {
    'search_query': 0.4,
    'view_item': 0.6,
    'add_to_cart': 1.0,
    'remove_from_cart': 0.7,
    'checkout_start': 1.2,
    'purchase_completed': 1.5,
}


class Command(BaseCommand):
    help = 'Generate large synthetic behavior events for pretraining.'

    def add_arguments(self, parser):
        parser.add_argument('--users', type=int, default=1200)
        parser.add_argument('--sessions-per-user', type=int, default=8)
        parser.add_argument('--events-per-session', type=int, default=8)
        parser.add_argument('--product-max-id', type=int, default=500)
        parser.add_argument('--category-max-id', type=int, default=60)
        parser.add_argument('--brand-max-id', type=int, default=40)
        parser.add_argument('--days-back', type=int, default=120)
        parser.add_argument('--batch-size', type=int, default=2000)

    def handle(self, *args, **opts):
        users = opts['users']
        sessions_per_user = opts['sessions_per_user']
        events_per_session = opts['events_per_session']
        product_max_id = opts['product_max_id']
        category_max_id = opts['category_max_id']
        brand_max_id = opts['brand_max_id']
        days_back = opts['days_back']
        batch_size = opts['batch_size']

        self.stdout.write(self.style.SUCCESS('Generating synthetic behavior events...'))

        now = timezone.now()
        events = []
        total = 0

        for user_id in range(1, users + 1):
            for _ in range(sessions_per_user):
                session_id = f'synth-{user_id}-{uuid.uuid4().hex[:10]}'
                session_start = now - timedelta(days=random.randint(0, days_back), hours=random.randint(0, 23), minutes=random.randint(0, 59))

                interested_products = [random.randint(1, product_max_id) for _ in range(6)]
                interested_cat = random.randint(1, category_max_id)
                interested_brand = random.randint(1, brand_max_id)

                base_flow = ['search_query', 'view_item', 'view_item', 'add_to_cart', 'view_item', 'checkout_start', 'purchase_completed']

                for i in range(events_per_session):
                    if i < len(base_flow):
                        et = base_flow[i]
                    else:
                        et = random.choices(
                            ['search_query', 'view_item', 'add_to_cart', 'remove_from_cart', 'checkout_start', 'purchase_completed'],
                            weights=[20, 45, 18, 6, 6, 5],
                            k=1,
                        )[0]

                    product_id = random.choice(interested_products) if et != 'search_query' else None
                    category_id = interested_cat if et != 'search_query' else random.randint(1, category_max_id)
                    brand_id = interested_brand if product_id else random.randint(1, brand_max_id)
                    query_text = ''
                    if et == 'search_query':
                        query_text = random.choice([
                            'dien thoai gia re', 'laptop van phong', 'tai nghe bluetooth', 'pin trau camera dep', 'gia duoi 10 trieu'
                        ])

                    event_time = session_start + timedelta(minutes=i * random.randint(1, 4), seconds=random.randint(0, 59))

                    events.append(
                        BehaviorEvent(
                            event_id=f'synth-{uuid.uuid4().hex}',
                            event_type=et,
                            event_time=event_time,
                            user_id=user_id,
                            session_id=session_id,
                            product_id=product_id,
                            category_id=category_id,
                            brand_id=brand_id,
                            query_text=query_text,
                            payload={'synthetic': True, 'step': i},
                            weight=ACTION_WEIGHTS[et],
                        )
                    )

                    if len(events) >= batch_size:
                        BehaviorEvent.objects.bulk_create(events, batch_size=batch_size)
                        total += len(events)
                        events = []

        if events:
            BehaviorEvent.objects.bulk_create(events, batch_size=batch_size)
            total += len(events)

        self.stdout.write(self.style.SUCCESS(f'Generated {total} synthetic events.'))
