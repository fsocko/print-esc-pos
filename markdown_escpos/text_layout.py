import re
from dataclasses import dataclass


@dataclass
class TextRun:
    text: str
    font: str = "a"
    width: int = 1
    height: int = 1
    bold: bool = False
    invert: bool = False
    underline: int = 0


class TextLayout:
    MAX_UNITS = 192

    FONT_UNITS = {
        "a": 4,
        "b": 3,
    }

    def char_width(self, run):
        return self.FONT_UNITS[run.font] * run.width

    def measure(self, run):
        return len(run.text) * self.char_width(run)

    def wrap(self, runs, max_units=None):
      if max_units is None:
          max_units = self.MAX_UNITS

      if not 0 < max_units <= self.MAX_UNITS:
          raise ValueError("Invalid wrapping width")

      lines = []
      current = []
      used = 0
      pending_space = []

      def append_text(text, source):
          nonlocal used

          if not text:
              return

          if (
              current
              and current[-1].font == source.font
              and current[-1].width == source.width
              and current[-1].height == source.height
              and current[-1].bold == source.bold
              and current[-1].invert == source.invert
              and current[-1].underline == source.underline
          ):
              current[-1].text += text
          else:
              current.append(
                  TextRun(
                      text=text,
                      font=source.font,
                      width=source.width,
                      height=source.height,
                      bold=source.bold,
                      invert=source.invert,
                      underline=source.underline,
                  )
              )

          used += len(text) * self.char_width(source)

      def flush_line():
          nonlocal current, used
          lines.append(current)
          current = []
          used = 0

      def place_word(word_runs):
          nonlocal pending_space

          word_width = sum(
              self.measure(run) for run in word_runs
          )

          space_width = sum(
              self.measure(run) for run in pending_space
          ) if current else 0

          if current and used + space_width + word_width > max_units:
              flush_line()
              pending_space = []

          if current:
              for run in pending_space:
                  append_text(run.text, run)

          pending_space = []

          for run in word_runs:
              for char in run.text:
                  if used + self.char_width(run) > max_units:
                      flush_line()

                  append_text(char, run)

      word = []

      for run in runs:
          for token in re.findall(r'\n|[^\S\n]+|[^\s]+', run.text):
              if token == "\n":
                  if word:
                      place_word(word)
                      word = []

                  pending_space = []
                  flush_line()
                  continue

              if token.isspace():
                  if word:
                      place_word(word)
                      word = []

                  pending_space.append(
                      TextRun(
                          text=token,
                          font=run.font,
                          width=run.width,
                          height=run.height,
                          bold=run.bold,
                          invert=run.invert,
                          underline=run.underline,
                      )
                  )
              else:
                  word.append(
                      TextRun(
                          text=token,
                          font=run.font,
                          width=run.width,
                          height=run.height,
                          bold=run.bold,
                          invert=run.invert,
                          underline=run.underline,
                      )
                  )

      if word:
          place_word(word)

      if current:
          flush_line()

      return lines