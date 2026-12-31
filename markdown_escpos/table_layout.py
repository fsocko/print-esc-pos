import re
from dataclasses import dataclass


# ---------------------------
# Data structures
# ---------------------------

class TableLayoutError(Exception):
    pass


@dataclass
class TableLayoutResult:
    lines: list[str]
    column_widths: list[int]
    alignments: list[str | None]
    warnings: list[str]


@dataclass
class CellValue:
    original: str
    kind: str
    number: str = ""
    integer: str = ""
    fraction: str = ""
    unit: str = ""
    has_decimal: bool = False

@dataclass
class CellFragment:
    text: str
    source_start: int
    source_end: int

# ---------------------------
# Numeric classification
# ---------------------------

NUMBER_PATTERN = re.compile(
    r"""
    ^(?P<number>
        [+-]?
        (?:\d{1,3}(?:,\d{3})+|\d+)
        (?:\.\d+)?
    )
    (?P<unit>.*)$
    """,
    re.VERBOSE
)


def classify_cell(text):
    match = NUMBER_PATTERN.fullmatch(text)

    if not match:
        return CellValue(
            original=text,
            kind="text"
        )

    number = match.group("number")
    integer, dot, fraction = number.partition(".")

    return CellValue(
        original=text,
        kind="number",
        number=number,
        integer=integer,
        fraction=fraction,
        unit=match.group("unit"),
        has_decimal=bool(dot)
    )
    
def validate_fragments(original, fragments):
    reconstructed = "".join(
        original[f.source_start:f.source_end]
        for f in fragments
    )

    if reconstructed != original:
        raise TableLayoutError(
            f"Cell content changed during wrapping: {original!r}"
        )

    if any(
        f.text != original[f.source_start:f.source_end]
        for f in fragments
    ):
        raise TableLayoutError(
            "Fragment content differs from source"
        )
    
# ---------------------------
# Table layout
# ---------------------------

