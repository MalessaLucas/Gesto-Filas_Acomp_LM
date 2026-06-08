import pandas as pd
from datetime import datetime

hora_atual = pd.Timestamp.now()
df = pd.DataFrame({'a': [pd.NaT, pd.Timestamp('2026-04-09 10:00:00'), pd.Timestamp('2026-04-08 15:00:00')]})
print("Original DF:")
print(df)

acomp_futuro = df[df['a'].dt.date > hora_atual.date()]
print("\nacomp_futuro (with dt.date):")
print(acomp_futuro)

print("\nisin(~):")
print(df[~df['a'].isin(acomp_futuro['a'])])
