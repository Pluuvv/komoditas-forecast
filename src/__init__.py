"""Core package for ASEAN & Global Commodity Forecasting and Direction Classification."""

# Keep package import lightweight for dashboard deploys.
# Heavy model modules are imported by pipeline scripts directly (src.models.*).
from src.config import *  # noqa: F401,F403
