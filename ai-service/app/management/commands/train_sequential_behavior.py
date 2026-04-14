import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from app.models import BehaviorEvent
from behavior_model.sequential import (
    SequenceConfig,
    build_large_training_sequences,
    train_sasrec_model,
)


class Command(BaseCommand):
    help = "Train sequential behavior model (SASRec-like) from BehaviorEvent."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=120)
        parser.add_argument("--min-events", type=int, default=20000)
        parser.add_argument("--epochs", type=int, default=8)
        parser.add_argument("--batch-size", type=int, default=128)
        parser.add_argument("--max-seq-len", type=int, default=50)
        parser.add_argument("--output-dir", type=str, default="/app/behavior_model/checkpoints")

    def handle(self, *args, **opts):
        start_time = timezone.now() - timedelta(days=opts["days"])
        events_qs = BehaviorEvent.objects.filter(event_time__gte=start_time).order_by("event_time")
        events = list(
            events_qs.values(
                "event_id",
                "event_type",
                "event_time",
                "user_id",
                "session_id",
                "product_id",
                "category_id",
                "brand_id",
                "weight",
            )
        )

        if len(events) < opts["min_events"]:
            self.stdout.write(
                self.style.WARNING(
                    f"Insufficient events: {len(events)} < min-events={opts['min_events']}. "
                    "Increase data collection window or lower --min-events."
                )
            )
            return

        self.stdout.write(self.style.SUCCESS(f"Loaded events: {len(events)}"))
        product_vocab = max([int(e.get("product_id") or 0) for e in events] + [1000]) + 1
        category_vocab = max([int(e.get("category_id") or 0) for e in events] + [256]) + 1

        sequences = build_large_training_sequences(
            events,
            product_vocab_size=min(product_vocab, 200000),
            category_vocab_size=min(category_vocab, 8192),
            min_seq_len=3,
        )
        if len(sequences) < 2000:
            self.stdout.write(
                self.style.WARNING(
                    f"Insufficient sequences for stable training: {len(sequences)}"
                )
            )
            return

        random.seed(42)
        random.shuffle(sequences)
        split = int(len(sequences) * 0.9)
        train_sequences = sequences[:split]
        val_sequences = sequences[split:]
        self.stdout.write(
            self.style.SUCCESS(
                f"Train sequences: {len(train_sequences)}, Val sequences: {len(val_sequences)}"
            )
        )

        cfg = SequenceConfig(
            max_seq_len=opts["max_seq_len"],
            batch_size=opts["batch_size"],
            epochs=opts["epochs"],
            embedding_dim=96,
            hidden_dim=192,
            num_heads=4,
            num_layers=2,
            dropout=0.2,
            lr=1e-3,
            weight_decay=1e-5,
        )
        result = train_sasrec_model(
            train_sequences=train_sequences,
            val_sequences=val_sequences,
            product_vocab_size=min(product_vocab, 200000),
            category_vocab_size=min(category_vocab, 8192),
            output_dir=opts["output_dir"],
            config=cfg,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Training completed. Checkpoint: {result['checkpoint_path']} | "
                f"val_loss={result['best_val_loss']:.6f}"
            )
        )

