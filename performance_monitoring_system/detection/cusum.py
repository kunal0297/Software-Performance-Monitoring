import pandas as pd


def apply_cusum(df: pd.DataFrame, column: str, k: float, h: float) -> pd.DataFrame:
    """Compute a two-sided CUSUM for `column`.

    This helper computes positive/negative CUSUM tracks and a boolean flag when
    either track exceeds `h`. The implementation expects `{column}_rolling_mean`
    to be present in `df`.

    Parameters:
        df: input DataFrame (must contain `column` and `{column}_rolling_mean`)
        column: metric column name
        k: sensitivity parameter (same units as data)
        h: threshold for alarm
    """
    result = df.copy()
    values = result[column].to_list()
    means = result[f"{column}_rolling_mean"].to_list()

    pos_list = []
    neg_list = []
    flag_list = []

    cusum_pos = 0.0
    cusum_neg = 0.0
    for i in range(len(values)):
        diff = values[i] - means[i]
        cusum_pos = max(0.0, cusum_pos + diff - k)
        cusum_neg = max(0.0, cusum_neg + (-diff) - k)
        pos_list.append(cusum_pos)
        neg_list.append(cusum_neg)
        flag_list.append((cusum_pos > h) or (cusum_neg > h))

    result[f"{column}_cusum_pos"] = pos_list
    result[f"{column}_cusum_neg"] = neg_list
    result[f"{column}_cusum_flag"] = flag_list
    return result
