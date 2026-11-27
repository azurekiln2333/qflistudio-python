s = "aB3_ !"
for name in ("isalnum", "isalpha", "isdigit", "isupper", "islower", "isspace",
             "upper", "lower", "strip", "split", "join", "replace", "startswith",
             "endswith", "find", "count", "index", "format", "zfill", "lstrip", "rstrip"):
    print(name, hasattr(s, name))
