"""DRAGONHYDRA OMNI Community Intelligence public API."""
from .store import connect, import_results, sources, status, history
from .market_analysis import calculate_market
from .research import MISSIONS, run_mission, save_quote

from .strategy_lab import STRATEGIES
from .strategy_store import run_strategy, import_observations, mirror_postgres

INSTRUMENTS = MISSIONS | {k:v["title"] for k,v in STRATEGIES.items()}
from .knowledge import KTOOLS
from .knowledge_io import native as knowledge_command
ALL_INSTRUMENTS=INSTRUMENTS|KTOOLS
__version__ = "0.6.0b1"
__all__ = ["connect","import_results","sources","status","history","calculate_market","MISSIONS","run_mission","save_quote","STRATEGIES","INSTRUMENTS","run_strategy","import_observations","mirror_postgres","KTOOLS","ALL_INSTRUMENTS","knowledge_command"]

