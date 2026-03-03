import pandas as pd
import numpy as np

def detect_zscore(df: pd.DataFrame, column: str, z_threshold: float) -> pd.DataFrame:
    """Detects anomalies using Z-score method."""
    result = df.copy()
    rolling_std = result[f'{column}_rolling_std']
    ewma_val = result[f'{column}_ewma']
    z_score = np.where((rolling_std == 0) | np.isnan(rolling_std), 0.0, (result[column] - ewma_val) / rolling_std)
    result[f'{column}_z_score'] = z_score
    result[f'{column}_z_flag'] = abs(z_score) > z_threshold
    return result
