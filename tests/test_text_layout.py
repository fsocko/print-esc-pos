from markdown_escpos.text_layout import TextLayout, TextRun

# TO RUN from base dir (printing)
# py -m tests.test_text_layout


layout = TextLayout()


def plain(lines):
    return [
        "".join(run.text for run in line)
        for line in lines
    ]


def check_widths(lines):
    for line in lines:
        width = sum(layout.measure(run) for run in line)
        assert width <= layout.MAX_UNITS, (
            f"Line exceeds width: {width}"
        )


def test_hard_wrapping():
    cases = [
        (TextRun("A" * 49), [48, 1]),
        (TextRun("B" * 65, font="b"), [64, 1]),
        (TextRun("C" * 25, width=2), [24, 1]),
        (TextRun("D" * 13, width=4), [12, 1]),
    ]

    for run, expected in cases:
        lines = layout.wrap([run])
        lengths = [len(line) for line in plain(lines)]

        assert lengths == expected, (
            f"Expected {expected}, got {lengths}"
        )

        assert "".join(plain(lines)) == run.text
        check_widths(lines)


def test_word_wrapping():
    text = "Hello " + "world " * 12
    lines = layout.wrap([TextRun(text)])

    check_widths(lines)

    for line in plain(lines)[:-1]:
        assert not line.endswith(" ")

    assert " ".join(
        line.strip() for line in plain(lines)
    ).split() == text.split()


def test_mixed_fonts():
    runs = [
        TextRun("Normal text ", font="a"),
        TextRun("WIDE WORD", font="a", width=2),
        TextRun(" smaller text", font="b"),
    ]

    lines = layout.wrap(runs)

    check_widths(lines)

    assert " ".join(
        " ".join(plain(lines)).split()
    ) == " ".join(
        "".join(run.text for run in runs).split()
    )


def test_newlines():
    lines = layout.wrap([
        TextRun("First line\nSecond line")
    ])

    assert plain(lines) == [
        "First line",
        "Second line",
    ]


if __name__ == "__main__":
    test_hard_wrapping()
    test_word_wrapping()
    test_mixed_fonts()
    test_newlines()

    print("All text layout tests passed.")



def test_mixed_command_widths():
    runs = [
        TextRun("Normal ", font="a"),
        TextRun("WIDE", font="a", width=2),
        TextRun(" narrow", font="b"),
        TextRun(" normal again", font="a"),
    ]

    lines = layout.wrap(runs)

    check_widths(lines)

    assert " ".join(
        " ".join(plain(lines)).split()
    ) == "Normal WIDE narrow normal again"