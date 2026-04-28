n = [3, 4, 9, 1, 6, 5, 6, 7, 20, 10, 4]

#插入排序
# def insertion_sort(arr):
#     arr = arr.copy()
#     length = len(arr)
#     for i in range(1, length):
#         insert_elme = arr[i]
#         position = i
#         while position > 0 and arr[position - 1] > insert_elme:
#             arr[position] = arr[position - 1]
#             position = position - 1
#         if position != i:
#             arr[position] = insert_elme
#     return arr

def shell_sort(arr):
    arr = arr.copy()
    length = len(arr)

    interval = 1
    #高德尔优化（knuth）间隔
    while interval < length // 3:
        interval = interval * 3 + 1

    while interval > 0:
        for i in range(interval, length):
            temp = arr[i]
            j = i

            while j >= interval and arr[j - interval] > temp:
                arr[j] = arr[j - interval]
                j -= interval

            arr[j] = temp

        interval = (interval - 1 ) // 3
    return arr


# ans = insertion_sort(n)
ans = shell_sort(n)
for i in ans:
    print(i, end="-")