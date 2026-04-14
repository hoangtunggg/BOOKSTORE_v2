import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import torch
    import torch.nn as nn
    from torch.utils.data import Dataset, DataLoader

    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


ACTION_WEIGHTS = {
    "search_query": 0.4,
    "view_item": 0.6,
    "add_to_cart": 1.0,
    "remove_from_cart": 0.7,
    "checkout_start": 1.2,
    "purchase_completed": 1.5,
}

ACTION_MAP = {
    "search_query": 1,
    "view_item": 2,
    "add_to_cart": 3,
    "remove_from_cart": 4,
    "checkout_start": 5,
    "purchase_completed": 6,
}


@dataclass
class SequenceConfig:
    max_seq_len: int = 50
    embedding_dim: int = 96
    hidden_dim: int = 192
    num_heads: int = 4
    num_layers: int = 2
    dropout: float = 0.2
    batch_size: int = 128
    epochs: int = 8
    lr: float = 1e-3
    weight_decay: float = 1e-5


class SequenceBehaviorService:
    """
    Service for sequence behavior embeddings.

    - Online inference prefers trained checkpoint if available.
    - Falls back to compact handcrafted vector when checkpoint/model unavailable.
    """

    def __init__(self, checkpoint_path: Optional[str] = None, config: Optional[SequenceConfig] = None):
        self.config = config or SequenceConfig()
        self.checkpoint_path = checkpoint_path or os.path.join(
            os.path.dirname(__file__), "checkpoints", "sequence_behavior_sasrec.pth"
        )
        self.meta_path = self.checkpoint_path.replace(".pth", ".meta.json")
        self.model = None
        self.device = None
        self.meta: Dict = {}
        self.product_vocab_size = 60000
        self.category_vocab_size = 2048

        if TORCH_AVAILABLE:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self._load_checkpoint_if_exists()

    def _load_checkpoint_if_exists(self):
        if not (os.path.exists(self.checkpoint_path) and os.path.exists(self.meta_path)):
            return
        try:
            with open(self.meta_path, "r", encoding="utf-8") as f:
                self.meta = json.load(f)
            self.product_vocab_size = int(self.meta.get("product_vocab_size", self.product_vocab_size))
            self.category_vocab_size = int(self.meta.get("category_vocab_size", self.category_vocab_size))
            cfg = self.meta.get("config", {})
            self.config = SequenceConfig(
                max_seq_len=int(cfg.get("max_seq_len", self.config.max_seq_len)),
                embedding_dim=int(cfg.get("embedding_dim", self.config.embedding_dim)),
                hidden_dim=int(cfg.get("hidden_dim", self.config.hidden_dim)),
                num_heads=int(cfg.get("num_heads", self.config.num_heads)),
                num_layers=int(cfg.get("num_layers", self.config.num_layers)),
                dropout=float(cfg.get("dropout", self.config.dropout)),
                batch_size=int(cfg.get("batch_size", self.config.batch_size)),
                epochs=int(cfg.get("epochs", self.config.epochs)),
                lr=float(cfg.get("lr", self.config.lr)),
                weight_decay=float(cfg.get("weight_decay", self.config.weight_decay)),
            )
            self.model = SASRecBehaviorModel(
                product_vocab_size=self.product_vocab_size,
                category_vocab_size=self.category_vocab_size,
                action_size=max(ACTION_MAP.values()) + 1,
                max_len=self.config.max_seq_len,
                emb_dim=self.config.embedding_dim,
                n_heads=self.config.num_heads,
                n_layers=self.config.num_layers,
                dropout=self.config.dropout,
                hidden_dim=self.config.hidden_dim,
            )
            state = torch.load(self.checkpoint_path, map_location=self.device)
            self.model.load_state_dict(state)
            self.model.to(self.device)
            self.model.eval()
        except Exception:
            self.model = None
            self.meta = {}

    def build_intent_embedding(self, events: List[Dict]) -> List[float]:
        if not events:
            return [0.0] * 16

        if self.model is not None and TORCH_AVAILABLE:
            try:
                return self._model_embedding(events)
            except Exception:
                pass

        return self._heuristic_embedding(events)

    def _event_to_ids(self, e: Dict) -> Tuple[int, int, int, float]:
        pid = int(e.get("product_id") or 0)
        cid = int(e.get("category_id") or 0)
        action = ACTION_MAP.get(e.get("event_type"), 0)
        weight = float(e.get("weight") or ACTION_WEIGHTS.get(e.get("event_type"), 1.0))
        return (
            pid % self.product_vocab_size,
            cid % self.category_vocab_size,
            action,
            weight,
        )

    def _pad(self, arr: List, val, max_len: int):
        arr = arr[-max_len:]
        pad_len = max_len - len(arr)
        if pad_len > 0:
            arr = [val] * pad_len + arr
        return arr

    def _model_embedding(self, events: List[Dict]) -> List[float]:
        items, cats, acts, weights = [], [], [], []
        for e in sorted(events, key=lambda x: str(x.get("event_time", ""))):
            i, c, a, w = self._event_to_ids(e)
            items.append(i)
            cats.append(c)
            acts.append(a)
            weights.append(w)

        max_len = self.config.max_seq_len
        item_t = torch.tensor([self._pad(items, 0, max_len)], dtype=torch.long, device=self.device)
        cat_t = torch.tensor([self._pad(cats, 0, max_len)], dtype=torch.long, device=self.device)
        act_t = torch.tensor([self._pad(acts, 0, max_len)], dtype=torch.long, device=self.device)
        w_t = torch.tensor([self._pad(weights, 0.0, max_len)], dtype=torch.float32, device=self.device)

        with torch.no_grad():
            emb = self.model.encode_sequence(item_t, cat_t, act_t, w_t).squeeze(0).cpu().numpy()
        return [float(round(x, 6)) for x in emb.tolist()]

    def _heuristic_embedding(self, events: List[Dict]) -> List[float]:
        counts = {k: 0 for k in ACTION_MAP}
        weighted = {k: 0.0 for k in ACTION_MAP}
        products = set()
        categories = set()
        brands = set()
        for e in events:
            et = e.get("event_type")
            w = float(e.get("weight") or ACTION_WEIGHTS.get(et, 1.0))
            if et in counts:
                counts[et] += 1
                weighted[et] += w
            if e.get("product_id"):
                products.add(int(e["product_id"]))
            if e.get("category_id"):
                categories.add(int(e["category_id"]))
            if e.get("brand_id"):
                brands.add(int(e["brand_id"]))

        n = max(1, len(events))
        vec = [
            weighted["search_query"] / n,
            weighted["view_item"] / n,
            weighted["add_to_cart"] / n,
            weighted["remove_from_cart"] / n,
            weighted["checkout_start"] / n,
            weighted["purchase_completed"] / n,
            len(products) / n,
            len(categories) / n,
            len(brands) / n,
            min(1.0, len(events) / 100.0),
            (counts["add_to_cart"] + counts["purchase_completed"]) / n,
            (counts["search_query"] + counts["view_item"]) / n,
            (counts["purchase_completed"]) / n,
            (counts["remove_from_cart"]) / n,
            (counts["checkout_start"]) / n,
            1.0 if counts["purchase_completed"] > 0 else 0.0,
        ]
        return [float(round(x, 6)) for x in vec]


