#!/bin/bash

# Setting up environment
cp .env.example .env

# Install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Notify user
echo "Environment setup complete. Run 'python3 main.py' to start the server."
