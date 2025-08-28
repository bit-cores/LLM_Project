from pandas_datareader import data as pdr
import datetime

# 定义时间范围：今天与前 2 天
end = datetime.datetime.now()
start = end - datetime.timedelta(days=2)

# 拉取 AAPL 的日线数据
df = pdr.DataReader("AAPL", "yahoo", start, end)
print(df)
