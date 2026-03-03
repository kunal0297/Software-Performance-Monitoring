import pandas as pd
from performance_monitoring_system.detection.breach import apply_breach_logic

def test_alert_on_nth_breach():
    df = pd.DataFrame({'col_z_flag': [True, True, True, False, False]})
    result = apply_breach_logic(df, 'col', 3, 5)
    assert result.iloc[2]['col_alert'] == True
    assert result.iloc[0]['col_alert'] == False
    assert result.iloc[1]['col_alert'] == False

def test_reset_on_miss():
    df = pd.DataFrame({'col_z_flag': [True, False, True, True, True]})
    result = apply_breach_logic(df, 'col', 3, 5)
    assert result.iloc[4]['col_alert'] == True

def test_cooldown_suppression():
    df = pd.DataFrame({'col_z_flag': [True, True, True] + [True] * 5})
    result = apply_breach_logic(df, 'col', 3, 5)
    assert result.iloc[2]['col_alert'] == True
    for i in range(3, 8):
        assert result.iloc[i]['col_alert'] == False

def test_alert_after_cooldown():
    flags = [True, True, True] + [False] * 5 + [True, True, True]
    df = pd.DataFrame({'col_z_flag': flags})
    result = apply_breach_logic(df, 'col', 3, 5)
    assert result.iloc[2]['col_alert'] == True
    assert result.iloc[10]['col_alert'] == True

def test_true_flags_during_cooldown_reset_streak():
    """
    Regression test: verify that True flags during cooldown are discarded
    (streak is reset each iteration during cooldown), preventing streak
    accumulation across the cooldown period. Without the streak=0 reset
    during cooldown, True flags would accumulate and cause premature alerts
    after cooldown expires.
    """
    # Flags: [T, T, T] alert at index 2, cooldown=3
    #        [T, T, T] during cooldown (indices 3, 4, 5) - discarded
    #        [T, T, T] after cooldown (indices 6, 7, 8) - fresh streak starts
    flags = [True, True, True] + [True] * 3 + [True, True, True]
    df = pd.DataFrame({'col_z_flag': flags})
    result = apply_breach_logic(df, 'col', 3, 3)
    
    # First alert at index 2 (streak reaches 3)
    assert result.iloc[2]['col_alert'] == True
    
    # During cooldown (indices 3-5): cooldown decrements, streak is reset
    # so no alert fires despite True flags
    assert result.iloc[3]['col_alert'] == False
    assert result.iloc[4]['col_alert'] == False
    assert result.iloc[5]['col_alert'] == False
    
    # After cooldown expires (index 6 onwards): streak builds fresh from 0
    # Index 6: streak=1, no alert
    assert result.iloc[6]['col_alert'] == False
    # Index 7: streak=2, no alert
    assert result.iloc[7]['col_alert'] == False
    # Index 8: streak=3, alert fires (fresh streak reaches consecutive_n=3)
    assert result.iloc[8]['col_alert'] == True
