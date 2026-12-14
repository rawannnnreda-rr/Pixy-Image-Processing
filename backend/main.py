"""
Compatibility entry point.

The old start command keeps working:

    uvicorn main:app --reload

The real application now lives in app/main.py (see backend/README.md).
The original version of this file is preserved in backend_backup/main.py.
"""

from app.main import app

__all__ = ["app"]
