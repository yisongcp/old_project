#
#
#
# # 兔子
# def rib(n):
#     x = 1
#     for i in range(0, int( n / 3) ):
#         x *= 2
#     return x*2
#
# m = int(input('输入月份'))
# print('一共有' + str(rib(m)) + '个兔子')
#
# # 素数
# count = 0
# for num in range(101, 201):
#     for i in range (2, num ):
#         if num % i == 0:
#             break
#         else:
#             count += 1
#             print(num)
# print('一共有' + str(count) + '个质数')
#
# 水仙花数
# include <stdio.h>
# int
# main()
# {
#     int
# a, b, c, d;
# scanf("%d", & d);
# a = d / 100;
# b = (d - a * 100) / 10;
# c = (d - a * 100 - b * 10) / 10;
# if (d=a * a * a+b * b * b+c * c * c)
# {
#     printf("Yes\n");
# }
# else
# {
#     printf("NO\n");
# }
# return 0;
# }
#
# 分解质因数
# num = 90
# arr = [0] * 10
# while(num != 1):
#     for j in range(2, num + 1):
#             if num % j == 0:
#                 num = int(num/j)
#                 arr.append(j)
#                 break
#
# for i in range(0, len(arr)):
#     if arr[i] != 0:
#         print(arr[i])

#最大公倍与最小公约
m=56
n=78
tem=0
p = n*m
if(n<m):
    tem=n
    n=m
    m=tem

while(m!=0):
    r=n%m
    n=m
    m=r
p /= n
print('最大公约',n)
print('最小公倍',int(p))







