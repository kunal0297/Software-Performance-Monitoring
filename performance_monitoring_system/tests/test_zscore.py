import pandas as pd
import numpy as np
from performance_monitoring_system.baseline.rolling import apply_rolling_baseline
from performance_monitoring_system.baseline.ewma import apply_ewma
from performance_monitoring_system.detection.zscore import detect_zscore

def test_zero_std_safe():
    df = pd.DataFrame({'value': [5.0, 5.0, 5.0, 5.0, 5.0]})
    df = apply_rolling_baseline(df, 'value', 2)
    df = apply_ewma(df, 'value', 0.3)
    result = detect_zscore(df, 'value', 3.0)
    assert result['value_z_score'].isna().sum() == 0
    assert all(result['value_z_flag'] == False)

def test_flag_true_at_threshold():
    df = pd.DataFrame({
        'value': [10.0],
        'value_rolling_std': [1.0],
        'value_ewma': [5.0]
    })
    result = detect_zscore(df, 'value', 3.0)
    assert result.iloc[0]['value_z_flag'] == True

def test_flag_false_below_threshold():
    df = pd.DataFrame({
        'value': [7.8],
        'value_rolling_std': [1.0],
        'value_ewma': [5.0]
    })
    result = detect_zscore(df, 'value', 3.0)
    assert result.iloc[0]['value_z_flag'] == False
