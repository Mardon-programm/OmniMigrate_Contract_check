def parse_config(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def normalise(value):
    return value.strip().lower()
