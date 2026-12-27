"""Reuse the previous episode's independent checks for the unchanged mechanism."""
from pathlib import Path
import runpy

previous = Path(__file__).resolve().parents[1] / 'thermostatic-radiator-valve' / 'mechanics_review.py'
observers = runpy.run_path(str(previous))['RELATIONS']
RELATIONS = {key: observers[key] for key in ('dial', 'seat', 'bulb', 'cloth')}
