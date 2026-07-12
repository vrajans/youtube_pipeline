# YouTube Content Pipeline — Data & AI with Varath
#
# IMPORTANT: video_generator is force-loaded from source here to bypass any
# stale .pyc cache on the Windows-mounted filesystem.  The exec() approach
# guarantees the correct bytecode regardless of what the import machinery
# cached previously.

import pathlib as _pathlib
import sys as _sys
import types as _types


def _exec_from_source(mod_name: str, src_path: _pathlib.Path):
    """Compile and exec a module from source, bypassing .pyc cache entirely."""
    source = src_path.read_text(encoding="utf-8")
    code = compile(source, str(src_path), "exec")
    mod = _types.ModuleType(mod_name)
    mod.__file__ = str(src_path)
    mod.__package__ = mod_name.rsplit(".", 1)[0] if "." in mod_name else ""
    mod.__spec__ = None
    mod.__loader__ = None
    _sys.modules[mod_name] = mod
    exec(code, mod.__dict__)  # noqa: S102
    return mod


# Pre-register video_generator with fresh source before any downstream import
_exec_from_source(
    "pipeline.video_generator",
    _pathlib.Path(__file__).parent / "video_generator.py",
)
