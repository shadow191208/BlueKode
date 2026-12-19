"""ContestCV application package."""

import os

# Avoid Windows Application Control blocks on unsigned SQLAlchemy Cython extensions.
os.environ.setdefault("SQLALCHEMY_DISABLE_CYEXTENSION", "1")
