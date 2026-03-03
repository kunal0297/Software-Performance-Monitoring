import pandas as pd
import numpy as np
from performance_monitoring_system.baseline.rolling import apply_rolling_baseline

def test_no_mutation():
    df = pd.DataFrame({'value': [1.0, 2.0, 3.0, 4.0, 5.0]})
    original_cols = df.columns.tolist()
    apply_rolling_baseline(df, 'value', 2)
    assert df.columns.tolist() == original_cols

def test_new_columns():
    df = pd.DataFrame({'value': [1.0, 2.0, 3.0, 4.0, 5.0]})
    result = apply_rolling_baseline(df, 'value', 2)
    assert 'value_rolling_mean' in result.columns
    assert 'value_rolling_std' in result.columns
    assert 'value_upper_bound' in result.columns
    assert 'value_lower_bound' in result.columns

def test_rolling_mean_value():
    df = pd.DataFrame({'value': [1.0, 2.0, 3.0, 4.0, 5.0]})
    result = apply_rolling_baseline(df, 'value', 2)
    expected_mean = np.mean([2.0, 3.0])
    assert np.isclose(result.iloc[2]['value_rolling_mean'], expected_mean)

def test_bounds_ordering():
    df = pd.DataFrame({'value': [1.0, 2.0, 3.0, 4.0, 5.0]})
    result = apply_rolling_baseline(df, 'value', 2)
    for idx in range(len(result)):
        if result.iloc[idx]['value_rolling_std'] > 0:
            assert result.iloc[idx]['value_upper_bound'] > result.iloc[idx]['value_lower_bound']
