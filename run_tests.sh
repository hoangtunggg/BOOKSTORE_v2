#!/bin/bash

# 🚀 Quick Test Script for E-Commerce + AI System
# Usage: bash run_tests.sh

set -e

PROJECT_DIR="/home/htung/kiemtra01_04.04_tunglh"
API_GATEWAY="http://localhost:8000"
PRODUCT_SERVICE="http://localhost:8003"
AI_SERVICE="http://localhost:8010"

echo "================================"
echo "🧪 E-Commerce + AI System Tests"
echo "================================"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to test endpoint
test_endpoint() {
    local name=$1
    local url=$2
    local method=${3:-GET}
    local data=$4
    
    echo -n "Testing $name ... "
    
    if [ "$method" = "POST" ]; then
        response=$(curl -s -w "\n%{http_code}" -X POST "$url" \
            -H "Content-Type: application/json" \
            -d "$data" 2>/dev/null || echo "000")
    else
        response=$(curl -s -w "\n%{http_code}" "$url" 2>/dev/null || echo "000")
    fi
    
    http_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | head -n-1)
    
    if [ "$http_code" = "200" ] || [ "$http_code" = "201" ]; then
        echo -e "${GREEN}✅ OK (HTTP $http_code)${NC}"
        echo "$body" | jq . 2>/dev/null | head -n 20
    else
        echo -e "${RED}❌ FAILED (HTTP $http_code)${NC}"
    fi
    echo ""
}

# Ensure required Postgres databases exist (handles pre-existing volume cases)
ensure_postgres_dbs() {
    echo "Ensuring PostgreSQL databases exist..."
    local dbs=("product_db" "cart_db" "order_db" "auth_db" "ai_db")
    for db in "${dbs[@]}"; do
        docker-compose exec -T postgres-db sh -lc \
            "psql -U tunglh_user -d tunglh_postgres -tAc \"SELECT 1 FROM pg_database WHERE datname='${db}'\" | grep -q 1 || psql -U tunglh_user -d tunglh_postgres -c \"CREATE DATABASE ${db} OWNER tunglh_user;\"" \
            >/dev/null
    done
    echo -e "${GREEN}✅ PostgreSQL databases are ready${NC}"
}

# Check if Docker is running
echo "📋 Prerequisites Check"
echo "─────────────────────"
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker not found${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Docker installed${NC}"

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose not found${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Docker Compose installed${NC}"

echo ""
echo "🚀 Starting Docker Compose..."
echo "─────────────────────────────"
cd "$PROJECT_DIR"

echo "Launching services (this may take 2-5 minutes)..."
echo "You can stop with: Ctrl+C"
echo ""

# Run docker-compose in background
docker-compose up -d --build 2>&1 | grep -E "Creating|Starting|pulling|Building"

# Ensure databases exist after startup
ensure_postgres_dbs

# Wait for services
echo ""
echo "⏳ Waiting for services to start (30 seconds)..."
sleep 30

# Test connectivity
echo ""
echo "🔍 Testing Service Connectivity"
echo "───────────────────────────────"

test_endpoint "API Gateway Health" "$API_GATEWAY/health/"
test_endpoint "Product Service" "$PRODUCT_SERVICE/products/?limit=1"
test_endpoint "AI Service Health" "$AI_SERVICE/api/ai/health/"

# Test key features
echo ""
echo "✨ Testing New Features"
echo "──────────────────────"

# 1. Product List
test_endpoint "List Products" "$PRODUCT_SERVICE/products/?limit=3"

# 2. Categories
test_endpoint "List Categories" "$PRODUCT_SERVICE/categories/"

# 3. AI Behavior Analysis
test_endpoint "Analyze Behavior" "$AI_SERVICE/api/ai/analyze-behavior/" "POST" '{"customer_id": 1}'

# 4. AI Recommendations
test_endpoint "Get Recommendations" "$AI_SERVICE/api/ai/recommend/" "POST" '{"customer_id": 1, "limit": 3}'

# 5. AI Chat
test_endpoint "AI Chat" "$AI_SERVICE/api/ai/chat/" "POST" '{"customer_id": 1, "message": "Tư vấn laptop"}'

# 6. Knowledge Search
test_endpoint "Search Knowledge" "$AI_SERVICE/api/ai/knowledge/search/?q=b%E1%BA%A3o+h%C3%A0nh"

echo ""
echo "================================"
echo "✅ All Tests Completed!"
echo "================================"
echo ""
echo "📝 Next Steps:"
echo "1. Open browser to view system:"
echo "   - Store: http://localhost:8000/store/"
echo "   - AI Chat: http://localhost:8000/store/ai/chat/"
echo "   - Product Admin: http://localhost:8003/admin/ (user: admin, pass: admin)"
echo "   - AI Admin: http://localhost:8010/admin/"
echo ""
echo "2. View logs:"
echo "   docker-compose logs -f [service-name]"
echo ""
echo "3. Stop system:"
echo "   docker-compose down"
echo ""
