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

    ALIGN_CODES = {
        "left": 0,
        "center": 1,
        "right": 2,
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

        self.printer._raw(
            bytes([0x1D, 0x21, size_byte])
        )

    def _set_align(self, align):
        self.printer._raw(
            bytes([
                0x1B,
                0x61,
                self.ALIGN_CODES[align],
            ])
        )

    @contextmanager
    def apply(self, **changes):
        previous = self.state.copy()
        updated = {**previous, **changes}

        alignment_changed = (
            updated["align"] != previous["align"]
        )

        if alignment_changed:
            self._set_align(updated["align"])

        self._apply(updated)
        self.state = updated

        try:
            yield
        finally:
            self._apply(previous)

            if alignment_changed:
                self._set_align(previous["align"])

            self.state = previous