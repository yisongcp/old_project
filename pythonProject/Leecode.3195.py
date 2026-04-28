grid = [[0,1,0],[1,0,1]]
left = top = 99
right = bottom = 0
for i , row in enumerate(grid):
    for j, x in enumerate(row):
        print(j)
        if x:
            left = min(left, j)
            right = max(right, j)
            top = min(top, i)
            bottom = i
# return (right - left + 1) * (bottom - top + 1)