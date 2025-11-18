#!/bin/bash
# Install dependencies for MAX PAIN Trading Strategy

echo "Installing dependencies for MAX PAIN Trading Strategy..."
echo ""

# Check if virtual environment exists
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
elif [ -d ".venv" ]; then
    echo "Activating virtual environment..."
    source .venv/bin/activate
else
    echo "No virtual environment found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
fi

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "Installing requirements from requirements.txt..."
pip install -r requirements.txt

# Verify installations
echo ""
echo "Verifying installations..."
python3 -c "
import sys
packages = ['pandas', 'numpy', 'matplotlib', 'seaborn', 'jupyter', 'ipykernel']
missing = []
for pkg in packages:
    try:
        __import__(pkg)
        print(f'✓ {pkg}')
    except ImportError:
        print(f'✗ {pkg} - MISSING')
        missing.append(pkg)

if missing:
    print(f'\nMissing packages: {missing}')
    sys.exit(1)
else:
    print('\n✓ All packages installed successfully!')
"

echo ""
echo "Setup complete!"
echo ""
echo "To run the notebook:"
echo "  jupyter notebook notebooks/max_pain_visualizations.ipynb"
echo ""
echo "Or:"
echo "  jupyter lab notebooks/max_pain_visualizations.ipynb"

