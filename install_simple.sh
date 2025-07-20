#!/bin/bash

# Simple Full Installation Script for Oriane Search FastAPI
# Reuses existing install_sdk_dependencies.sh script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${PURPLE}[SETUP]${NC} $1"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo "Options:"
    echo "  -h, --help          Show this help message"
    echo "  --python-cmd CMD    Specify python command (default: python3)"
}

# Default values
PYTHON_CMD="python3"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_usage
            exit 0
            ;;
        --python-cmd)
            PYTHON_CMD="$2"
            shift 2
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Main execution
main() {
    echo "🚀 Oriane Search FastAPI - Simple Full Installation"
    echo "=================================================="
    echo
    
    print_header "Step 1: System Requirements Check"
    
    # Check Python 3
    if ! command -v $PYTHON_CMD &> /dev/null; then
        print_error "Python 3 is not installed or not in PATH"
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
    print_status "Found Python $PYTHON_VERSION"
    print_success "System requirements OK"
    
    print_header "Step 2: Virtual Environment Setup"
    
    # Create virtual environment
    if [ -d "venv" ]; then
        print_warning "Virtual environment already exists. Removing and recreating..."
        rm -rf venv
    fi
    
    print_status "Creating virtual environment..."
    $PYTHON_CMD -m venv venv
    
    print_status "Activating virtual environment..."
    source venv/bin/activate
    
    print_status "Upgrading pip..."
    pip install --upgrade pip
    
    print_success "Virtual environment ready"
    
    print_header "Step 3: API Requirements Installation"
    
    if [ ! -f "requirements.txt" ]; then
        print_error "requirements.txt not found in current directory"
        exit 1
    fi
    
    print_status "Installing API dependencies..."
    pip install -r requirements.txt
    
    print_success "API requirements installed"
    
    print_header "Step 4: SDK Installation"
    
    # Check if install_sdk_dependencies.sh exists and is executable
    if [ -f "install_sdk_dependencies.sh" ] && [ -x "install_sdk_dependencies.sh" ]; then
        print_status "Using existing install_sdk_dependencies.sh script..."
        ./install_sdk_dependencies.sh
    else
        print_warning "install_sdk_dependencies.sh not found or not executable"
        print_status "Installing SDK manually..."
        
        # Manual SDK installation fallback
        if [ -f "extraction_sdk/requirements.txt" ]; then
            print_status "Installing SDK dependencies..."
            pip install -r extraction_sdk/requirements.txt
        fi
        
        if [ -f "extraction_sdk/pyproject.toml" ] || [ -f "extraction_sdk/setup.py" ]; then
            print_status "Installing SDK in editable mode..."
            pip install -e extraction_sdk/
        fi
    fi
    
    print_success "SDK installation completed"
    
    print_header "Step 5: Environment Configuration"
    
    # Setup .env file
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            print_status "Creating .env file from .env.example..."
            cp .env.example .env
            print_warning "Please review and update .env with your configuration"
        else
            print_warning ".env.example not found, you'll need to create .env manually"
        fi
    else
        print_status ".env file already exists"
    fi
    
    # Create directories
    print_status "Creating necessary directories..."
    mkdir -p logs config
    
    print_success "Environment configuration completed"
    
    print_header "Step 6: Installation Verification"
    
    # Test configuration loading
    print_status "Testing configuration loading..."
    if python3 -c "from app.core.config import get_settings; get_settings(); print('✅ Configuration test passed')" 2>/dev/null; then
        print_success "Configuration test successful"
    else
        print_warning "Configuration test failed - you may need to review .env file"
    fi
    
    print_header "Installation completed successfully! 🎉"
    echo
    echo "📋 Next steps:"
    echo "  1. Review and update .env with your configuration"
    echo "  2. Start the development server:"
    echo "     ${GREEN}bash scripts/dev.sh${NC}"
    echo "  3. Or activate the virtual environment manually:"
    echo "     ${GREEN}source venv/bin/activate${NC}"
    echo
    echo "🌐 Once running, your API will be available at:"
    echo "  • API Server: http://localhost:8000"
    echo "  • API Docs: http://localhost:8000/docs"
    echo
    echo "🔧 Available scripts:"
    echo "  • ${GREEN}bash scripts/dev.sh${NC}                 - Start development server"
    echo "  • ${GREEN}./install_sdk_dependencies.sh${NC}      - Reinstall SDK dependencies"
    echo "  • ${GREEN}./install.sh${NC}                       - Full installation (this script)"
    echo
    print_success "Happy coding! 🚀"
}

# Run main function
main "$@"
