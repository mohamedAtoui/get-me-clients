"""Compatibility entry point; the maintained Streamlit app lives at repository root."""

from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parents[2] / "streamlit_app.py"), run_name="__main__")
