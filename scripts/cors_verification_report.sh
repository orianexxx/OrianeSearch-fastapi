#!/bin/bash
# CORS Configuration Verification Report
# This script generates a comprehensive CORS verification report

echo "🔍 CORS Configuration Verification Report"
echo "=========================================="
echo "Generated on: $(date)"
echo "Project: OrianeSearch FastAPI"
echo ""

echo "📋 Step 1: Environment Configuration Check"
echo "------------------------------------------"
if [ -f .env ]; then
    echo "✅ .env file found"
    echo "🌐 CORS Origins in .env file:"
    grep "BACKEND_CORS_ORIGINS" .env | head -1
    echo ""
else
    echo "❌ .env file not found"
    exit 1
fi

echo "📋 Step 2: Settings Loading Test"
echo "--------------------------------"
python3 scripts/test_cors_config.py
SETTINGS_RESULT=$?

echo ""
echo "📋 Step 3: FastAPI Middleware Verification"
echo "------------------------------------------"
python3 scripts/verify_fastapi_cors.py
FASTAPI_RESULT=$?

echo ""
echo "📋 Step 4: Production Readiness Summary"
echo "---------------------------------------"

if [ $SETTINGS_RESULT -eq 0 ] && [ $FASTAPI_RESULT -eq 0 ]; then
    echo "🎉 CORS Configuration: FULLY VERIFIED ✅"
    echo ""
    echo "✅ Environment variables loaded correctly"
    echo "✅ Settings parsing works correctly"
    echo "✅ FastAPI middleware configured properly"
    echo "✅ Production domains included:"
    echo "   - https://app.oriane.xyz"
    echo "   - https://dev.app.oriane.xyz"
    echo "   - https://api.oriane.xyz"
    echo "✅ Development domains included:"
    echo "   - http://localhost:3000"
    echo "   - http://localhost:8080" 
    echo "   - http://localhost:5173"
    echo "   - http://localhost:4173"
    echo ""
    echo "🚀 Ready for deployment!"
    exit 0
else
    echo "❌ CORS Configuration: ISSUES DETECTED"
    echo ""
    echo "⚠️  One or more verification steps failed"
    echo "Please review the output above and fix any issues"
    exit 1
fi
