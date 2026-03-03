import pandas as pd

def apply_rolling_baseline(df: pd.DataFrame, column: str, window: int) -> pd.DataFrame:
    """Compute rolling mean/std and simple +/- 2σ bounds for `column`.

    The function returns a shallow copy of `df` with three new columns:
    `{column}_rolling_mean`, `{column}_rolling_std`, and the upper/lower bounds.
    """
    result = df.copy()
    result[f'{column}_rolling_mean'] = result[column].rolling(window=window, min_periods=1).mean()
    result[f'{column}_rolling_std'] = result[column].rolling(window=window, min_periods=1).std(ddof=0)
    result[f'{column}_upper_bound'] = result[f'{column}_rolling_mean'] + 2 * result[f'{column}_rolling_std']
    result[f'{column}_lower_bound'] = result[f'{column}_rolling_mean'] - 2 * result[f'{column}_rolling_std']
    return result
