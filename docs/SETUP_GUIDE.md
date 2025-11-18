# Setup Guide for MAX PAIN Trading Strategy

## Quick Setup

### Option 1: Using Setup Script (Recommended)
```bash
./setup_venv.sh
```

### Option 2: Manual Setup
```bash
# Create virtual environment (if not exists)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

## Required Dependencies

The project requires:
- **pandas** >= 2.0.0 - Data manipulation
- **numpy** >= 1.24.0 - Numerical operations
- **matplotlib** >= 3.7.0 - Plotting
- **seaborn** >= 0.12.0 - Statistical visualizations
- **jupyter** >= 1.0.0 - Notebook interface
- **ipykernel** >= 6.25.0 - Jupyter kernel
- **notebook** >= 6.5.0 - Jupyter notebook server
- **pyarrow** >= 12.0.0 - Parquet file support
- **fastparquet** >= 0.8.0 - Alternative parquet support
- **pytz** >= 2023.3 - Timezone handling

## Running the Notebook

After setup, run:
```bash
# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Start Jupyter
jupyter notebook notebooks/max_pain_visualizations.ipynb

# Or use JupyterLab
jupyter lab notebooks/max_pain_visualizations.ipynb
```

## Notebook Fixes Applied

1. **Matplotlib Style**: Added fallback for different matplotlib versions
   - Tries `seaborn-v0_8-darkgrid` first
   - Falls back to `seaborn-darkgrid`
   - Finally uses `dark_background`

2. **days_to_expiry**: Added check to ensure column exists before use
   - Calculates if missing from cleaned data

3. **Error Handling**: Added try-except blocks for robustness

## Troubleshooting

### Issue: ModuleNotFoundError
**Solution**: Run `pip install -r requirements.txt` in your virtual environment

### Issue: Matplotlib style not found
**Solution**: The notebook now has fallback styles - should work automatically

### Issue: days_to_expiry column missing
**Solution**: The notebook now calculates it automatically if missing

### Issue: Jupyter not starting
**Solution**: 
```bash
pip install jupyter ipykernel notebook
jupyter --version  # Verify installation
```

## Verification

Test your setup:
```bash
python3 -c "
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
print('✓ All imports successful')
"
```

