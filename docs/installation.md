# Installation & GitHub Setup Guide

## Prerequisites
- Python 3.11+ (tested on Python 3.14.7)
- Node.js 20+ & npm

## Step-by-Step Setup
1. Clone the repository and enter the directory:
   ```bash
   git clone <your-repo-url>
   cd intellisys-ai
   ```
2. Copy environment template:
   ```bash
   cp .env.example .env
   ```
3. Setup Python virtual environment & train ML artifacts:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
   pip install -r backend/requirements.txt
   python ml/train_all.py
   ```
4. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   cd ..
   ```
5. Run Backend & Frontend:
   - **Windows PowerShell**: `.\start_dev.ps1`
   - **Linux/macOS**: `bash start_dev.sh`
6. (Optional) Stream Real Laptop Telemetry:
   ```bash
   cd local-agent
   pip install -r requirements.txt
   python agent.py
   ```
