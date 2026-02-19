"""
Funzioni matematiche personali

Author: Francesco Vitucci
Date: 2026
"""

import math

def safe_log(x: float, eps: float = 1e-12) -> float:
    return math.log(max(x, eps))