from dataclasses import dataclass
import re

COMMAND_NAME = re.compile(r"^[a-z][a-z0-9_]*$")

KNOWN_COMMANDS = {
    "invert",
    "upside_down",
    "underline",
    "qrcode",
    "barcode",
    "underline2",
    "font_b",
    "size",
    "left",
    "center",
    "right",
    "print_image",
    "print_image_base64",
    "ascii",
}


@dataclass
class Text:
    value: str


@dataclass
class Command:
    name: str
    argument: str
    children: list


def parse_commands(source):
    result = []
    buffer = []
    pos = 0

    def flush():
        if buffer:
            result.append(Text("".join(buffer)))
            buffer.clear()

    while pos < len(source):
        if source[pos] != "[":
            buffer.append(source[pos])
            pos += 1
            continue

        start = pos
        depth = 1
        pos += 1

        while pos < len(source) and depth:
            if source[pos] == "[":
                depth += 1
            elif source[pos] == "]":
                depth -= 1
            pos += 1

        if depth:
            buffer.append(source[start:])
            break

        raw = source[start + 1:pos - 1]

        if ":" not in raw:
            buffer.append(source[start:pos])
            continue

        name, argument = raw.split(":", 1)

        if (
            not COMMAND_NAME.fullmatch(name)
            or name not in KNOWN_COMMANDS
        ):
            buffer.append(source[start:pos])
            continue

        flush()

        result.append(
            Command(
                name=name,
                argument=argument,
                children=parse_commands(argument)
            )
        )

    flush()
    return result