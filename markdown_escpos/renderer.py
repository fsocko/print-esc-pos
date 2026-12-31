import sys
import textwrap
import printer_utils
from printer_utils import send_raw
import ftfy
import re
from print_image import print_image_cmd
from print_text import encode_and_send_line
from pathlib import Path
import base64
import binascii
from io import BytesIO
from PIL import Image
from pyfiglet import Figlet
from marko import Markdown
from marko.ext.gfm import GFM

from .commands import parse_commands, Text, Command
from .styles import StyleManager
from .tables import TableRenderer
from .utils import is_number
from .text_layout import TextLayout, TextRun


PRINTER_CHAR_WIDTH  = printer_utils.PRINTER_CHAR_WIDTH
DEBUG_AST           = True
TABLE_BORDERS       = True

# ---------------------------
# Helpers
# ---------------------------

def load_help():
    help_path = (
        Path(__file__).resolve().parent.parent
        / "help"
        / "markdown_help.md"
    )
    return help_path.read_text(encoding="utf-8")

def split_decimal(value):
    if "." in value:
        left, right = value.split(".", 1)
        return left, right
    return value, ""

def analyze_decimal_columns(rows, col_count):
    col_info = []
    for col in range(col_count):
        left_max = 0
        right_max = 0
        has_decimal = False
        for row in rows:
            cell_node = row[col]
            text = getattr(cell_node, "children", str(cell_node))
            if isinstance(text, list):
                text = "".join(str(c.children) if hasattr(c, "children") else str(c) for c in text)
            cell = text.strip()
            if is_number(cell):
                left, right = split_decimal(cell)
                left_max = max(left_max, len(left))
                right_max = max(right_max, len(right))
                if right:
                    has_decimal = True
        col_info.append({"left": left_max, "right": right_max, "decimal": has_decimal})
    return col_info

