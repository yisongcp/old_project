def fibonnacci(n):
    if n == 1 or n == 0:
        return 1
    return fibonnacci(n - 1) + fibonnacci(n - 2)


for i in range(1, 10):
    print(fibonnacci(i),end = "、")