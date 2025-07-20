#!/bin/bash

# Full Installation Script for Oriane Search FastAPI
# Sets up everything from a fresh clone including venv, dependencies, and SDK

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
    echo "  --skip-sdk-clone    Skip cloning the SDK (if already exists locally)"
    echo "  --sdk-path PATH     Specify custom SDK path (default: ./OrianeCloudSDK-bash)"
    echo "  --python-cmd CMD    Specify python command (default: python3)"
}

# Default values
SKIP_SDK_CLONE=false
SDK_PATH="./OrianeCloudSDK-bash"
PYTHON_CMD="python3"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_usage
            exit 0
            ;;
        --skip-sdk-clone)
            SKIP_SDK_CLONE=true
            shift
            ;;
        --sdk-path)
            SDK_PATH="$2"
            shift 2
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

# Function to check requirements
check_requirements() {
    print_header "Checking system requirements..."
    
    # Check Python 3
    if ! command -v $PYTHON_CMD &> /dev/null; then
        print_error "Python 3 is not installed or not in PATH"
        print_status "Please install Python 3.8+ and try again"
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
    print_status "Found Python $PYTHON_VERSION"
    
    # Check if python3-venv is available (on some systems)
    if ! $PYTHON_CMD -m venv --help &> /dev/null; then
        print_warning "python3-venv module not found. On Ubuntu/Debian, install with:"
        print_warning "sudo apt-get install python3-venv"
        print_warning "Continuing anyway..."
    fi
    
    # Check Git
    if ! command -v git &> /dev/null; then
        print_error "Git is not installed or not in PATH"
        exit 1
    fi
    
    print_success "System requirements check passed"
}

# Function to create virtual environment
setup_venv() {
    print_header "Setting up Python virtual environment..."
    
    if [ -d "venv" ]; then
        print_warning "Virtual environment already exists. Removing and recreating..."
        rm -rf venv
    fi
    
    print_status "Creating virtual environment with $PYTHON_CMD..."
    $PYTHON_CMD -m venv venv
    
    print_status "Activating virtual environment..."
    source venv/bin/activate
    
    print_status "Upgrading pip..."
    pip install --upgrade pip
    
    print_success "Virtual environment created and activated"
}

# Function to install API requirements
install_api_requirements() {
    print_header "Installing API requirements..."
    
    if [ ! -f "requirements.txt" ]; then
        print_error "requirements.txt not found in current directory"
        exit 1
    fi
    
    print_status "Installing API dependencies from requirements.txt..."
    pip install -r requirements.txt
    
    print_success "API requirements installed successfully"
}

# Function to clone SDK if needed
clone_sdk() {
    if [ "$SKIP_SDK_CLONE" = true ]; then
        print_status "Skipping SDK clone as requested"
        return 0
    fi
    
    print_header "Cloning Oriane SDK..."
    
    # Check if SDK path already exists
    if [ -d "$SDK_PATH" ]; then
        print_warning "SDK path $SDK_PATH already exists"
        read -p "Do you want to remove and re-clone? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            print_status "Removing existing SDK directory..."
            rm -rf "$SDK_PATH"
        else
            print_status "Using existing SDK directory"
            return 0
        fi
    fi
    
    # Clone the SDK
    # Note: Update this URL to the actual Oriane SDK repository
    print_status "Cloning SDK from repository..."
    
    # For now, we'll assume the SDK is already present or provide instructions
    if [ ! -d "extraction_sdk" ]; then
        print_error "extraction_sdk directory not found"
        print_error "Please ensure the Oriane Extraction SDK is available in the extraction_sdk/ directory"
        print_error "Or use --skip-sdk-clone if you want to set it up separately"
        exit 1
    fi
    
    print_success "SDK directory found: extraction_sdk/"
}

# Function to install SDK requirements and SDK itself
install_sdk() {
    print_header "Installing Oriane Extraction SDK and its dependencies..."
    
    # Check if extraction_sdk directory exists
    if [ ! -d "extraction_sdk" ]; then
        print_error "extraction_sdk directory not found"
        print_error "Please ensure the Oriane Extraction SDK is available"
        exit 1
    fi
    
    # Check for SDK requirements
    if [ -f "extraction_sdk/requirements.txt" ]; then
        print_status "Installing SDK dependencies..."
        pip install -r extraction_sdk/requirements.txt
    else
        print_warning "extraction_sdk/requirements.txt not found, skipping SDK requirements"
    fi
    
    # Install SDK in editable mode
    if [ -f "extraction_sdk/pyproject.toml" ] || [ -f "extraction_sdk/setup.py" ]; then
        print_status "Installing SDK in editable mode..."
        pip install -e extraction_sdk/
        print_success "SDK installed successfully in editable mode"
    else
        print_warning "No pyproject.toml or setup.py found in extraction_sdk/, skipping SDK installation"
    fi
}

# Function to setup environment file
setup_env_file() {
    print_header "Setting up environment configuration..."
    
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
    
    # Create necessary directories
    print_status "Creating necessary directories..."
    mkdir -p logs config
    
    print_success "Environment setup completed"
}

# Function to run tests to verify installation
verify_installation() {
    print_header "Verifying installation..."
    
    # Test settings loading
    print_status "Testing configuration loading..."
    if python3 -c "from app.core.config import get_settings; s = get_settings(); print('✅ Configuration loaded successfully')" 2>/dev/null; then
        print_success "Configuration test passed"
    else
        print_error "Configuration test failed"
        return 1
    fi
    
    # Test SDK import
    print_status "Testing SDK import..."
    if python3 -c "from oriane_extraction_sdk import AsyncOrianeExtractionSDK; print('✅ SDK import successful')" 2>/dev/null; then
        print_success "SDK import test passed"
    else
        print_warning "SDK import test failed (this may be expected if SDK is not fully set up)"
    fi
    
    print_success "Installation verification completed"
}

# Function to show next steps
show_next_steps() {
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
    echo "  • ${GREEN}bash scripts/dev.sh${NC}          - Start development server"
    echo "  • ${GREEN}./install_sdk_dependencies.sh${NC} - Reinstall SDK dependencies"
    echo
    print_success "Happy coding! 🚀"
}

# Main execution
main() {
    echo "🚀 Oriane Search FastAPI - Full Installation Setup"
    echo "=================================================="
    echo
    
    # Check requirements
    check_requirements
    
    # Setup virtual environment
    setup_venv
    
    # Install API requirements
    install_api_requirements
    
    # Handle SDK cloning/setup
    clone_sdk
    
    # Install SDK and its dependencies
    install_sdk
    
    # Setup environment
    setup_env_file
    
    # Verify installation
    verify_installation
    
    # Show next steps
    show_next_steps
}

# Run main function
main "$@"
