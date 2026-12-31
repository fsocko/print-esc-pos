import re

def is_number(text):
    return bool(re.match(r"^-?\d+(\.\d+)?$", text.strip()))