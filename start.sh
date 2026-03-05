#!/bin/bash
set -e

echo "=== InsightForge API Startup ==="
echo "PORT=${PORT:-8000}"
echo "Python version: $(python --version)"

# Test imports
echo "Testing imports..."
python -c "
import sys
print('Python path:', sys.path[:3])
try:
    from api.index import app
    print('SUCCESS: api.index imported')
except Exception as e:
    print(f'FAILED: {type(e).__name__}: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
"

echo "Starting uvicorn..."
exec uvicorn api.index:app --host 0.0.0.0 --port ${PORT:-8000}
