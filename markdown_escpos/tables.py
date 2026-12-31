# markdown_escpos/tables.py
import ftfy
import printer_utils

from .utils import is_number

PRINTER_CHAR_WIDTH  = printer_utils.PRINTER_CHAR_WIDTH


class TableRenderer:
        
    def __init__(self, renderer):
        self.renderer = renderer

    @property
    def p(self):
        return self.renderer.p

    def render(self, node, borders=True, truncate_fallback=True):
      header = []
      body = []

      # Extract rows
      if hasattr(node, "header") and node.header:
          header.append([c for c in node.header.children])

      for row in getattr(node, "children", []):
          if getattr(row, "is_header", False):
              continue
          body.append([c for c in row.children])

      if not header and not body:
          return

      col_count = max(
          max(len(r) for r in header) if header else 0,
          max(len(r) for r in body) if body else 0
      )

      # Normalize alignments
      # Extract alignment from header cells
      first_row = node.children[0]
      norm_align = []

      for i in range(col_count):
          if i < len(first_row.children):
              align = getattr(
                  first_row.children[i],
                  "align",
                  None
              )
          else:
              align = None

          norm_align.append(
              align if align in ("left", "center", "right")
              else None)

      # Compute column widths
      col_widths = []

      for col in range(col_count):
          max_len = 0

          for row in header + body:
              if col >= len(row):
                  continue

              segs = self.renderer._collect_segments(row[col])
              text = "".join(t for t, _, _ in segs)
              max_len = max(max_len, len(text))

          col_widths.append(min(max_len, 30))

      # Overflow handling
      total_width = sum(col_widths) + (col_count - 1)

      if total_width > PRINTER_CHAR_WIDTH:
          if truncate_fallback:
              scale = (
                  PRINTER_CHAR_WIDTH - (col_count - 1)
              ) / sum(col_widths)

              col_widths = [
                  max(5, int(w * scale))
                  for w in col_widths
              ]
          else:
              return

      # Border drawing
      def draw_border():
          if not borders:
              return

          for i, w in enumerate(col_widths):
              self.p.write("-" * w)

              if i < len(col_widths) - 1:
                  self.p.write("+")

          self.p.newline()

      # Render table
      draw_border()

      if header:
          self._render_row(
              header[0],
              col_widths,
              norm_align,
              borders
          )
          draw_border()

      for row in body:
          self._render_row(
              row,
              col_widths,
              norm_align,
              borders
          )

      draw_border()

      if self.renderer.debug_ast:
        
        print("TABLE ALIGNMENT DEBUG")

        for row in node.children:
            for i, cell in enumerate(row.children):
                print(
                    f"Column {i}: "
                    f"align={getattr(cell, 'align', None)!r}, "
                    f"header={getattr(cell, 'header', None)!r}"
                )
        
        self._log_table(col_widths, norm_align)
      
              
    def _render_row(self, row_nodes, col_widths, alignments, borders):
            col_count = len(col_widths)
    
            wrapped_cols = []
            max_lines = 0
    
            # Wrap all columns
            for col_idx in range(col_count):
                if col_idx < len(row_nodes):
                    segments = self.renderer._collect_segments(row_nodes[col_idx])
                else:
                    segments = []
    
                wrapped = self.renderer._wrap_segments(segments, col_widths[col_idx])
                wrapped_cols.append(wrapped)
                max_lines = max(max_lines, len(wrapped))
    
            # Normalize height
            for col_idx in range(col_count):
                while len(wrapped_cols[col_idx]) < max_lines:
                    wrapped_cols[col_idx].append([])
    
            # Render lines
            for line_idx in range(max_lines):
                for col_idx in range(col_count):
                    segs = wrapped_cols[col_idx][line_idx]
                    width = col_widths[col_idx]
    
                    align_mode = alignments[col_idx]
    
                    # Auto-align numbers ONLY if no explicit alignment
                    cell_text = "".join(t for t, _, _ in segs).strip()
                    if align_mode is None:
                        align_mode = "right" if is_number(cell_text) else "left"
    
                    # CONTENT (exact width, no extra padding)
                    text = "".join(t for t, _, _ in segs)
                    text = ftfy.fix_text(text)
    
                    if len(text) > width:
                        text = text[:width]
    
                    if align_mode == "right":
                        text = text.rjust(width)
                    elif align_mode == "center":
                        text = text.center(width)
                    else:
                        text = text.ljust(width)
    
                    self.p.write(text)
    
                    # Internal separator
                    if col_idx < col_count - 1:
                        self.p.write("|")
    
                self.p.newline()

      
      # ---------------------------
    # Table rendering
    # ---------------------------

    def _log_table(self, col_widths, alignments):
        print("TABLE DEBUG")
        print("Widths:", col_widths)
        print("Align :", alignments)