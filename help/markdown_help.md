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
  Code blocks           Fenced code (All code must be tab indented)
  Horizontal rules      ---
  Paragraphs            Source line breaks and blank lines preserved

CUSTOM TEXT STYLES
------------------
  [invert:TEXT]         White text on black background
  [upside_down:TEXT]    Rotate text 180 degrees
  [underline:TEXT]      Single underline
  [underline2:TEXT]     Double underline
  [font_b:TEXT]         Alternate, smaller printer font
  [size:WxH:TEXT]       Character scaling, W and H from 1 to 8

  Examples:
    [size:2x2:IMPORTANT]
    [size:2x1:Wide text]
    [size:1x2:Tall text]
    [underline:Hello [invert:world] again]

  Styles may be nested. Font B and scaled text may require
  adjusted wrapping; Font B character capacity is not yet measured.

ALIGNMENT
---------
  [left:TEXT]           Left-align a complete line
  [center:TEXT]         Center a complete line
  [right:TEXT]          Right-align a complete line

  Example:
    [center:[size:2x2:IMPORTANT]]

  Alignment commands should occupy their own line.
  Previous alignment is restored afterward.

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
  [print_image:PATH OPTIONS]
                        Print from file path; multiple paths may
                        be separated by |.
  [print_image_base64:DATA OPTIONS]
                        Print embedded base64-encoded image data
                        on one physical source line.

  Options:
    scale=1-100         Percentage of printer width
    width_mm=NUMBER     Target width in millimeters
    height_mm=NUMBER    Target height in millimeters
    align=POSITION      left, center or right
    spacing=NUMBER      Spacing between multiple path images
    rotate=DEGREES      Rotate image clockwise before printing

  Examples:
    [print_image:logo.png scale=80 align=center]
    [print_image_base64:BASE64_DATA scale=50 align=center]
    [print_image:logo.png scale=50 rotate=90 align=right]

  Images should occupy their own line and not be nested in
  text styles. Image output has line-feed isolation and
  restores left alignment after printing.

ASCII ART
---------
  [ascii:TEXT]          Render FIGlet ASCII art.
                        No wrapping or Markdown parsing.
                        Inherits current alignment and styles.
                        Font A only until Font B is calibrated.

  Examples:
    [ascii:HELLO]
    [ascii:font=slant:HI]
    [invert:[ascii:font=small:WARNING]]
    [center:[ascii:font=mini:STATUS]]



CURRENT LIMITATIONS / TODO
--------------------------
  Text layout:
  - Measure Font B character capacity and implement font-aware wrapping.
  - Account for scaled text in wrapping calculations.
  - Markdown emphasis formatting is temporarily disabled.
  - Explicit [font_b:TEXT] remains available; wrapping may be inaccurate.
  - Investigate bold rendering and style restoration.

  Command parsing:
  - Support escaped brackets in custom commands.
  - Handle custom commands split across Marko AST nodes.

  Images:
  - Validate nested image/style-state interactions.
  - Strengthen image dimension and decoded-size limits.


- TODO
  - In some cases, I think table alignment etc may be broken
  - Integrate font renderer?