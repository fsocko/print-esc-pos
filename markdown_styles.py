from contextlib import contextmanager


class StyleManager:
    
    DEFAULTS = {
        "invert": False,
        "bold": False,
        "underline": 0,
        "font": "a",
        "width": 1,
        "height": 1,
    }

    def __init__(self, printer):
        self.printer = printer
        self.state = self.DEFAULTS.copy()

    def _apply(self, state):
    # Apply ordinary styles through python-escpos
      ordinary = {
          key: value
          for key, value in state.items()
          if key not in ("width", "height")
      }
      self.printer.set(**ordinary)
      # Apply character scaling through GS ! n
      width = state["width"]
      height = state["height"]
      size_byte = ((width - 1) << 4) | (height - 1)

      self.printer._raw(
          bytes([0x1D, 0x21, size_byte])
      )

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