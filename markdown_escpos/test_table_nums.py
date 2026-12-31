from table_layout import classify_cell
from table_layout import TableLayout

samples = [
      ("3.5", "3.5", ""),
    ("3.5m/s^2", "3.5", "m/s^2"),
    ("3.5 m/s^2", "3.5", " m/s^2"),
    ("3.5(m/s^2)", "3.5", "(m/s^2)"),
    ("1,234.56 kg", "1,234.56", " kg"),
    ("-12.5°C", "-12.5", "°C"),
    ("100", "100", ""),
]

for original, expected_number, expected_unit in samples:
    cell = classify_cell(original)

    assert cell.kind == "number"
    assert cell.number == expected_number
    assert cell.unit == expected_unit
    assert cell.original == original
    assert cell.number + cell.unit == original

print("All numeric classification tests passed.")


rows = [
    ["Item", "Value"],
    ["Acceleration", "3.5m/s^2"],
    ["Speed", "12.50 m/s"],
    ["Count", "100"],
]

alignments = ["left", "right"]

layout = TableLayout(renderer=None)

result = layout._analyze_numeric_columns(
    rows,
    alignments
)

assert result[0] is None

assert result[1] == {
    "integer_width": 3,
    "fraction_width": 2,
    "has_decimal": True,
    "max_unit_width": 5,
}

print("Numeric column analysis passed.")



layout = TableLayout(renderer=None)

samples = [
    "A long description with several words",
    "123456789.123456",
    "3.5m/s^2",
    "3.5 m/s^2",
    "12345678901234567890",
]

for text in samples:
    fragments = layout._wrap_cell(text, width=7)

    assert "".join(fragments) == text, (
        f"Data loss: {text!r} -> {fragments!r}"
    )

    assert all(len(fragment) <= 7 for fragment in fragments)

print("Lossless wrapping tests passed.")



rows = [
    ["Item", "Value"],
    ["Acceleration", "3.5m/s^2"],
    ["Speed", "12.50 m/s"],
    ["Count", "100"],
]

alignments = ["left", "right"]

layout = TableLayout(renderer=None)

widths, decimals = layout._calculate_widths(
    rows,
    alignments
)

lines = layout._compose(
    rows,
    widths,
    decimals,
    alignments
)

numeric_lines = [
    line.split("|", 1)[1]
    for line in lines
    if "|" in line and not line.startswith("-")
][1:]

decimal_positions = [
    value.index(".")
    for value in numeric_lines
    if "." in value
]

assert len(set(decimal_positions)) == 1

for line in lines:
    print(repr(line), len(line))

assert all(len(line) <= 48 for line in lines)



rows = [
    ["Product Description", "Qty", "Unit Price"],
    [
        "Very long product name that should wrap nicely",
        "1",
        "9.99"
    ],
    [
        "Another extremely long product description",
        "12",
        "123.45"
    ],
]

alignments = ["left", "right", "right"]

layout = TableLayout(renderer=None)

widths, decimals = layout._calculate_widths(
    rows,
    alignments
)

lines = layout._compose(
    rows,
    widths,
    decimals,
    alignments
)

for line in lines:
    print(repr(line))

expected_width = sum(widths) + len(widths) - 1

assert all(len(line) == expected_width for line in lines)

print("Widths:", widths)
print("Table layout passed.")