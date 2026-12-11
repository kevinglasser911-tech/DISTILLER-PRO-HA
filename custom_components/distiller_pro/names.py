"""Controller channel labels, shared by setup and polling."""
def channel_names(data):
    names = data.get("names")
    if not isinstance(names, list) or len(names) != 3:
        return None
    if not all(isinstance(name, str) and name.strip() for name in names):
        return None
    return tuple(name.strip() for name in names)

def entity_label(data, key, fallback):
    names = channel_names(data)
    if names is None:
        return fallback
    for index in range(1, 4):
        label = names[index - 1]
        if key == f"t{index}":
            return label
        if key == f"rate{index}":
            return f"Тренд · {label}"
        if key == f"sensor{index}":
            return f"Датчик · {label}"
    return fallback
