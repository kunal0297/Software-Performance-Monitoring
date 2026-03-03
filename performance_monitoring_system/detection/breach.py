from __future__ import annotations

import pandas as pd
from typing import Optional

def apply_breach_logic(df: pd.DataFrame, column: str, consecutive_n: int, cooldown_window: int, flag_column: Optional[str] = None) -> pd.DataFrame:
    """Applies breach logic to the DataFrame based on a flag column.

    If `flag_column` is None, defaults to `{column}_z_flag` for backward compatibility.
    """
    result = df.copy()
    streak = 0
    cooldown = 0
    alerts = []
    effective_flag = flag_column if flag_column is not None else f"{column}_z_flag"
    for flag in result[effective_flag]:
        if cooldown > 0:
            cooldown -= 1
            alerts.append(False)
            streak = 0
            continue
        if flag:
            streak += 1
            if streak >= consecutive_n:
                alerts.append(True)
                streak = 0
                cooldown = cooldown_window
            else:
                alerts.append(False)
        else:
            streak = 0
            alerts.append(False)
    result[f'{column}_alert'] = alerts
    return result
