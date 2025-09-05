import os
import random
from typing import Optional

def set_global_seed(seed: int = 42) -> None:
    """Set global seeds to improve determinism where possible."""
    os.environ.setdefault("PYTHONHASHSEED", str(seed))
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except Exception:
        pass
