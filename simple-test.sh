#!/bin/bash

# Simple API Test Script
# Author: Alex Colls

API_BASE_URL="http://localhost:8000"
API_KEY="KgsG2H54dyu2SBCBWGiifqvcb230hkjaghKSjkDDfs72v4siAu689yGBhjkaH7saA6L7N001EGzXYZb0x"

echo "🧪 Running Simple API Tests"
echo "==========================="

passed=0
total=0

# Test 1: Health endpoint
echo -n "1. Health check... "
if curl -s -f "$API_BASE_URL/health" > /dev/null; then
    echo "✅ PASS"
    ((passed++))
else
    echo "❌ FAIL"
fi
((total++))

# Test 2: Docs endpoint
echo -n "2. Documentation... "
if curl -s -f "$API_BASE_URL/docs" > /dev/null; then
    echo "✅ PASS"
    ((passed++))
else
    echo "❌ FAIL" 
fi
((total++))

# Test 3: Image upload test (if test files exist)
if [ -f "tests/assets/images/dali.jpeg" ]; then
    echo -n "3. Image upload... "
    status=$(curl -s -w "%{http_code}" \
        -H "X-API-Key: $API_KEY" \
        -F "file=@tests/assets/images/dali.jpeg" \
        "$API_BASE_URL/api/v1/add/image/test-user-123" -o /dev/null)
    if [ "$status" = "201" ]; then
        echo "✅ PASS"
        ((passed++))
    else
        echo "❌ FAIL (Status: $status)"
    fi
    ((total++))
else
    echo "3. Image upload... ⏭️  SKIP (no test files)"
fi

# Summary
echo ""
echo "📊 Results: $passed/$total tests passed"

if [ $passed -eq $total ]; then
    echo "🎉 All tests passed!"
    exit 0
else
    echo "💥 Some tests failed"
    exit 1
fi
