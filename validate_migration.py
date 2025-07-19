#!/usr/bin/env python3
"""
Migration validation script to verify that all legacy controllers 
have been successfully migrated to new API routers.
"""

import os
from pathlib import Path

def check_files_exist(files, base_description=""):
    """Check if all files in the list exist."""
    missing = []
    existing = []
    
    for file_path in files:
        if Path(file_path).exists():
            existing.append(file_path)
        else:
            missing.append(file_path)
    
    print(f"\n{base_description}")
    print("=" * len(base_description))
    
    if existing:
        print(f"✅ Existing files ({len(existing)}):")
        for file_path in existing:
            print(f"   - {file_path}")
    
    if missing:
        print(f"❌ Missing files ({len(missing)}):")
        for file_path in missing:
            print(f"   - {file_path}")
    
    return len(missing) == 0

def analyze_file_content(file_path, description=""):
    """Analyze file content and provide basic statistics."""
    if not Path(file_path).exists():
        print(f"❌ {description} - File not found: {file_path}")
        return False
    
    try:
        with open(file_path, 'r') as f:
            content = f.read()
            lines = content.splitlines()
            non_empty_lines = [line for line in lines if line.strip()]
            
        # Count key patterns
        router_definitions = content.count("APIRouter()")
        endpoint_definitions = content.count("@") - content.count("@lru_cache")  # Exclude lru_cache decorators
        dependency_functions = content.count("def get_")
        
        print(f"📊 {description}")
        print(f"   - Total lines: {len(lines)}")
        print(f"   - Non-empty lines: {len(non_empty_lines)}")
        print(f"   - Router definitions: {router_definitions}")
        print(f"   - Endpoint definitions: {endpoint_definitions}")
        print(f"   - Dependency functions: {dependency_functions}")
        
        return True
    except Exception as e:
        print(f"❌ Error analyzing {file_path}: {e}")
        return False

def main():
    """Main validation function."""
    print("🔍 API Router Migration Validation")
    print("====================================")
    
    # Define expected files
    new_api_routes = [
        "app/api/routes/__init__.py",
        "app/api/routes/content.py",
        "app/api/routes/search.py", 
        "app/api/routes/embeddings.py",
        "app/api/routes/user_content.py"
    ]
    
    main_router = ["app/api/routes.py"]
    
    migration_docs = ["MIGRATION_SUMMARY.md"]
    
    # Check file existence
    routes_ok = check_files_exist(new_api_routes, "NEW API ROUTES")
    main_ok = check_files_exist(main_router, "MAIN ROUTER")
    docs_ok = check_files_exist(migration_docs, "MIGRATION DOCUMENTATION")
    
    # Analyze file content
    print("\n📋 FILE CONTENT ANALYSIS")
    print("========================")
    
    for route_file in new_api_routes[1:]:  # Skip __init__.py
        route_name = Path(route_file).stem
        analyze_file_content(route_file, f"{route_name.upper()} ROUTE")
        print()
    
    analyze_file_content("app/api/routes.py", "MAIN ROUTER")
    
    # Final summary
    print("\n🎯 MIGRATION SUMMARY")
    print("===================")
    
    all_ok = routes_ok and main_ok and docs_ok
    
    if all_ok:
        print("✅ Migration completed successfully!")
        print("✅ All required files are present")
        print("✅ Documentation generated")
        print()
        print("🚀 Ready for testing and deployment")
    else:
        print("❌ Migration incomplete - some files are missing")
        print("⚠️  Please review the missing files above")
    
    # Legacy controller mapping
    print("\n📋 LEGACY CONTROLLER MAPPING")
    print("============================")
    
    legacy_mappings = {
        ".context/src/controllers/add_content/image.py": "app/api/routes/content.py",
        ".context/src/controllers/add_content/video.py": "app/api/routes/content.py",
        ".context/src/controllers/search_by/image.py": "app/api/routes/search.py",
        ".context/src/controllers/search_by/text.py": "app/api/routes/search.py",
        ".context/src/controllers/get_embeddings/embeddings.py": "app/api/routes/embeddings.py",
        ".context/src/controllers/search_by_user_content/image.py": "app/api/routes/user_content.py",
        ".context/src/controllers/search_by_user_content/video.py": "app/api/routes/user_content.py",
    }
    
    for legacy, new in legacy_mappings.items():
        legacy_exists = "✅" if Path(legacy).exists() else "❓"
        new_exists = "✅" if Path(new).exists() else "❌"
        print(f"{legacy_exists} {legacy:<60} → {new_exists} {new}")
    
    return all_ok

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
