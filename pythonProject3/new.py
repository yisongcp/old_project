import xlrd
import xlwt
import pandas as pd

# data = {
#     '1':[1,2,3]
# }
# df = pd.DataFrame(data)
# df.to_csv('data.csv', index = False)

xlsdata = xlwt.Workbook(encoding = 'utf - 8')
worksheet = xlsdata.add_sheet('sheet1')
xlsdata.save('xlsdata.xls')

