"""Simulate a follower vehicle docking into a cone-shaped capture region."""

from .cone import Dock, inside_cone
from .sim import Result, simulate

__version__ = "0.1.0"

__all__ = ["Dock", "Result", "inside_cone", "simulate"]
