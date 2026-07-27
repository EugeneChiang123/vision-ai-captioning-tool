#!/usr/bin/env python3
"""
Setup script for Vision AI Captioning Tool
This script helps set up the environment and dependencies.
"""

import os
import subprocess
import sys
from pathlib import Path

def create_virtual_environment():
    """Create virtual environment if it doesn't exist"""
    venv_path = Path("venv")
    if venv_path.exists():
        print("✅ Virtual environment already exists")
        return True
    
    print("🔧 Creating virtual environment...")
    try:
        subprocess.check_call([sys.executable, "-m", "venv", "venv"])
        print("✅ Virtual environment created successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error creating virtual environment: {e}")
        return False

def install_requirements():
    """Install required packages in virtual environment"""
    print("📦 Installing requirements in virtual environment...")
    
    # Determine the correct python executable in venv
    if os.name == 'nt':  # Windows
        venv_python = Path("venv/Scripts/python.exe")
        pip_cmd = [str(venv_python), "-m", "pip"]
    else:  # macOS/Linux
        venv_python = Path("venv/bin/python")
        pip_cmd = [str(venv_python), "-m", "pip"]
    
    try:
        # Upgrade pip first
        subprocess.check_call(pip_cmd + ["install", "--upgrade", "pip"])
        
        # Install requirements
        subprocess.check_call(pip_cmd + ["install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        return False

def create_env_file():
    """Create .env file if it doesn't exist"""
    env_file = Path(".env")
    if env_file.exists():
        print("✅ .env file already exists")
        return True
    
    print("📝 Creating .env file...")
    try:
        # Copy from template
        template_file = Path("env_template.txt")
        if template_file.exists():
            with open(template_file, 'r') as f:
                content = f.read()
            
            with open(env_file, 'w') as f:
                f.write(content)
            
            print("✅ .env file created from template")
            print("⚠️  Remember to add your actual OpenAI API key to .env")
            return True
        else:
            # Create basic .env file
            with open(env_file, 'w') as f:
                f.write("OPENAI_API_KEY=your_openai_api_key_here\n")
            
            print("✅ Basic .env file created")
            print("⚠️  Remember to add your actual OpenAI API key to .env")
            return True
    except Exception as e:
        print(f"❌ Error creating .env file: {e}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    print("🔍 Checking Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} is not compatible")
        print("Please upgrade to Python 3.8 or higher")
        return False

def create_run_script():
    """Create a run script for easy startup"""
    if os.name == 'nt':  # Windows
        script_name = "run_app.bat"
        script_content = """@echo off
echo 🚀 Starting Vision AI Captioning Tool...
call venv\\Scripts\\activate
streamlit run app.py
"""
    else:  # macOS/Linux
        script_name = "run_app.sh"
        script_content = """#!/bin/bash
echo "🚀 Starting Vision AI Captioning Tool..."
source venv/bin/activate
streamlit run app.py
"""
    
    try:
        with open(script_name, 'w') as f:
            f.write(script_content)
        
        if os.name != 'nt':  # Make executable on Unix systems
            os.chmod(script_name, 0o755)
        
        print(f"✅ Created {script_name} for easy startup")
        return True
    except Exception as e:
        print(f"❌ Error creating run script: {e}")
        return False

def initialize_database():
    """Initialize SQLite database"""
    print("🗄️ Initializing SQLite database...")
    
    # Determine the correct python executable in venv
    if os.name == 'nt':  # Windows
        venv_python = Path("venv/Scripts/python.exe")
    else:  # macOS/Linux
        venv_python = Path("venv/bin/python")
    
    try:
        # Run database initialization
        init_script = """
import sys
sys.path.append('.')
from database import db
print("Database initialized successfully!")
stats = db.get_database_stats()
print(f"Database stats: {stats}")
"""
        
        result = subprocess.run(
            [str(venv_python), "-c", init_script],
            capture_output=True,
            text=True,
            cwd="."
        )
        
        if result.returncode == 0:
            print("✅ SQLite database initialized successfully!")
            if result.stdout.strip():
                print(f"   {result.stdout.strip()}")
            return True
        else:
            print(f"❌ Error initializing database: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Setting up Vision AI Captioning Tool\n")
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Create virtual environment
    if not create_virtual_environment():
        return False
    
    # Install requirements
    if not install_requirements():
        return False
    
    # Create .env file
    if not create_env_file():
        return False
    
    # Create run script
    if not create_run_script():
        return False
    
    # Initialize database
    if not initialize_database():
        return False
    
    print("\n🎉 Setup complete!")
    print("\nNext steps:")
    print("1. Add your OpenAI API key to .env file")
    print("2. Run the app using one of these methods:")
    if os.name == 'nt':
        print("   • Double-click run_app.bat")
        print("   • Or manually: venv\\Scripts\\activate && streamlit run app.py")
    else:
        print("   • Run: ./run_app.sh")
        print("   • Or manually: source venv/bin/activate && streamlit run app.py")
    print("3. Open http://localhost:8501 in your browser")
    print("\n💡 New SQLite database features:")
    print("   • Persistent conversation storage")
    print("   • Search through all your conversations")
    print("   • Database statistics and management")
    print("   • Automatic migration from JSON files")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)