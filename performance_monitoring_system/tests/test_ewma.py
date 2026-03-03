import pandas as pd
import numpy as np
from performance_monitoring_system.baseline.ewma import apply_ewma

def test_no_mutation():
    df = pd.DataFrame({'value': [1.0, 2.0, 3.0, 4.0, 5.0]})
    original_cols = df.columns.tolist()
    apply_ewma(df, 'value', 0.3)
    assert df.columns.tolist() == original_cols

def test_constant_ewma():
    df = pd.DataFrame({'value': [3.0, 3.0, 3.0, 3.0, 3.0]})
    result = apply_ewma(df, 'value', 0.3)
    assert all(np.isclose(result['value_ewma'], 3.0))

def test_constant_residual():
    df = pd.DataFrame({'value': [3.0, 3.0, 3.0, 3.0, 3.0]})
    result = apply_ewma(df, 'value', 0.3)
    assert all(np.isclose(result['value_ewma_residual'], 0.0))

def test_ewma_convergence():
    df = pd.DataFrame({'value': [0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0]})
    result = apply_ewma(df, 'value', 0.3)
    ewma_vals = result['value_ewma'].values[3:]
    assert all(ewma_vals[i] <= ewma_vals[i+1] or np.isclose(ewma_vals[i], ewma_vals[i+1]) for i in range(len(ewma_vals)-1))
