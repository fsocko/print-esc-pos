from contextlib import contextmanager


class StyleManager:
    
    DEFAULTS = {
        "invert": False,
        "bold": False,
        "underline": 0,
        "font": "a",
        "width": 1,
        "height": 1,
        "align": "left",
    }

    def __init__(self, printer):
        self.printer = printer
        self.state = self.DEFAULTS.copy()

    def _apply(self, state):
      ordinary = {
          key: value
          for key, value in state.items()
          if key not in ("width", "height", "align")
      }

      self.printer.set(**ordinary)

      width = state["width"]
      height = state["height"]

      size_byte = ((width - 1) << 4) | (height - 1)
      self.printer._raw(bytes([0x1D, 0x21, size_byte]))

      align_code = {
          "left": 0,
          "center": 1,
          "right": 2,
      }[state["align"]]

      self.printer._raw(bytes([0x1B, 0x61, align_code]))

    @contextmanager
    def apply(self, **changes):
        previous = self.state.copy()
        updated = {**previous, **changes}

        self._apply(updated)
        self.state = updated

        try:
            yield
        finally:
            self._apply(previous)
            self.state = previous