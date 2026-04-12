from collections import Counter

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


if TORCH_AVAILABLE:
    class SequenceBehaviorModel(nn.Module):
        def __init__(self, vocab_size=6000, action_size=8, emb_dim=64, hidden_dim=128):
            super().__init__()
            self.item_emb = nn.Embedding(vocab_size, emb_dim)
            self.action_emb = nn.Embedding(action_size, emb_dim)
            self.lstm = nn.LSTM(input_size=emb_dim * 2, hidden_size=hidden_dim, batch_first=True)
            self.intent_head = nn.Linear(hidden_dim, 64)

        def forward(self, item_seq, action_seq):
            x = torch.cat([self.item_emb(item_seq), self.action_emb(action_seq)], dim=-1)
            out, _ = self.lstm(x)
            return self.intent_head(out[:, -1, :])


class SequenceBehaviorService:
    action_map = {
        'search_query': 1,
        'view_item': 2,
        'add_to_cart': 3,
        'remove_from_cart': 4,
        'checkout_start': 5,
        'purchase_completed': 6,
    }

    def build_intent_embedding(self, events):
        if not events:
            return [0.0] * 8
        counts = Counter(e.get('event_type') for e in events)
        total = max(1, sum(counts.values()))
        vec = [
            round(counts.get('search_query', 0) / total, 4),
            round(counts.get('view_item', 0) / total, 4),
            round(counts.get('add_to_cart', 0) / total, 4),
            round(counts.get('remove_from_cart', 0) / total, 4),
            round(counts.get('checkout_start', 0) / total, 4),
            round(counts.get('purchase_completed', 0) / total, 4),
            round(len(set([e.get('product_id') for e in events if e.get('product_id')])) / total, 4),
            round(len(events) / 100.0, 4),
        ]
        return vec
