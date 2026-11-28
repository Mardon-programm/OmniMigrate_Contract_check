def parse_config(path):
    with open(path) as f:
        return f.read()


def normalise(value):
    return value.strip().lower()
