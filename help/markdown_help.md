ESC/POS MARKDOWN PRINTER
=======================

Print Markdown documents using the ESC/POS thermal printer.

STANDARD MARKDOWN
-----------------
  Headings              # through ######
  Bold / italic         **bold** and *italic*
  Lists                 Ordered and unordered
  Tables                GitHub-flavored Markdown
  Links                 Text and URL
  Code blocks           Fenced code
  Horizontal rules      ---
  Paragraphs            Blank lines and line breaks preserved


CUSTOM TEXT STYLES
------------------
  [invert:TEXT]         White text on black background
  [upside_down:TEXT]    Rotate text 180 degrees
  [underline:TEXT]      Single underline
  [underline2:TEXT]     Double underline
  [font_b:TEXT]         Alternate, smaller printer font

  Styles may be nested:

    [underline:Hello [invert:world] again]


SPECIAL COMMANDS
----------------
  [qrcode:TEXT]         Print a QR code
  [barcode:CODE]        Barcode (default EAN13)
  [barcode:CODE:TYPE]   Barcode with specified symbology

  Examples:

    [qrcode:https://example.com]
    [barcode:123456789012:EAN13]


IMAGES
------
  Syntax:

    [print_image:PATH OPTIONS]

  Options:

    scale=1-100         Percentage of printer width
    width_mm=NUMBER     Target width in millimeters
    height_mm=NUMBER    Target height in millimeters
    align=POSITION      left, center or right
    spacing=NUMBER      Spacing between images

  Example:

    [print_image:logo.png scale=80 align=center]


PLANNED IMPROVEMENTS
--------------------
  - Measure Font B character width for correct wrapping.
  - Add [size:2x2:TEXT] and other text sizes.
  - Add line-level alignment (center, right).
  - Integrate images into the balanced-bracket parser.
  - Support escaped brackets in commands.
  - Unify Markdown formatting with the style manager.