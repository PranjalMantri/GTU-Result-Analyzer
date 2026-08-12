"""Student Result Analyzer – application package."""

from __future__ import annotations

# PySide6's shiboken support can probe six's import machinery during later
# imports (for example through pandas/dateutil). Some bundled six versions
# do not expose the private ``_path`` attribute shiboken expects, so we add
# a minimal compatibility marker before any Qt import happens.
try:
	import six as _six
except ImportError:
	pass
else:
	_importer = getattr(_six, "_importer", None)
	if _importer is not None and not hasattr(_importer, "_path"):
		_importer._path = []
