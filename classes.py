"""
Classi personali

Author: Francesco Vitucci
Date: 2026
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple, FrozenSet

@dataclass(frozen=True)
class Event:
    is_rest: bool
    dur: float
    pitches: Optional[Tuple[int, ...]]  # accordo come tupla ordinata, es (60,64,67)