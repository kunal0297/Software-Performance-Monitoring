import pandas as pd

def apply_ewma(df: pd.DataFrame, column: str, alpha: float) -> pd.DataFrame:
    """Compute an EWMA for `column` and store the residual.

    Returns a copy of the input DataFrame with `{column}_ewma` and
    `{column}_ewma_residual` added.
    """
    result = df.copy()
    result[f'{column}_ewma'] = result[column].ewm(alpha=alpha, adjust=False).mean()
    result[f'{column}_ewma_residual'] = result[column] - result[f'{column}_ewma']
    return result
