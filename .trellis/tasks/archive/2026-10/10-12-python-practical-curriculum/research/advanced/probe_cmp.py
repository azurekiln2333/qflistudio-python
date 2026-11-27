class V:
    def __init__(self, v): self.v = v
    def __lt__(self, o): return self.v < o.v
    def __eq__(self, o): return isinstance(o, V) and self.v == o.v

a, b = V(1), V(2)
for expr in ("a < b", "a > b", "a <= b", "a >= b"):
    try:
        print(expr, "=", eval(expr))
    except TypeError:
        print(expr, "TypeError")

print("--- mutable key ---")
class K:
    def __init__(self, v): self.v = v
    def __eq__(self, o): return isinstance(o, K) and self.v == o.v
    def __hash__(self): return hash(self.v)

k = K(1)
s = {k}
print("before", k in s)
k.v = 2
print("after", k in s, "len", len(s))
print("fresh K(1) in s", K(1) in s)
