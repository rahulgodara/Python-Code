def demo():
    print("Start")
    yield 10
    print("Middle")
    yield 20
    print("End")

result = demo()
print(result)
print(next(result))
print(next(result))