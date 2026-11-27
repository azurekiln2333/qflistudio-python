def parse(lines):
    for line in lines:
        parts = line.split()
        print("parts", parts)
        if len(parts) == 3:
            yield (parts[0], int(parts[1]), float(parts[2]))


logs = ["GET /a 200 0.12", "GET /c 200 0.85"]
s = parse(logs)
print("built")
print(list(s))
print([x for x in parse(logs)])
