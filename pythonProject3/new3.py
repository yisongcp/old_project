import xlrd
import xlwt
import pandas as pd
import numpy as np
import re
import openpyxl
import csv

# with open( 'data.csv', 'r', encoding = 'utf-8' ) as file :
#     data = list( csv.reader( file ) )
#
# for row in data :
#     print( row )


with open('data.csv', 'r', encoding='utf-8') as file:
    data = list(csv.reader(file))

# 提取所有行的第一列
first_column = [row[0] for row in data]
print("第一列数据:", first_column)

# 提取所有行的第二列（跳过表头）
second_column_data = [row[1] for row in data[1:]]
print("第二列数据（无表头）:", second_column_data)


