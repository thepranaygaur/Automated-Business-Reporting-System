import pandas as pd
import numpy as np

REQUIRED = ['OrderID','OrderDate','Revenue','Cost','Quantity']

def prepare_data(raw, mapping):
    if set(mapping) != set(REQUIRED) or len(set(mapping.values())) != len(REQUIRED):
        raise ValueError('Select a different source column for each required field.')
    df = raw[list(mapping.values())].rename(columns={v:k for k,v in mapping.items()}).copy()
    for c in ['Region','Category','Product','Channel']:
        if c in raw and c not in mapping.values(): df[c] = raw[c]
    df['OrderDate'] = pd.to_datetime(df['OrderDate'], errors='coerce').dt.normalize()
    for c in ['Revenue','Cost','Quantity']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    bad = df[REQUIRED].isna().any(axis=1) | ~np.isfinite(df[['Revenue','Cost','Quantity']]).all(axis=1) | (df['Quantity'] < 0) | df['OrderID'].astype(str).str.strip().eq('')
    clean = df.loc[~bad].copy()
    clean['Profit'] = clean['Revenue'] - clean['Cost']
    return clean, {'input_rows':len(raw),'valid_rows':len(clean),'excluded_rows':int(bad.sum()),'exact_duplicate_rows_flagged':int(raw.duplicated().sum())}