class TableLayout:

  def __init__(
      self,
      renderer,
      width=48,
      preferred_min_width=7,
      allow_narrow_columns=False
  ):
      self.renderer = renderer
      self.width = width
      self.preferred_min_width = preferred_min_width
      self.allow_narrow_columns = allow_narrow_columns
  
  def _cell_text(self, cell):
      segments = self.renderer._collect_segments(cell)
      return "".join(text for text, _, _ in segments)

  def _extract(self, node):
      rows = []
      alignments = []

      for row_index, row in enumerate(node.children):
          cells = [
              self._cell_text(cell)
              for cell in row.children
          ]

          rows.append(cells)

          if row_index == 0:
              alignments = [
                  getattr(cell, "align", None)
                  for cell in row.children
              ]

      if not rows:
          raise TableLayoutError("Empty table")

      col_count = max(len(row) for row in rows)

      rows = [
          row + [""] * (col_count - len(row))
          for row in rows
      ]

      alignments += [None] * (
          col_count - len(alignments)
      )

      return rows, alignments

  def _analyze_numeric_columns(self, rows, alignments):
      col_count = len(alignments)
      result = []

      for col in range(col_count):
          if alignments[col] in ("left", "center"):
              result.append(None)
              continue

          numbers = []

          # Skip header row
          for row in rows[1:]:
              cell = classify_cell(row[col])

              if cell.kind == "number":
                  numbers.append(cell)

          if not numbers:
              result.append(None)
              continue

          result.append({
              "integer_width": max(
                  len(cell.integer)
                  for cell in numbers
              ),
              "fraction_width": max(
                  len(cell.fraction)
                  for cell in numbers
              ),
              "has_decimal": any(
                  cell.has_decimal
                  for cell in numbers
              ),
              "max_unit_width": max(
                  len(cell.unit)
                  for cell in numbers
              ),
          })

      return result

  def _calculate_widths(self, rows, alignments):
      col_count = len(alignments)

      if col_count == 0:
          raise TableLayoutError("Table has no columns")

      available = self.width - (col_count - 1)

      if available < col_count:
          raise TableLayoutError(
              "Too many columns for printer width"
          )

      numeric_info = self._analyze_numeric_columns(
          rows,
          alignments
      )

      widths = []

      for col in range(col_count):
          natural_width = max(
              len(row[col])
              for row in rows
          )

          info = numeric_info[col]

          if info and info["has_decimal"]:
              decimal_width = (
                  info["integer_width"]
                  + 1
                  + info["fraction_width"]
                  + info["max_unit_width"]
              )
              natural_width = max(
                  natural_width,
                  decimal_width
              )

          header = rows[0][col]

          header_width = len(header)
          longest_header_word = max(
              (len(word) for word in header.split()),
              default=1
          )

          natural_width = max(
              natural_width,
              header_width
          )

          widths.append(natural_width)

      if sum(widths) <= available:
          return widths, numeric_info

      # Shrink text columns before numeric columns
      order = [
          i for i in range(col_count)
          if numeric_info[i] is None
      ] + [
          i for i in range(col_count)
          if numeric_info[i] is not None
      ]

      while sum(widths) > available:
          changed = False

          for col in order:
              header = rows[0][col]

              longest_header_word = max(
                  (len(word) for word in header.split()),
                  default=1
              )

              minimum = max(
                  self.preferred_min_width,
                  longest_header_word
              )

              if widths[col] > minimum:
                  widths[col] -= 1
                  changed = True

                  if sum(widths) <= available:
                      break

          if not changed:
              break

      if sum(widths) > available:
          if not self.allow_narrow_columns:
              raise TableLayoutError(
                  "Table requires columns narrower than "
                  f"{self.preferred_min_width} characters"
              )

          while sum(widths) > available:
              candidates = [
                  i for i in order
                  if widths[i] > 1
              ]

              if not candidates:
                  raise TableLayoutError(
                      "Table cannot fit even with "
                      "1-character columns"
                  )

              widths[candidates[0]] -= 1

      return widths, numeric_info
    
  def _split_at(self, text, width, kind="text"):
    """
    Return (first_part, remainder).
    No characters are removed.
    """
    if len(text) <= width:
        return text, ""

    if kind == "number":
        cell = classify_cell(text)

        if cell.kind == "number":
            number = cell.number
            unit = cell.unit

            # Prefer moving the entire unit to the next line.
            if unit and len(number) <= width:
                return number, unit

            # Prefer breaking before the decimal point.
            dot = number.find(".")
            if 0 < dot <= width:
                return text[:dot], text[dot:]

    # Prefer word boundaries for ordinary text.
    if kind == "text":
        boundary = text.rfind(" ", 0, width)

        if boundary > 0:
            return text[:boundary + 1], text[boundary + 1:]

    # Last resort: hard wrap without discarding characters.
    return text[:width], text[width:]


  def _wrap_cell(self, text, width):
    if width < 1:
        raise TableLayoutError("Column width must be positive")

    kind = classify_cell(text).kind
    result = []
    remaining = text

    while remaining:
        part, remaining = self._split_at(
            remaining,
            width,
            kind=kind
        )
        
        if len(part) > width:
          raise TableLayoutError(
              f"Wrapping produced oversized fragment: "
              f"{len(part)} > {width}: {part!r}"
          )

        if not part:
            raise TableLayoutError(
                f"Cannot wrap cell: {text!r}"
            )

        result.append(part)

    fragments = result or [""]

    self._validate_wrapping(
        text,
        fragments,
        width
    )

    return fragments
  

  def _format_number(self, text, info, width):
    cell = classify_cell(text)

    if cell.kind != "number":
        return None

    if not info or not info["has_decimal"]:
        return None

    left_width = info["integer_width"]
    right_width = info["fraction_width"]

    left = cell.integer.rjust(left_width)

    if cell.has_decimal:
        numeric = (
            left
            + "."
            + cell.fraction.ljust(right_width)
        )
    else:
        numeric = (
            left
            + " "
            + " " * right_width
        )

    result = numeric + cell.unit

    if len(result) > width:
        return None
      
    if self.renderer and self.renderer.debug_ast:
      print(
          "DECIMAL:",
          repr(text),
          "->",
          repr(result),
          "width:",
          width
      )
      
    formatted = result.ljust(width)

    self._validate_numeric_format(
        text,
        formatted,
        info
    )

    return formatted


  def prepare(self, node, borders=True):
      rows, alignments = self._extract(node)

      widths, decimals = self._calculate_widths(
          rows,
          alignments
      )

      lines = self._compose(
          rows,
          widths,
          decimals,
          alignments,
          borders=borders
      )

      return TableLayoutResult(
          lines=lines,
          column_widths=widths,
          alignments=alignments,
          warnings=[]
      )

  def _compose(
    self,
    rows,
    widths,
    decimals,
    alignments,
    borders=True
  ):
    lines = []
    col_count = len(widths)

    expected_width = sum(widths) + col_count - 1

    if expected_width > self.width:
        raise TableLayoutError(
            f"Table width {expected_width} exceeds "
            f"printer width {self.width}"
        )

    def border_line():
        return "+".join("-" * w for w in widths)

    def format_cell(text, width, align):
        if len(text) > width:
            raise TableLayoutError(
                f"Cell fragment exceeds width: {text!r}"
            )

        if align == "right":
            return text.rjust(width)

        if align == "center":
            return text.center(width)

        return text.ljust(width)

    if borders:
        lines.append(border_line())

    for row_index, row in enumerate(rows):
        wrapped_cells = []
        decimal_formatted = []

        # Prepare every cell before composing row lines
        for col, text in enumerate(row):
            width = widths[col]
            formatted = None

            if row_index > 0:
                formatted = self._format_number(
                    text,
                    decimals[col],
                    width
                )

            if formatted is not None:
                wrapped_cells.append([formatted])
                decimal_formatted.append(True)
            else:
                wrapped_cells.append(
                    self._wrap_cell(text, width)
                )
                decimal_formatted.append(False)

        row_height = max(
            len(cell_lines)
            for cell_lines in wrapped_cells
        )

        for line_index in range(row_height):
            parts = []

            for col in range(col_count):
                cell_lines = wrapped_cells[col]

                fragment = (
                    cell_lines[line_index]
                    if line_index < len(cell_lines)
                    else ""
                )

                align = alignments[col]

                if align is None:
                    align = (
                        "right"
                        if classify_cell(row[col]).kind == "number"
                        else "left"
                    )

                if decimal_formatted[col] and line_index == 0:
                    parts.append(fragment)
                else:
                    parts.append(
                        format_cell(
                            fragment,
                            widths[col],
                            align
                        )
                    )

            line = "|".join(parts)

            # All separators must remain in fixed positions
            if len(line) != expected_width:
                raise TableLayoutError(
                    f"Table row width mismatch: "
                    f"expected {expected_width}, "
                    f"got {len(line)}: {line!r}"
                )

            lines.append(line)

        if row_index == 0 and borders:
            lines.append(border_line())

    if borders:
        lines.append(border_line())

    # Validate every output line before returning
    for line in lines:
        if len(line) != expected_width:
            raise TableLayoutError(
                f"Invalid table line width: {line!r}"
            )

    return lines

    def border_line():
        return "+".join("-" * w for w in widths)

    def format_cell(text, width, align):
        if len(text) > width:
            raise TableLayoutError(
                f"Cell fragment exceeds width: {text!r}"
            )

        if align == "right":
            return text.rjust(width)

        if align == "center":
            return text.center(width)

        return text.ljust(width)

    if borders:
        lines.append(border_line())

    for row_index, row in enumerate(rows):
        wrapped_cells = []
        decimal_formatted = []

        for col, text in enumerate(row):
          width = widths[col]

          formatted = None

          if row_index > 0:
              formatted = self._format_number(
                  text,
                  decimals[col],
                  width
              )

          if formatted is not None:
              wrapped_cells.append([formatted])
              decimal_formatted.append(True)
          else:
              wrapped_cells.append(self._wrap_cell(text, width))
              decimal_formatted.append(False)

        row_height = max(
            len(cell_lines)
            for cell_lines in wrapped_cells
        )

        for line_index in range(row_height):
            parts = []

            for col in range(col_count):
                cell_lines = wrapped_cells[col]

                fragment = (
                    cell_lines[line_index]
                    if line_index < len(cell_lines)
                    else ""
                )

                align = alignments[col]
                
                if align is None:
                  align = (
                      "right"
                      if classify_cell(row[col]).kind == "number"
                      else "left"
                  )

                if (
                    row_index > 0
                    and decimals[col] is not None
                    and len(cell_lines) == 1
                    and classify_cell(row[col]).kind == "number"
                ):
                    parts.append(fragment)
                else:
                    parts.append(
                        format_cell(
                            fragment,
                            widths[col],
                            align
                        )
                    )

            line = "|".join(parts)

            if len(line) > self.width:
                raise TableLayoutError(
                    "Composed line exceeds printer width"
                )

            lines.append(line)

        if row_index == 0 and borders:
            lines.append(border_line())

    if borders:
        lines.append(border_line())
        
    if any(len(line) > self.width for line in lines):
      raise TableLayoutError(
          "Composed table exceeds printer width"
      )

    return lines

  def _validate_wrapping(self, original, fragments, width):
    if "".join(fragments) != original:
        raise TableLayoutError(
            f"Data loss during wrapping: {original!r}"
        )

    if any(len(fragment) > width for fragment in fragments):
        raise TableLayoutError(
            f"Oversized fragment in cell: {original!r}"
        )
  
  def _validate_numeric_format(self, original, formatted, info):
    cell = classify_cell(original)

    if cell.kind != "number":
        raise TableLayoutError(
            f"Expected numeric cell: {original!r}"
        )

    # Padding is allowed, but original digits, decimal
    # separator and unit must be preserved in order.
    if cell.number not in formatted:
        raise TableLayoutError(
            f"Numeric value changed: {original!r}"
        )

    if cell.unit and cell.unit not in formatted:
        raise TableLayoutError(
            f"Numeric unit changed: {original!r}"
        )