def decode_base64_image(encoded):
    MAX_BYTES = 5_000_000

    if len(encoded) > ((MAX_BYTES + 2) // 3) * 4:
        raise ValueError("Embedded image exceeds 5 MB")

    try:
        data = base64.b64decode(
            encoded,
            validate=True
        )
    except (binascii.Error, ValueError) as e:
        raise ValueError("Invalid base64 image data") from e

    if len(data) > MAX_BYTES:
        raise ValueError("Embedded image exceeds 5 MB")

    try:
        with Image.open(BytesIO(data)) as img:
            img.load()
            return img.copy()
    except Exception as e:
        raise ValueError(
            "Embedded data is not a supported image"
        ) from e

def render_ascii_art(text, max_width, font="small"):
    figlet = Figlet(font=font, width=1000)

    result = figlet.renderText(text)
    lines = result.rstrip("\n").splitlines()

    if any(len(line) > max_width for line in lines):
        raise ValueError(
            f"ASCII art exceeds {max_width} columns"
        )

    return lines

# ---------------------------
# ESC/POS Printer Wrapper
# ---------------------------

class EscPosPrinter:
    def __init__(self):
        self.printer = printer_utils.find_printer()
        self.printer.text("\n")

    def set_align(self, align):
        self.printer.set(align=align)

    def set_style(self, bold=False, italic=False):
        self.printer.set(
            bold=bold,
            font='b' if italic else 'a'
        )

    def write(self, txt):
        encode_and_send_line(self.printer, txt)

    def newline(self, n=1):
        self.printer.text("\n" * n)

    def wrapped_text(self, txt, indent=0):
      
        wrapped = textwrap.wrap(
            txt,
            width=PRINTER_CHAR_WIDTH - indent,
            break_long_words=False,
            break_on_hyphens=False
        ) or [""]
    
        for i, line in enumerate(wrapped):
            prefix = " " * indent if i > 0 else ""
            encode_and_send_line(self.printer, prefix + line)
            self.printer.text("\n")

    def raw_line(self, txt):
        clean = ftfy.fix_text(txt.ljust(PRINTER_CHAR_WIDTH)[:PRINTER_CHAR_WIDTH])
        self.printer.text(clean + "\n")

    def raw_line_no_wrap(self, txt):
        self.raw_line(txt)

    def bold(self, on=True):
        self.printer.set(bold=on)

    def set_underline(self, on=True):
        data = bytes([0x1B, 0x2D, 1 if on else 0])
        send_raw(self.printer, data)

    def size(self, w=1, h=1):
        if not (1 <= w <= 8 and 1 <= h <= 8):
            raise ValueError("Size must be between 1x1 and 8x8")
        size_byte = ((w - 1) << 4) | (h - 1)
        self.printer._raw(
            bytes([0x1D, 0x21, size_byte])
        )

    def hr(self):
        self.raw_line("-" * PRINTER_CHAR_WIDTH)

    def qr(self, text):
        # Stub: implement printer-specific QR code
        self.set_align("center")
        self.printer.qr(text, size=8)
        self.newline()
        self.set_align("left")
        
    def draw_table_border(self, col_widths):
        self.p.write("+")
        for w in col_widths:
            self.p.write("-" * (w + 2))
            self.p.write("+")
        self.p.newline()

    def barcode(self, code, code_type="EAN13"):
        self.set_align("center")
        self.printer.barcode(code, code_type, width=2, height=100, pos='below', font='a')
        self.newline()
        self.set_align("left")

    def cut(self):
        self.printer.cut()

    def close(self):
        self.printer.close()

# ---------------------------
# AST Renderer (Marko)
# ---------------------------

class AstPrinter:
    def __init__(self, printer):
        self.p = printer
        self.debug_ast = DEBUG_AST
        self.tables = TableRenderer(self)
        self.styles = StyleManager(self.p.printer)
        self.text_layout = TextLayout()
        self.bold = False
        self.italic = False
        
        self.indent_level = 0
        self.list_stack = []
        self.list_counters = []


    def _collect_text_runs(self, node):
        runs = []

        def add_text(text, style):
            if text:
                runs.append(TextRun(text=text, **style))

        def walk_commands(source, style):
            for item in parse_commands(source):
                if isinstance(item, Text):
                    add_text(item.value, style)
                    continue

                name = item.name
                updated = style.copy()

                if name == "size":
                    dimensions, separator, body = (
                        item.argument.partition(":")
                    )

                    if not separator:
                        raise ValueError(
                            "Expected [size:WIDTHxHEIGHT:TEXT]"
                        )

                    try:
                        width, height = map(
                            int, dimensions.split("x")
                        )
                    except ValueError as exc:
                        raise ValueError(
                            f"Invalid size: {dimensions}"
                        ) from exc

                    if not (
                        1 <= width <= 8
                        and 1 <= height <= 8
                    ):
                        raise ValueError(
                            "Size must be between 1x1 and 8x8"
                        )

                    updated["width"] = width
                    updated["height"] = height

                    walk_commands(body, updated)

                elif name == "font_b":
                    updated["font"] = "b"
                    walk_commands(item.argument, updated)

                elif name == "invert":
                    updated["invert"] = True
                    walk_commands(item.argument, updated)

                elif name == "underline":
                    updated["underline"] = 1
                    walk_commands(item.argument, updated)

                elif name == "underline2":
                    updated["underline"] = 2
                    walk_commands(item.argument, updated)

                else:
                    raise ValueError(
                        f"Block command [{name}:...] "
                        "cannot appear inside a text paragraph"
                    )

        def walk_ast(n, style):
            kind = n.__class__.__name__

            if kind == "RawText":
                walk_commands(ftfy.fix_text(n.children), style)

            elif kind in ("Strong", "StrongEmphasis"):
                updated = {**style, "bold": True}
                for child in n.children:
                    walk_ast(child, updated)

            elif kind == "Emphasis":
                updated = {**style, "font": "b"}
                for child in n.children:
                    walk_ast(child, updated)

            elif kind == "CodeSpan":
                add_text(f"[{n.children}]", style)

            elif kind == "Link":
                add_text(
                    f"{self._capture_text(n)} ({n.dest})",
                    style
                )

            elif kind == "LineBreak":
                add_text("\n", style)

            elif hasattr(n, "children"):
                for child in n.children:
                    walk_ast(child, style)

        defaults = {
            "font": "a",
            "width": 1,
            "height": 1,
            "bold": False,
            "invert": False,
            "underline": 0,
        }

        walk_ast(node, defaults)
        return runs

    
    def _print_wrapped_runs(self, runs):
        lines = self.text_layout.wrap(runs)

        for line in lines:
            for run in line:
                with self.styles.apply(
                    font=run.font,
                    bold=run.bold,
                    width=run.width,
                    height=run.height,
                    invert=run.invert,
                    underline=run.underline,
                ):
                    self.p.write(run.text)

            self.p.newline()
    
    # ---------------------------
    # Streaming text writer
    # ---------------------------
    def _write_text(self, text):
        nodes = parse_commands(text)

        for node in nodes:
            if isinstance(node, Text):
                encode_and_send_line(self.p.printer, node.value)
                continue

            cmd = node.name
            content = node.argument.strip()

            if cmd == "qrcode":
                if content:
                    self.p.qr(content)

            elif cmd == "barcode":
                if content:
                    parts = content.split(":")
                    code = parts[0]
                    code_type = (
                        parts[1].upper()
                        if len(parts) > 1
                        else "EAN13"
                    )
                    self.p.barcode(code, code_type)

            
            elif cmd == "upside_down":
                send_raw(self.p.printer, b"\x1b\x7b\x01")
                try:
                    self._render_command_children(node.children)
                finally:
                    send_raw(self.p.printer, b"\x1b\x7b\x00")
                    
            elif cmd == "invert":
                with self.styles.apply(invert=True):
                    self._render_command_children(node.children)

            elif cmd == "underline":
                with self.styles.apply(underline=1):
                    self._render_command_children(node.children)
                    
            elif cmd == "underline2":
                with self.styles.apply(underline=2):
                    self._render_command_children(node.children)

            elif cmd == "font_b":
                with self.styles.apply(font="b"):
                    self._render_command_children(node.children)
                    
            elif cmd == "size":
                dimensions, separator, body = node.argument.partition(":")

                if not separator:
                    raise ValueError("Expected [size:WIDTHxHEIGHT:TEXT]")
                try:
                    width, height = map(int, dimensions.split("x"))
                except ValueError as e:
                    raise ValueError(
                        f"Invalid size: {dimensions}"
                    ) from e
                    
                if not (1 <= width <= 8 and 1 <= height <= 8):
                    raise ValueError("Size must be between 1x1 and 8x8")

                with self.styles.apply(width=width, height=height):
                    self._render_command_children(parse_commands(body))
                    
                    
            elif cmd in ("left", "center", "right"):
                self.p.newline()
                with self.styles.apply(align=cmd):
                    self._render_command_children(node.children)
                    self.p.newline()
                    
            elif cmd == "print_image":
                paths, kwargs = self._parse_print_image(content)
                print_image_cmd(paths, printer=self.p.printer, **kwargs)

            elif cmd == "print_image_base64":
                encoded, kwargs = self._parse_print_image(content)
                image = decode_base64_image(encoded)
                print_image_cmd(image, printer=self.p.printer, **kwargs)
                
            elif cmd == "ascii":
                argument = node.argument
                font = "small"
                text = argument

                if argument.startswith("font="):
                    option, separator, text = argument.partition(":")

                    if not separator:
                        raise ValueError(
                            "Expected [ascii:font=NAME:TEXT]"
                        )

                    font = option.removeprefix("font=")

                state = self.styles.state

                if state["font"] != "a":
                    raise ValueError("ASCII art currently requires Font A")

                max_columns = PRINTER_CHAR_WIDTH // state["width"]

                lines = render_ascii_art(
                    text,
                    max_width=max_columns,
                    font=font
                )

                printer = self.p.printer
                printer._raw(b"\n")

                for line in lines:
                    printer._raw(line.encode("ascii") + b"\n")
                        
    # ---------------------------
    # Plain text extractor
    # ---------------------------

    def _capture_text(self, node):
        parts = []

        def walk(n):
            if n.__class__.__name__ == "RawText":
                parts.append(n.children)
            else:
                for c in getattr(n, "children", []):
                    walk(c)

        walk(node)
        return ftfy.fix_text("".join(parts)).strip()
    
    # ---------------------------
    # Segment extractor for inline formatting
    # ---------------------------

    def _collect_segments(self, node, bold=False, italic=False):
        segments = []

        def walk(n, b, i):
            t = n.__class__.__name__

            if t == "RawText":
                segments.append((ftfy.fix_text(n.children), b, i))

            elif t in ("Strong", "StrongEmphasis"):
                for child in n.children:
                    walk(child, True, i)

            elif t == "Emphasis":
                for child in n.children:
                    walk(child, b, True)

            elif t == "CodeSpan":
                segments.append((f"[{n.children}]", b, i))

            elif t == "Link":
                text = self._capture_text(n)
                segments.append((f"{text} ({n.dest})", b, i))

            elif hasattr(n, "children"):
                for c in n.children:
                    walk(c, b, i)

        walk(node, bold, italic)
        return segments

    def _write_text_preserving_newlines(self, text):
        parts = text.split("\n")

        for i, part in enumerate(parts):
            if i > 0:
                self.p.newline(1)

            if part:
                self._write_text(part)

    # ---------------------------
    # Wrap segments
    # ---------------------------

    def _wrap_segments(self, segments, width):
        lines = []
        current = []
        length = 0

        for text, b, i in segments:
            parts = re.findall(r'\S+|\s+', text)

            for part in parts:
                if length + len(part) > width and current:
                    lines.append(current)
                    current = []
                    length = 0

                current.append((part, b, i))
                length += len(part)

        if current:
            lines.append(current)

        return lines or [[]]


    # ---------------------------
    # Correct Alignment
    # ---------------------------
    def _render_wrapped_block(self, runs, prefix, continuation):
        layout = self.text_layout

        prefix_units = len(prefix) * layout.FONT_UNITS["a"]
        continuation_units = (
            len(continuation) * layout.FONT_UNITS["a"]
        )

        reserved = max(prefix_units, continuation_units)
        available = layout.MAX_UNITS - reserved

        if available <= 0:
            raise ValueError(
                "List indentation exceeds printer width"
            )

        lines = layout.wrap(runs, max_units=available)

        for index, line in enumerate(lines):
            self.p.write(
                prefix if index == 0 else continuation
            )

            for run in line:
                with self.styles.apply(
                    font=run.font,
                    bold=run.bold,
                    width=run.width,
                    height=run.height,
                    invert=run.invert,
                    underline=run.underline,
                ):
                    self.p.write(run.text)

            self.p.newline()


    # ---------------------------
    # List alignment
    # ---------------------------        
    def _current_counter_width(self):
        # width of largest number in current list level
        if not self.list_counters:
            return 2
        n = self.list_counters[-1]
        if n is None:
            return 0
        return len(str(max(n, 1)))

    # ---------------------------
    # Render a segment line with alignment
    # ---------------------------

    def _render_segment_line(self, segments, width, align):
        text_len = sum(len(t) for t, _, _ in segments)
        text_len = min(text_len, width)

        if align == "right":
            pad_left = width - text_len
            pad_right = 0
        elif align == "center":
            pad_left = (width - text_len) // 2
            pad_right = width - text_len - pad_left
        else:
            pad_left = 0
            pad_right = width - text_len

        line = []

        if pad_left > 0:
            line.append((" " * pad_left, False, False))

        line.extend(segments)

        if pad_right > 0:
            line.append((" " * pad_right, False, False))

        for txt, b, i in line:
            with self.styles.apply(bold=b):
                self.p.write(txt)

    def _render_heading_text(
        self,
        text,
        font="a",
        width=1,
        height=1,
        bold=False,
        align="left",
    ):
        runs = [
            TextRun(
                text=text,
                font=font,
                width=width,
                height=height,
                bold=bold,
            )
        ]

        lines = self.text_layout.wrap(runs)

        with self.styles.apply(align=align):
            for line in lines:
                for run in line:
                    with self.styles.apply(
                        font=run.font,
                        width=run.width,
                        height=run.height,
                        bold=run.bold,
                    ):
                        self.p.write(run.text)

                self.p.newline()

    # ---------------------------
    # Node traversal
    # ---------------------------

    def _node(self, node):
        t = node.__class__.__name__

        # --- Inline ---
        if t == "RawText":
            self._write_text(node.children)

        elif t == "CodeSpan":
            self._write_text(f"[{node.children}]")

        elif t == "LineBreak":
            self.p.newline()
            
        elif t == "BlankLine":
            self.p.newline()

        elif t in ("Strong", "StrongEmphasis"):
            prev = self.bold
            self.bold = True
            for c in node.children:
                self._node(c)
            self.bold = prev

        elif t == "Emphasis":
            prev = self.italic
            self.italic = True
            for c in node.children:
                self._node(c)
            self.italic = prev

        # --- Blocks ---
        elif t == "Paragraph":
            runs = self._collect_text_runs(node)
            self._print_wrapped_runs(runs)

        elif t == "Heading":
            level = node.level
            text = self._capture_text(node)

            if level == 1:
                self.p.hr()

                self._render_heading_text(
                    text.upper(),
                    font="a",
                    width=2,
                    height=2,
                    bold=True,
                    align="center",
                )

                self.p.hr()

            elif level == 2:
                self.p.newline(2)

                self._render_heading_text(
                    text.upper(),
                    font="a",
                    width=2,
                    height=1,
                    bold=True,
                )

                self.p.hr()

            elif level == 3:
                self._render_heading_text(
                    text,
                    font="a",
                    width=1,
                    height=1,
                    bold=True,
                )

            elif level == 4:
                self._render_heading_text(f"# {text}")

            elif level == 5:
                self._render_heading_text(f"- {text}")

            elif level == 6:
                self._render_heading_text(f" {text}")

            self.p.newline()
       
        elif t == "FencedCode":
            self.p.hr()

            content = node.children
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                parts = []
                for c in content:
                    if hasattr(c, "children"):
                        parts.append(str(c.children))
                    else:
                        parts.append(str(c))
                text = "".join(parts)
            else:
                text = str(content)

            for line in text.splitlines():
                self.p.wrapped_text(line)

            self.p.hr()

        elif t == "ThematicBreak":
            self.p.hr()

        elif t == "List":
            is_ordered = getattr(node, "ordered", False)

            counter_state = {
                "ordered": is_ordered,
                "counter": 0,
                "max_digits": 1
            }

            self.list_stack.append(counter_state)

            self.indent_level += 2
            for item in node.children:
                # pre-scan to compute max digits
                if is_ordered:
                    counter_state["counter"] += 1
                    counter_state["max_digits"] = max(
                        counter_state["max_digits"],
                        len(str(counter_state["counter"]))
                    )

            # reset counter for actual render
            counter_state["counter"] = 0

            for item in node.children:
                self._node(item)

            self.indent_level -= 2
            self.list_stack.pop()


        elif t == "Link":
            text = self._capture_text(node)
            url = node.dest
            self._write_text(f"{text} ({url})")

        elif t == "AutoLink":
            self._write_text(node.dest)

        elif t == "ListItem":
            state = self.list_stack[-1] if self.list_stack else None

            if state and state["ordered"]:
                state["counter"] += 1
                num = state["counter"]

                width = state["max_digits"]

                bullet = f"{str(num).rjust(width)}. "
            else:
                bullet = "- "

            prefix = " " * self.indent_level + bullet
            continuation = " " * (self.indent_level + len(bullet))

            first_block = True

            for child in node.children:
                ct = child.__class__.__name__

                if ct == "Paragraph":
                    runs = self._collect_text_runs(child)

                    self._render_wrapped_block(
                        runs,
                        prefix if first_block else continuation,
                        continuation
                    )

                    first_block = False

                elif ct == "List":
                    self.p.newline()
                    self._node(child)
                    first_block = False

                else:
                    self.p.write(prefix if first_block else continuation)
                    self._node(child)
                    first_block = False


        elif t in ("Table", "TableBlock"):
            self.tables.render(node, borders=TABLE_BORDERS)

        elif hasattr(node, "children"):
            for c in node.children:
                self._node(c)
                
        if DEBUG_AST:
            print("NODE:", t)
            
    def _render_command_children(self, nodes):
        for node in nodes:
            if isinstance(node, Text):
                encode_and_send_line(self.p.printer, node.value)
            else:
                self._write_text(f"[{node.name}:{node.argument}]")

    
    def _print_image_restoring_state(self, image, kwargs):
        printer = self.p.printer

        # Finish any preceding text
        printer._raw(b"\n")

        try:
            print_image_cmd(
                image,
                printer=printer,
                **kwargs
            )
        finally:
            # Ensure alignment change happens at a line boundary
            printer._raw(b"\n")

            # Restore tracked styles
            self.styles._apply(self.styles.state)

            # Explicitly restore ESC/POS alignment
            align = self.styles.state.get("align", "left")
            align_code = {
                "left": 0,
                "center": 1,
                "right": 2,
            }[align]

            printer._raw(bytes([0x1B, 0x61, align_code]))


    # ---------------------------
    # Render entry
    # ---------------------------

    def render(self, ast):
        if DEBUG_AST:
            self._debug_node(ast)
        for node in ast.children:
            self._node(node)

    def _debug_node(self, node, depth=0):
        indent = "  " * depth
        t = node.__class__.__name__

        if isinstance(node, str):
            print(f"{indent}STRING: {node!r}", file=sys.stderr)
            return

        children = getattr(node, "children", None)

        if isinstance(children, str):
            print(
                f"{indent}{t}: {children!r}",
                file=sys.stderr
            )
        else:
            print(f"{indent}{t}", file=sys.stderr)

            if isinstance(children, list):
                for child in children:
                    self._debug_node(child, depth + 1)

    def _parse_print_image(self, content):
        """
        Parse [print_image:...] content into (paths, kwargs)
        """
        first_space = content.find(" ")

        if first_space == -1:
            img_paths = content
            opts = []
        else:
            img_paths = content[:first_space]
            opts = content[first_space + 1:].split()

        kwargs = {}
        for o in opts:
            if o.startswith("scale="):
                kwargs["scale_width"] = int(o.split("=")[1])
            elif o.startswith("align="):
                kwargs["align"] = o.split("=")[1]
            elif o.startswith("width_mm="):
                kwargs["width_mm"] = float(o.split("=")[1])
            elif o.startswith("height_mm="):
                kwargs["height_mm"] = float(o.split("=")[1])
            elif o.startswith("spacing="):
                kwargs["spacing"] = int(o.split("=")[1])
            elif o.startswith("rotate="):
                kwargs["rotate"] = int(o.split("=", 1)[1])

        return img_paths, kwargs
    
# ---------------------------
# Entry point
# ---------------------------

def render_markdown(md_text):
    
    if(DEBUG_AST):
        print(
            "MARKDOWN INPUT:",
            repr(md_text[:300]),
            "LENGTH:",
            len(md_text),
            file=sys.stderr
        )

    printer = EscPosPrinter()
    renderer = AstPrinter(printer)
    md = Markdown(extensions=[GFM])
    ast = md.parse(md_text)
    renderer.render(ast)


def main(args=None):
    import argparse
    import os

    
    parser = argparse.ArgumentParser(
        description="Print Markdown to ESC/POS printer.",
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument("file", nargs="?", help="Markdown file")

    # Optional future flags can go here
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")

    # Attach the extra QR/barcode help to the epilog
    parser.epilog = load_help()

    parsed = parser.parse_args(args)

    if parsed.file:
        if not os.path.exists(parsed.file):
            print(f"File not found: {parsed.file}")
            sys.exit(1)
        with open(parsed.file, "r", encoding="utf-8") as f:
            md = f.read()
    else:
        md = sys.stdin.read()

    render_markdown(md)



if __name__ == "__main__":
    main()