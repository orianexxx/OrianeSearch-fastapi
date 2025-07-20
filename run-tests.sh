#!/bin/bash

# Comprehensive API Test Script
# Author: Alex Colls
# Tests the full API using test assets

set -e

echo "🧪 Starting Oriane Search API Tests"
echo "====================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

API_BASE_URL="http://localhost:8000"
API_KEY="KgsG2H54dyu2SBCBWGiifqvcb230hkjaghKSjkDDfs72v4siAu689yGBhjkaH7saA6L7N001EGzXYZb0x"
TEST_USER_ID="test-user-123"

# Function to check if API is running
check_api() {
    echo -e "${BLUE}🔍 Checking API health...${NC}"
    if curl -s -f "$API_BASE_URL/health" > /dev/null; then
        echo -e "${GREEN}✅ API is running${NC}"
        return 0
    else
        echo -e "${RED}❌ API is not running${NC}"
        return 1
    fi
}

# Function to test endpoint
test_endpoint() {
    local method=$1
    local endpoint=$2
    local expected_status=$3
    local data=$4
    local description=$5
    
    echo -e "${BLUE}🧪 Testing: $description${NC}"
    
    if [ "$method" = "GET" ]; then
        response=$(curl -s -w "%{http_code}" -H "X-API-Key: $API_KEY" "$API_BASE_URL$endpoint")
    else
        if [ -n "$data" ]; then
            response=$(curl -s -w "%{http_code}" -X $method -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" -d "$data" "$API_BASE_URL$endpoint")
        else
            response=$(curl -s -w "%{http_code}" -X $method -H "X-API-Key: $API_KEY" "$API_BASE_URL$endpoint")
        fi
    fi
    
    status_code="${response: -3}"
    body="${response%???}"
    
    if [ "$status_code" = "$expected_status" ]; then
        echo -e "${GREEN}✅ PASS: $description (Status: $status_code)${NC}"
        return 0
    else
        echo -e "${RED}❌ FAIL: $description (Expected: $expected_status, Got: $status_code)${NC}"
        if [ ${#body} -lt 200 ]; then
            echo -e "${YELLOW}   Response: $body${NC}"
        fi
        return 1
    fi
}

# Function to test file upload
test_file_upload() {
    local file_path=$1
    local endpoint=$2
    local description=$3
    
    echo -e "${BLUE}🧪 Testing: $description${NC}"
    
    if [ ! -f "$file_path" ]; then
        echo -e "${RED}❌ FAIL: File not found: $file_path${NC}"
        return 1
    fi
    
    response=$(curl -s -w "%{http_code}" \
        -H "X-API-Key: $API_KEY" \
        -F "file=@$file_path" \
        "$API_BASE_URL$endpoint")
    
    status_code="${response: -3}"
    body="${response%???}"
    
    if [ "$status_code" = "201" ]; then
        echo -e "${GREEN}✅ PASS: $description (Status: $status_code)${NC}"
        return 0
    else
        echo -e "${RED}❌ FAIL: $description (Expected: 201, Got: $status_code)${NC}"
        if [ ${#body} -lt 300 ]; then
            echo -e "${YELLOW}   Response: $body${NC}"
        fi
        return 1
    fi
}

# Main test execution
main() {
    local passed=0
    local total=0
    
    # Check if API is running
    if ! check_api; then
        echo -e "${RED}💥 Cannot run tests - API is not responding${NC}"
        exit 1
    fi
    
    echo -e "\n${YELLOW}📋 Running Basic API Tests${NC}"
    echo "========================="
    
    # Basic health and info endpoints
    tests=(
        "GET /health 200 '' 'Health check'"
        "GET /api/v1/health/detailed 200 '' 'Detailed health check'"
        "GET /docs 200 '' 'API documentation'"
    )
    
    for test in "${tests[@]}"; do
        IFS=' ' read -r method endpoint status data description <<< "$test"
        # Remove quotes from description
        description=$(echo $description | sed 's/"//g')
        
        ((total++))
        if test_endpoint "$method" "$endpoint" "$status" "$data" "$description"; then
            ((passed++))
        fi
    done
    
    # Test image uploads if test assets exist
    if [ -d "tests/assets/images" ]; then
        echo -e "\n${YELLOW}📸 Running Image Upload Tests${NC}"
        echo "============================"
        
        # Find first few images to test
        for img_file in tests/assets/images/*.{jpg,jpeg,png,webp}; do
            if [ -f "$img_file" ] && [ $total -lt 15 ]; then  # Limit tests
                filename=$(basename "$img_file")
                ((total++))
                if test_file_upload "$img_file" "/api/v1/add/image/$TEST_USER_ID" "Upload image: $filename"; then
                    ((passed++))
                fi
            fi
        done
    fi
    
    # Test video uploads if test assets exist
    if [ -d "tests/assets/videos" ]; then
        echo -e "\n${YELLOW}🎥 Running Video Upload Tests${NC}"
        echo "============================"
        
        # Find first few videos to test
        for vid_file in tests/assets/videos/*.mp4; do
            if [ -f "$vid_file" ] && [ $total -lt 20 ]; then  # Limit tests
                filename=$(basename "$vid_file")
                ((total++))
                if test_file_upload "$vid_file" "/api/v1/add/video/$TEST_USER_ID" "Upload video: $filename"; then
                    ((passed++))
                fi
            fi
        done
    fi
    
    # Search tests
    echo -e "\n${YELLOW}🔍 Running Search Tests${NC}"
    echo "===================="
    
    search_tests=(
        "GET '/api/v1/search/?query=test' 200 '' 'Text search'"
        "GET '/api/v1/user/$TEST_USER_ID/content' 200 '' 'User content list'"
        "GET /api/v1/content/ 200 '' 'General content list'"
    )
    
    for test in "${search_tests[@]}"; do
        IFS=' ' read -r method endpoint status data description <<< "$test"
        description=$(echo $description | sed 's/"//g')
        endpoint=$(echo $endpoint | sed 's/'\''//g')  # Remove single quotes
        
        ((total++))
        if test_endpoint "$method" "$endpoint" "$status" "$data" "$description"; then
            ((passed++))
        fi
    done
    
    # Summary
    echo -e "\n${YELLOW}📊 Test Results${NC}"
    echo "==============="
    echo -e "${GREEN}Passed: $passed${NC}"
    echo -e "${RED}Failed: $((total - passed))${NC}"
    echo -e "${BLUE}Total:  $total${NC}"
    
    if [ $passed -eq $total ]; then
        echo -e "\n${GREEN}🎉 All tests passed!${NC}"
        exit 0
    else
        echo -e "\n${RED}💥 Some tests failed. Check the output above.${NC}"
        exit 1
    fi
}

# Check if running with verbose flag
if [ "$1" = "-v" ] || [ "$1" = "--verbose" ]; then
    set -x
fi

main
