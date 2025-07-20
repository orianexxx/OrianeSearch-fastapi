# Oriane Search FastAPI - Setup Guide

This guide will help you set up the Oriane Search FastAPI development environment from a fresh clone.

## Quick Start (Recommended)

For a fresh installation, use the automated setup script:

```bash
./install.sh
```

This will handle everything:
- ✅ Create Python virtual environment
- ✅ Install API requirements
- ✅ Install SDK dependencies 
- ✅ Set up environment configuration
- ✅ Verify installation

## Alternative Installation Methods

### Option 1: Simple Installation (Reuses existing scripts)

```bash
./install_simple.sh
```

This version reuses the existing `install_sdk_dependencies.sh` script and provides a simpler installation flow.

### Option 2: Manual Step-by-Step

If you prefer to set up manually:

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install API requirements
pip install --upgrade pip
pip install -r requirements.txt

# 3. Install SDK dependencies (using our existing script)
./install_sdk_dependencies.sh

# 4. Set up environment
cp .env.example .env
mkdir -p logs config

# 5. Edit .env with your configuration
nano .env
```

### Option 3: Use Development Script

The development script also handles installation automatically:

```bash
bash scripts/dev.sh
```

## Installation Scripts Overview

| Script | Purpose | When to Use |
|--------|---------|-------------|
| `install.sh` | Full comprehensive installation | Fresh clone, complete setup |
| `install_simple.sh` | Simple installation reusing existing scripts | Quick setup, familiar workflow |
| `install_sdk_dependencies.sh` | SDK-only installation | SDK updates, troubleshooting |
| `scripts/dev.sh` | Development server with auto-install | Daily development |

## Script Options

### install.sh Options

```bash
./install.sh --help
```

Available options:
- `--skip-sdk-clone`: Skip SDK cloning step
- `--sdk-path PATH`: Custom SDK path  
- `--python-cmd CMD`: Use specific Python command

### install_simple.sh Options

```bash
./install_simple.sh --help
```

Available options:
- `--python-cmd CMD`: Use specific Python command

## Prerequisites

- **Python 3.8+**: Required for FastAPI
- **Git**: For version control
- **pip**: Python package manager (usually included with Python)

### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install python3 python3-pip python3-venv git
```

### macOS
```bash
# Using Homebrew
brew install python3 git
```

### Windows
- Install Python 3.8+ from [python.org](https://python.org)
- Install Git from [git-scm.com](https://git-scm.com)

## Post-Installation

After running any installation script:

1. **Review Configuration**: Edit `.env` file with your settings
2. **Start Development**: Run `bash scripts/dev.sh`
3. **Access API**: Visit http://localhost:8000/docs

## Environment Configuration

The `.env` file contains important configuration. Key settings include:

```bash
# API Configuration
DEBUG=true
SECRET_KEY=your-secret-key-change-this

# Database URLs
REDIS_URL=redis://localhost:6379/0
QDRANT_URL=http://localhost:6333

# AWS S3 (optional)
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret

# SDK Configuration  
EMBEDDING_MODEL=all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
```

## Troubleshooting

### Virtual Environment Issues
```bash
# Remove and recreate venv
rm -rf venv
python3 -m venv venv
source venv/bin/activate
```

### SDK Installation Issues
```bash
# Reinstall SDK only
./install_sdk_dependencies.sh
```

### Configuration Issues
```bash
# Test configuration
source venv/bin/activate
python3 -c "from app.core.config import get_settings; print('Config OK')"
```

### Permission Issues
```bash
# Make scripts executable
chmod +x install.sh install_simple.sh install_sdk_dependencies.sh
```

## Development Workflow

1. **Daily Development**:
   ```bash
   bash scripts/dev.sh
   ```

2. **Update Dependencies**:
   ```bash
   source venv/bin/activate
   pip install -r requirements.txt
   ./install_sdk_dependencies.sh
   ```

3. **Fresh Installation**:
   ```bash
   ./install.sh
   ```

## Next Steps

After successful installation:

- 📖 Read the API documentation at http://localhost:8000/docs
- 🔧 Configure services (Redis, Qdrant, MinIO) as needed
- 🚀 Start building with the Oriane Search API

## Support

If you encounter issues:

1. Check the troubleshooting section above
2. Ensure all prerequisites are installed
3. Verify `.env` configuration
4. Check that all scripts are executable (`chmod +x script_name.sh`)
