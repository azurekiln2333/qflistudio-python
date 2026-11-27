class A:
    __slots__ = ("x",)


a = A()
print("has_dict", hasattr(a, "__dict__"))
a.x = 1
print("x", a.x)
try:
    a.y = 2
    print("y_allowed", a.y)
except AttributeError:
    print("y_blocked")
print("slots_attr", hasattr(A, "__slots__"))
import sys
print("getsizeof", sys.getsizeof(a))
b = A()
print("size2", sys.getsizeof(b))
print("dir_has_dict", "__dict__" in dir(a))
