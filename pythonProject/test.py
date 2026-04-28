def functional( n ):
    if n == 1:
        return 1
    else:
        return (n*functional(n - 1))


n = 4
f = functional(n)
print("%d!=",n,"%d=",functional(n))
print(f)
