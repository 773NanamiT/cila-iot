"""
CILA-IoT 評価誤り分析集計スクリプト
- Consistency FP, Hard/Soft FN, 複数制約違反の集計・可視化
- eval_package.doc の指標に対応
"""
import pandas as pd

# ファイルパス
CONSISTENCY_FP_PATH = '../error_analysis/error_analysis_consistency_fp.csv'
HARD_SOFT_FN_PATH = '../error_analysis/error_analysis_hard_soft_fn.csv'
MULTI_CONSTRAINT_PATH = '../error_analysis/multi_constraint_review.csv'

# Consistency FP breakdown

def aggregate_consistency_fp():
    df = pd.read_csv(CONSISTENCY_FP_PATH)
    breakdown = df['fp_type'].value_counts(normalize=True)
    print('--- Consistency FP Breakdown ---')
    print(breakdown)

# Understanding-linked FN rate

def aggregate_understanding_fn():
    df = pd.read_csv(HARD_SOFT_FN_PATH)
    rate = df['rooted_in_understanding'].sum() / len(df) if len(df) > 0 else 0
    print('--- Understanding-Linked FN Rate ---')
    print(f'{rate:.2%}')

# Multi-constraint partial detection rate

def aggregate_multi_constraint():
    df = pd.read_csv(MULTI_CONSTRAINT_PATH)
    rate = (df['missed_constraints'] > 0).sum() / len(df) if len(df) > 0 else 0
    print('--- Multi-Constraint Partial Detection Rate ---')
    print(f'{rate:.2%}')

if __name__ == '__main__':
    aggregate_consistency_fp()
    aggregate_understanding_fn()
    aggregate_multi_constraint()
