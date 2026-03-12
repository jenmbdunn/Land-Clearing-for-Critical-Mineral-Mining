import pandas as pd
import os

# Evaluating policy adjustment with PPI
def p_cons():
    cwd = os.getcwd()
    filename = cwd + '/Policy/Policy Perception Index.csv'
    df = pd.read_csv(filename)
    df = df.dropna()
    df = df.round(2)
    return df

if __name__ == '__main__':
    p_cons()