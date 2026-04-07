"""
Deep Learning models for customer behavior analysis.
These models require PyTorch and are optional.
"""

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


if TORCH_AVAILABLE:
    class BehaviorModel(nn.Module):
        """
        Deep Learning model for customer behavior analysis.
        Multi-head output for different prediction tasks.
        """
        
        def __init__(
            self,
            num_customers: int = 10000,
            num_products: int = 5000,
            num_categories: int = 100,
            num_brands: int = 50,
            customer_embedding_dim: int = 64,
            product_embedding_dim: int = 64,
            hidden_dims: list = None,
            dropout: float = 0.3
        ):
            super(BehaviorModel, self).__init__()
            if hidden_dims is None:
                hidden_dims = [256, 128, 64]
            
            # Embedding layers
            self.customer_embedding = nn.Embedding(num_customers, customer_embedding_dim)
            self.product_embedding = nn.Embedding(num_products, product_embedding_dim)
            self.category_embedding = nn.Embedding(num_categories, 32)
            self.brand_embedding = nn.Embedding(num_brands, 32)
            
            self.numeric_features_dim = 10
            input_dim = customer_embedding_dim + product_embedding_dim + 32 + 32 + self.numeric_features_dim
            
            # Hidden layers
            layers = []
            prev_dim = input_dim
            for hidden_dim in hidden_dims:
                layers.extend([
                    nn.Linear(prev_dim, hidden_dim),
                    nn.BatchNorm1d(hidden_dim),
                    nn.ReLU(),
                    nn.Dropout(dropout)
                ])
                prev_dim = hidden_dim
            
            self.hidden_layers = nn.Sequential(*layers)
            final_dim = hidden_dims[-1]
            
            # Output heads
            self.segment_head = nn.Linear(final_dim, 4)
            self.intent_head = nn.Sequential(nn.Linear(final_dim, 1), nn.Sigmoid())
            self.price_sensitivity_head = nn.Sequential(nn.Linear(final_dim, 1), nn.Sigmoid())
            self.category_preference_head = nn.Linear(final_dim, num_categories)
            self.brand_preference_head = nn.Linear(final_dim, num_brands)
        
        def forward(self, customer_ids, product_ids, category_ids, brand_ids, numeric_features):
            customer_emb = self.customer_embedding(customer_ids)
            product_emb = self.product_embedding(product_ids).mean(dim=1)
            category_emb = self.category_embedding(category_ids).mean(dim=1)
            brand_emb = self.brand_embedding(brand_ids).mean(dim=1)
            
            x = torch.cat([customer_emb, product_emb, category_emb, brand_emb, numeric_features], dim=1)
            x = self.hidden_layers(x)
            
            return {
                'segment_logits': self.segment_head(x),
                'intent_score': self.intent_head(x).squeeze(-1),
                'price_sensitivity': self.price_sensitivity_head(x).squeeze(-1),
                'category_preferences': torch.sigmoid(self.category_preference_head(x)),
                'brand_preferences': torch.sigmoid(self.brand_preference_head(x))
            }


    class ProductRecommendationModel(nn.Module):
        """Model for product recommendations."""
        
        def __init__(self, num_customers=10000, num_products=5000, embedding_dim=64, hidden_dim=128):
            super(ProductRecommendationModel, self).__init__()
            self.customer_embedding = nn.Embedding(num_customers, embedding_dim)
            self.product_embedding = nn.Embedding(num_products, embedding_dim)
            self.mlp = nn.Sequential(
                nn.Linear(embedding_dim * 2, hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.ReLU(),
                nn.Linear(hidden_dim // 2, 1)
            )
        
        def forward(self, customer_ids, product_ids):
            customer_emb = self.customer_embedding(customer_ids)
            product_emb = self.product_embedding(product_ids)
            x = torch.cat([customer_emb, product_emb], dim=1)
            return self.mlp(x).squeeze(-1)


    def create_behavior_model(config=None):
        config = config or {}
        return BehaviorModel(
            num_customers=config.get('num_customers', 10000),
            num_products=config.get('num_products', 5000),
            num_categories=config.get('num_categories', 100),
            num_brands=config.get('num_brands', 50),
            hidden_dims=config.get('hidden_dims', [256, 128, 64]),
            dropout=config.get('dropout', 0.3)
        )


    def create_recommendation_model(config=None):
        config = config or {}
        return ProductRecommendationModel(
            num_customers=config.get('num_customers', 10000),
            num_products=config.get('num_products', 5000),
            embedding_dim=config.get('embedding_dim', 64),
            hidden_dim=config.get('hidden_dim', 128)
        )

else:
    # Stub implementations when PyTorch is not available
    class BehaviorModel:
        def __init__(self, *args, **kwargs):
            raise ImportError("PyTorch required. Install: pip install torch")
    
    class ProductRecommendationModel:
        def __init__(self, *args, **kwargs):
            raise ImportError("PyTorch required. Install: pip install torch")
    
    def create_behavior_model(config=None):
        raise ImportError("PyTorch required. Install: pip install torch")
    
    def create_recommendation_model(config=None):
        raise ImportError("PyTorch required. Install: pip install torch")