if TORCH_AVAILABLE:
    class SASRecBehaviorModel(nn.Module):
        def __init__(
            self,
            product_vocab_size: int,
            category_vocab_size: int,
            action_size: int,
            max_len: int,
            emb_dim: int,
            n_heads: int,
            n_layers: int,
            dropout: float,
            hidden_dim: int,
        ):
            super().__init__()
            self.item_emb = nn.Embedding(product_vocab_size, emb_dim, padding_idx=0)
            self.cat_emb = nn.Embedding(category_vocab_size, emb_dim // 2, padding_idx=0)
            self.action_emb = nn.Embedding(action_size, emb_dim // 2, padding_idx=0)
            self.pos_emb = nn.Embedding(max_len, emb_dim * 2)
            self.weight_proj = nn.Linear(1, emb_dim * 2)
            encoder_layer = nn.TransformerEncoderLayer(
                d_model=emb_dim * 2,
                nhead=n_heads,
                dim_feedforward=hidden_dim * 2,
                dropout=dropout,
                batch_first=True,
                activation="gelu",
            )
            self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=n_layers)
            self.layer_norm = nn.LayerNorm(emb_dim * 2)
            self.dropout = nn.Dropout(dropout)
            self.intent_head = nn.Sequential(
                nn.Linear(emb_dim * 2, hidden_dim),
                nn.GELU(),
                nn.Dropout(dropout),
                nn.Linear(hidden_dim, 64),
            )
            self.next_item_head = nn.Linear(emb_dim * 2, product_vocab_size)

        def _base(self, item_seq, cat_seq, action_seq, weight_seq):
            bsz, seqlen = item_seq.shape
            pos = torch.arange(seqlen, device=item_seq.device).unsqueeze(0).expand(bsz, -1)
            x = torch.cat(
                [
                    self.item_emb(item_seq),
                    self.cat_emb(cat_seq),
                    self.action_emb(action_seq),
                ],
                dim=-1,
            )
            x = x + self.pos_emb(pos) + self.weight_proj(weight_seq.unsqueeze(-1))
            x = self.layer_norm(self.dropout(x))
            x = self.encoder(x)
            return x

        def forward(self, item_seq, cat_seq, action_seq, weight_seq):
            h = self._base(item_seq, cat_seq, action_seq, weight_seq)
            last = h[:, -1, :]
            return self.next_item_head(last)

        def encode_sequence(self, item_seq, cat_seq, action_seq, weight_seq):
            h = self._base(item_seq, cat_seq, action_seq, weight_seq)
            last = h[:, -1, :]
            return self.intent_head(last)


    class BehaviorSequenceDataset(Dataset):
        def __init__(self, sequences: List[Dict], max_len: int):
            self.samples = sequences
            self.max_len = max_len

        def __len__(self):
            return len(self.samples)

        def _pad(self, arr, val):
            arr = arr[-self.max_len :]
            if len(arr) < self.max_len:
                arr = [val] * (self.max_len - len(arr)) + arr
            return arr

        def __getitem__(self, idx):
            s = self.samples[idx]
            return {
                "item_seq": torch.tensor(self._pad(s["items"], 0), dtype=torch.long),
                "cat_seq": torch.tensor(self._pad(s["cats"], 0), dtype=torch.long),
                "act_seq": torch.tensor(self._pad(s["acts"], 0), dtype=torch.long),
                "weight_seq": torch.tensor(self._pad(s["weights"], 0.0), dtype=torch.float32),
                "target_item": torch.tensor(s["target_item"], dtype=torch.long),
            }


def build_large_training_sequences(
    events: List[Dict],
    product_vocab_size: int = 60000,
    category_vocab_size: int = 2048,
    min_seq_len: int = 3,
) -> List[Dict]:
    """
    Build large training set from raw events.
    One user's long history contributes many sliding-window samples.
    """
    grouped: Dict[Tuple[int, str], List[Dict]] = {}
    for e in events:
        uid = e.get("user_id")
        sid = e.get("session_id")
        key = (int(uid) if uid is not None else -1, str(sid or ""))
        grouped.setdefault(key, []).append(e)

    samples: List[Dict] = []
    for evs in grouped.values():
        evs = sorted(evs, key=lambda x: str(x.get("event_time", "")))
        items, cats, acts, weights = [], [], [], []
        for e in evs:
            pid = int(e.get("product_id") or 0) % product_vocab_size
            if pid == 0:
                continue
            cid = int(e.get("category_id") or 0) % category_vocab_size
            act = ACTION_MAP.get(e.get("event_type"), 0)
            wt = float(e.get("weight") or ACTION_WEIGHTS.get(e.get("event_type"), 1.0))
            items.append(pid)
            cats.append(cid)
            acts.append(act)
            weights.append(wt)

        if len(items) < min_seq_len + 1:
            continue

        for t in range(min_seq_len, len(items)):
            samples.append(
                {
                    "items": items[:t],
                    "cats": cats[:t],
                    "acts": acts[:t],
                    "weights": weights[:t],
                    "target_item": items[t],
                }
            )
    return samples


def train_sasrec_model(
    train_sequences: List[Dict],
    val_sequences: List[Dict],
    product_vocab_size: int,
    category_vocab_size: int,
    output_dir: str,
    config: Optional[SequenceConfig] = None,
) -> Dict:
    if not TORCH_AVAILABLE:
        raise ImportError("torch is required for training")

    cfg = config or SequenceConfig()
    os.makedirs(output_dir, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = SASRecBehaviorModel(
        product_vocab_size=product_vocab_size,
        category_vocab_size=category_vocab_size,
        action_size=max(ACTION_MAP.values()) + 1,
        max_len=cfg.max_seq_len,
        emb_dim=cfg.embedding_dim,
        n_heads=cfg.num_heads,
        n_layers=cfg.num_layers,
        dropout=cfg.dropout,
        hidden_dim=cfg.hidden_dim,
    ).to(device)

    train_ds = BehaviorSequenceDataset(train_sequences, cfg.max_seq_len)
    val_ds = BehaviorSequenceDataset(val_sequences, cfg.max_seq_len)
    train_loader = DataLoader(train_ds, batch_size=cfg.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=cfg.batch_size, shuffle=False, num_workers=0)

    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    criterion = nn.CrossEntropyLoss()

    best_val = float("inf")
    best_path = os.path.join(output_dir, "sequence_behavior_sasrec.pth")
    for _ in range(cfg.epochs):
        model.train()
        for b in train_loader:
            item_seq = b["item_seq"].to(device)
            cat_seq = b["cat_seq"].to(device)
            act_seq = b["act_seq"].to(device)
            weight_seq = b["weight_seq"].to(device)
            y = b["target_item"].to(device)

            optimizer.zero_grad()
            logits = model(item_seq, cat_seq, act_seq, weight_seq)
            loss = criterion(logits, y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

        model.eval()
        losses = []
        with torch.no_grad():
            for b in val_loader:
                logits = model(
                    b["item_seq"].to(device),
                    b["cat_seq"].to(device),
                    b["act_seq"].to(device),
                    b["weight_seq"].to(device),
                )
                y = b["target_item"].to(device)
                losses.append(float(criterion(logits, y).item()))
        val_loss = float(np.mean(losses)) if losses else float("inf")
        if val_loss < best_val:
            best_val = val_loss
            torch.save(model.state_dict(), best_path)

    meta = {
        "product_vocab_size": product_vocab_size,
        "category_vocab_size": category_vocab_size,
        "best_val_loss": best_val,
        "config": cfg.__dict__,
    }
    meta_path = best_path.replace(".pth", ".meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return {"checkpoint_path": best_path, "meta_path": meta_path, "best_val_loss": best_val}

