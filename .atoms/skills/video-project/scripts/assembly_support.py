"""Use video-editing's assembly core without requiring an installed Python package."""
import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parents[2] / "video-editing/scripts/video_assembly.py"
_spec = importlib.util.spec_from_file_location("video_editing_assembly", _path)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
timeline_layout = _module.timeline_layout
assembly_filters = _module.assembly_filters
output_validation = _module.output_validation
