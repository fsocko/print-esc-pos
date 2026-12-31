# markdown_escpos/tables.py
import re
import ftfy
import printer_utils
from .table_layout import TableLayoutError

from .utils import is_number

PRINTER_CHAR_WIDTH  = printer_utils.PRINTER_CHAR_WIDTH
NUMBER_RE = re.compile(r"^-?\d+(?:\.\d+)?$") # TODO: isNumber should do this in utils


def decimal_parts(text):
    text = text.strip()

    if not NUMBER_RE.fullmatch(text):
        return None

    left, dot, right = text.partition(".")
    return left, right, bool(dot)



from .table_layout import TableLayout, TableLayoutError


class TableRenderer:

    def __init__(self, renderer):
        self.renderer = renderer
        self.layout = TableLayout(
            renderer=renderer,
            width=48,
            preferred_min_width=7,
            allow_narrow_columns=False
        )

    @property
    def p(self):
        return self.renderer.p

    def render(self, node, borders=True):
        
        try:
            # Complete layout before any printing
            result = self.layout.prepare(
                node,
                borders=borders
            )

        except TableLayoutError as e:
            self._print_error(str(e))
            raise

        # Only print after successful preparation
        for line in result.lines:
            self.p.write(line)
            self.p.newline()

    def _print_error(self, message):
        self.p.newline()
        self.p.write("!" * 32)
        self.p.newline()
        self.p.write("TABLE RENDERING FAILED")
        self.p.newline()
        self.p.write("REVIEW SOURCE DOCUMENT")
        self.p.newline()
        self.p.write("!" * 32)
        self.p.newline()