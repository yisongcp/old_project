import xlrd
import xlwt
import pandas as pd
import numpy as np
import re

# data = pd.read_csv('data.csv',index_col = 0)
# num = data['1']

# print(data)

# dataxls = pd.read_excel('xlsdata.xls')
# print(dataxls)
# print(len(data),len(dataxls))

# data_array = dataxls.to_numpy()
# print(data_array)

# dataxls = dataxls.astype(int)
# data_array = dataxls.to_numpy()
#
# num = []
# for i in range (0,len(dataxls)):
#     num.append(data_array[i])
# print(num)

datacsv = pd.read_csv('data.csv')
list_csv = datacsv.values.tolist()
print(list_csv)
list_csv = re.sub(u"([^\u4e00-\u9fa5\u0030-\u0039\u0041-\u005a\u0061-\u007a])","",list_csv)
print(list_csv)