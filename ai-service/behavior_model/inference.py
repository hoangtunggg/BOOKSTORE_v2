import os
import requests
from typing import Dict, List, Optional

# Try to import torch, but make it optional
try:
    import torch
    import numpy as np
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    np = None

try:
    from django.conf import settings
except ImportError:
    # For standalone testing
    class settings:
        ORDER_SERVICE_URL = 'http://localhost:8006'
        PRODUCT_SERVICE_URL = 'http://localhost:8003'

# Segment mapping
SEGMENTS = ['budget', 'mid_range', 'premium', 'new']


class BehaviorAnalyzer:
    """
    Inference class for customer behavior analysis.
    Uses rule-based analysis by default, deep learning model when available.
    """
    
    def __init__(self, model_path: str = None):
        self.model = None
        self.device = None
        
        if TORCH_AVAILABLE:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            self.model_path = model_path or os.path.join(
                os.path.dirname(__file__), 'checkpoints', 'behavior_model.pth'
            )
            self._load_model()
    
    def _load_model(self):
        """Load the trained model if available."""
        if not TORCH_AVAILABLE:
            return
        if os.path.exists(self.model_path):
            from .model import create_behavior_model
            self.model = create_behavior_model()
            self.model.load_state_dict(torch.load(self.model_path, map_location=self.device))
            self.model.to(self.device)
            self.model.eval()
    
    def analyze(self, customer_id: int, orders: List[Dict]) -> Dict:
        """
        Analyze customer behavior.
        
        Args:
            customer_id: Customer ID
            orders: List of order dictionaries from order-service
        
        Returns:
            Analysis results with segment, preferences, etc.
        """
        # If model is not loaded, use rule-based analysis
        if self.model is None:
            return self._rule_based_analysis(customer_id, orders)
        
        return self._model_based_analysis(customer_id, orders)
    
    def _rule_based_analysis(self, customer_id: int, orders: List[Dict]) -> Dict:
        """Rule-based fallback when model is not available."""
        if not orders:
            return {
                'segment': 'new',
                'intent_score': 0.3,
                'price_sensitivity': 0.5,
                'favorite_categories': [],
                'favorite_brands': [],
                'preferred_price_range': {'min': 0, 'max': 0}
            }
        
        # Calculate statistics
        total_spent = sum(float(o.get('total', 0)) for o in orders)
        avg_order_value = total_spent / len(orders) if orders else 0
        
        # Determine segment based on average order value
        if avg_order_value >= 1000:
            segment = 'premium'
        elif avg_order_value >= 300:
            segment = 'mid_range'
        else:
            segment = 'budget'
        
        # Extract categories and brands from order items
        categories = []
        brands = []
        prices = []
        
        for order in orders:
            for item in order.get('items', []):
                if item.get('category_id'):
                    categories.append(item['category_id'])
                if item.get('brand_id'):
                    brands.append(item['brand_id'])
                if item.get('price'):
                    prices.append(float(item['price']))
        
        # Get top categories and brands
        favorite_categories = list(set(categories))[:5]
        favorite_brands = list(set(brands))[:5]
        
        # Price range
        price_range = {
            'min': min(prices) if prices else 0,
            'max': max(prices) if prices else 0
        }
        
        # Calculate purchase intent based on recency
        intent_score = min(0.9, 0.5 + len(orders) * 0.05)
        
        # Price sensitivity (inverse of avg order value normalized)
        price_sensitivity = max(0.1, 1.0 - (avg_order_value / 2000))
        
        return {
            'segment': segment,
            'intent_score': round(intent_score, 2),
            'price_sensitivity': round(price_sensitivity, 2),
            'favorite_categories': favorite_categories,
            'favorite_brands': favorite_brands,
            'preferred_price_range': price_range
        }
    
    def _model_based_analysis(self, customer_id: int, orders: List[Dict]) -> Dict:
        """Use trained model for analysis."""
        # Prepare input tensors
        features = self._prepare_features(customer_id, orders)
        
        with torch.no_grad():
            outputs = self.model(**features)
        
        # Process outputs
        segment_idx = outputs['segment_logits'].argmax(dim=1).item()
        segment = SEGMENTS[segment_idx]
        
        intent_score = outputs['intent_score'].item()
        price_sensitivity = outputs['price_sensitivity'].item()
        
        # Get top categories and brands
        cat_prefs = outputs['category_preferences'].squeeze().cpu().numpy()
        brand_prefs = outputs['brand_preferences'].squeeze().cpu().numpy()
        
        top_categories = np.argsort(cat_prefs)[-5:][::-1].tolist()
        top_brands = np.argsort(brand_prefs)[-5:][::-1].tolist()
        
        return {
            'segment': segment,
            'intent_score': round(float(intent_score), 2),
            'price_sensitivity': round(float(price_sensitivity), 2),
            'favorite_categories': top_categories,
            'favorite_brands': top_brands,
            'preferred_price_range': self._calculate_price_range(orders)
        }
    
    def _prepare_features(self, customer_id: int, orders: List[Dict]) -> Dict:
        """Prepare input features for the model."""
        # This is a simplified version - in production, you'd have proper encoding
        batch_size = 1
        max_products = 10
        max_categories = 5
        max_brands = 5
        
        customer_ids = torch.tensor([customer_id % 10000], dtype=torch.long, device=self.device)
        
        # Extract product IDs from orders
        product_ids = []
        category_ids = []
        brand_ids = []
        
        for order in orders:
            for item in order.get('items', []):
                if item.get('product_id'):
                    product_ids.append(item['product_id'] % 5000)
                if item.get('category_id'):
                    category_ids.append(item['category_id'] % 100)
                if item.get('brand_id'):
                    brand_ids.append(item['brand_id'] % 50)
        
        # Pad sequences
        product_ids = (product_ids + [0] * max_products)[:max_products]
        category_ids = (category_ids + [0] * max_categories)[:max_categories]
        brand_ids = (brand_ids + [0] * max_brands)[:max_brands]
        
        # Numeric features
        total_orders = len(orders)
        total_spent = sum(float(o.get('total', 0)) for o in orders)
        avg_order_value = total_spent / total_orders if total_orders > 0 else 0
        
        numeric_features = torch.tensor([[
            total_orders,
            total_spent / 10000,  # Normalize
            avg_order_value / 1000,  # Normalize
            0, 0, 0, 0, 0, 0, 0  # Placeholder for other features
        ]], dtype=torch.float32, device=self.device)
        
        return {
            'customer_ids': customer_ids,
            'product_ids': torch.tensor([product_ids], dtype=torch.long, device=self.device),
            'category_ids': torch.tensor([category_ids], dtype=torch.long, device=self.device),
            'brand_ids': torch.tensor([brand_ids], dtype=torch.long, device=self.device),
            'numeric_features': numeric_features
        }
    
    def _calculate_price_range(self, orders: List[Dict]) -> Dict:
        """Calculate preferred price range from orders."""
        prices = []
        for order in orders:
            for item in order.get('items', []):
                if item.get('price'):
                    prices.append(float(item['price']))
        
        if not prices:
            return {'min': 0, 'max': 0}
        
        return {
            'min': round(min(prices), 2),
            'max': round(max(prices), 2)
        }


