#!/bin/bash

# Interactive Setup Menu for Oriane Search FastAPI
# Provides easy selection of installation methods

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_header() {
    echo -e "${PURPLE}$1${NC}"
}

print_option() {
    echo -e "${CYAN}$1${NC} $2"
}

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

# Function to show menu
show_menu() {
    clear
    echo "┌─────────────────────────────────────────────────────┐"
    echo "│         🚀 Oriane Search FastAPI Setup Menu        │"
    echo "└─────────────────────────────────────────────────────┘"
    echo
    print_header "Choose your installation method:"
    echo
    print_option "1)" "Full Installation (Recommended)"
    echo "   • Complete setup from scratch"
    echo "   • Creates venv, installs all dependencies"
    echo "   • Best for fresh clones"
    echo
    print_option "2)" "Simple Installation"
    echo "   • Reuses existing install_sdk_dependencies.sh"
    echo "   • Quick and familiar workflow"
    echo "   • Good for most users"
    echo
    print_option "3)" "Development Server (Auto-install)"
    echo "   • Starts dev server with auto dependency install"
    echo "   • Perfect for daily development"
    echo "   • Handles missing dependencies automatically"
    echo
    print_option "4)" "SDK Dependencies Only"
    echo "   • Installs/updates SDK dependencies only"
    echo "   • Useful for SDK updates or troubleshooting"
    echo
    print_option "5)" "Manual Setup Guide"
    echo "   • Display step-by-step manual instructions"
    echo "   • For advanced users or custom setups"
    echo
    print_option "6)" "Help & Documentation"
    echo "   • View SETUP.md guide"
    echo "   • Troubleshooting information"
    echo
    print_option "q)" "Quit"
    echo
}

# Function to execute choice
execute_choice() {
    case $1 in
        1)
            print_status "Starting full installation..."
            echo
            if [ -f "install.sh" ]; then
                ./install.sh
            else
                echo "Error: install.sh not found"
                exit 1
            fi
            ;;
        2)
            print_status "Starting simple installation..."
            echo
            if [ -f "install_simple.sh" ]; then
                ./install_simple.sh
            else
                echo "Error: install_simple.sh not found"
                exit 1
            fi
            ;;
        3)
            print_status "Starting development server with auto-install..."
            echo
            if [ -f "scripts/dev.sh" ]; then
                bash scripts/dev.sh
            else
                echo "Error: scripts/dev.sh not found"
                exit 1
            fi
            ;;
        4)
            print_status "Installing SDK dependencies only..."
            echo
            if [ -f "install_sdk_dependencies.sh" ]; then
                ./install_sdk_dependencies.sh
            else
                echo "Error: install_sdk_dependencies.sh not found"
                exit 1
            fi
            ;;
        5)
            print_status "Manual Setup Instructions:"
            echo
            echo "1. Create virtual environment:"
            echo "   python3 -m venv venv"
            echo "   source venv/bin/activate"
            echo
            echo "2. Install API requirements:"
            echo "   pip install --upgrade pip"
            echo "   pip install -r requirements.txt"
            echo
            echo "3. Install SDK dependencies:"
            echo "   ./install_sdk_dependencies.sh"
            echo
            echo "4. Set up environment:"
            echo "   cp .env.example .env"
            echo "   mkdir -p logs config"
            echo "   # Edit .env with your configuration"
            echo
            echo "5. Start development server:"
            echo "   bash scripts/dev.sh"
            echo
            read -p "Press Enter to continue..."
            ;;
        6)
            print_status "Opening documentation..."
            if [ -f "SETUP.md" ]; then
                if command -v less &> /dev/null; then
                    less SETUP.md
                elif command -v more &> /dev/null; then
                    more SETUP.md
                else
                    cat SETUP.md
                fi
            else
                echo "SETUP.md not found. Please check the repository for documentation."
            fi
            read -p "Press Enter to continue..."
            ;;
        q|Q)
            print_success "Goodbye! 👋"
            exit 0
            ;;
        *)
            echo "Invalid choice. Please try again."
            sleep 2
            ;;
    esac
}

# Main execution
main() {
    while true; do
        show_menu
        read -p "Enter your choice [1-6, q]: " choice
        echo
        
        execute_choice "$choice"
        
        if [[ "$choice" != "5" && "$choice" != "6" && "$choice" != "q" && "$choice" != "Q" ]]; then
            echo
            print_success "Setup completed!"
            read -p "Press Enter to return to menu or Ctrl+C to exit..."
        fi
    done
}

# Run main function
main "$@"