class ProductRecommender:
    """
    Product recommendation using behavior analysis and collaborative filtering.
    """
    
    def __init__(self, model_path: str = None):
        self.model = None
        self.device = None
        
        if TORCH_AVAILABLE:
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            self.model_path = model_path or os.path.join(
                os.path.dirname(__file__), 'checkpoints', 'recommendation_model.pth'
            )
            self._load_model()
    
    def _load_model(self):
        """Load the trained model if available."""
        if not TORCH_AVAILABLE:
            return
        if os.path.exists(self.model_path):
            from .model import create_recommendation_model
            self.model = create_recommendation_model()
            self.model.load_state_dict(torch.load(self.model_path, map_location=self.device))
            self.model.to(self.device)
            self.model.eval()
    
    def recommend(
        self,
        customer_id: int,
        behavior: Optional[object] = None,
        category: Optional[int] = None,
        budget: Optional[float] = None,
        limit: int = 5
    ) -> List[Dict]:
        """
        Get product recommendations for a customer.
        
        Args:
            customer_id: Customer ID
            behavior: CustomerBehavior object
            category: Category ID filter
            budget: Maximum budget
            limit: Number of recommendations
        
        Returns:
            List of product recommendations with scores
        """
        # Fetch products from product-service
        products = self._fetch_products(category, budget)
        
        if not products:
            return []
        
        # If model is not loaded, use rule-based recommendations
        if self.model is None:
            return self._rule_based_recommendations(products, behavior, limit)
        
        return self._model_based_recommendations(customer_id, products, limit)
    
    def _fetch_products(self, category: Optional[int], budget: Optional[float]) -> List[Dict]:
        """Fetch products from product-service."""
        try:
            params = {'status': 'active'}
            if category:
                params['category'] = category
            if budget:
                params['max_price'] = budget
            
            response = requests.get(
                f"{settings.PRODUCT_SERVICE_URL}/api/products/",
                params=params,
                timeout=5
            )
            if response.status_code == 200:
                return response.json().get('results', [])[:50]  # Limit for performance
        except Exception:
            pass
        return []
    
    def _rule_based_recommendations(
        self,
        products: List[Dict],
        behavior: Optional[object],
        limit: int
    ) -> List[Dict]:
        """Rule-based recommendations when model is not available."""
        recommendations = []
        
        for product in products:
            score = 0.5  # Base score
            reason_parts = []
            
            if behavior:
                # Boost score if product category matches preferences
                if product.get('category_id') in behavior.favorite_categories:
                    score += 0.2
                    reason_parts.append("Matches your preferred category")
                
                # Boost score if brand matches preferences
                if product.get('brand_id') in behavior.favorite_brands:
                    score += 0.15
                    reason_parts.append("From a brand you like")
                
                # Price range match
                price = float(product.get('current_price', product.get('base_price', 0)))
                if behavior.preferred_price_range:
                    min_price = behavior.preferred_price_range.get('min', 0)
                    max_price = behavior.preferred_price_range.get('max', float('inf'))
                    if min_price <= price <= max_price:
                        score += 0.1
                        reason_parts.append("Within your typical price range")
            
            # Boost featured products
            if product.get('is_featured'):
                score += 0.1
                reason_parts.append("Featured product")
            
            # Boost highly rated products
            if product.get('rating_avg', 0) >= 4.0:
                score += 0.05
                reason_parts.append(f"Highly rated ({product.get('rating_avg', 0):.1f}★)")
            
            recommendations.append({
                'product_id': product['id'],
                'product_name': product.get('name', ''),
                'price': float(product.get('current_price', product.get('base_price', 0))),
                'image': product.get('thumbnail', ''),
                'score': round(min(1.0, score), 2),
                'reason': '. '.join(reason_parts) if reason_parts else 'Recommended for you'
            })
        
        # Sort by score and limit
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:limit]
    
    def _model_based_recommendations(
        self,
        customer_id: int,
        products: List[Dict],
        limit: int
    ) -> List[Dict]:
        """Use trained model for recommendations."""
        recommendations = []
        
        customer_tensor = torch.tensor(
            [customer_id % 10000] * len(products),
            dtype=torch.long,
            device=self.device
        )
        product_tensor = torch.tensor(
            [p['id'] % 5000 for p in products],
            dtype=torch.long,
            device=self.device
        )
        
        with torch.no_grad():
            scores = self.model(customer_tensor, product_tensor)
            scores = torch.sigmoid(scores).cpu().numpy()
        
        for i, product in enumerate(products):
            recommendations.append({
                'product_id': product['id'],
                'product_name': product.get('name', ''),
                'price': float(product.get('current_price', product.get('base_price', 0))),
                'image': product.get('thumbnail', ''),
                'score': round(float(scores[i]), 2),
                'reason': 'Recommended based on your behavior'
            })
        
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        return recommendations[:limit]
