# ESC/POS Feature Demo

Plain text, followed by a blank line.

Second paragraph.

## Markdown heading

**Bold** and *italic* text.

- First list item
- Second list item

| Item | Qty |
| --- | ---: |
| Apples | 2 |
| Pears | 3 |

---

[underline:Single underline]

[underline2:Double underline]

[invert:Inverse text]

[upside_down:Upside down]

[font_b:Alternate font B]

[size:2x2:Double size]

[size:2x1:Wide text]

[size:1x2:Tall text]

[underline:Outer [invert:inner] outer]

[size:2x2:Large [size:1x1:small] large]

[left:LEFT]

[center:CENTER]

[right:RIGHT]

Normal left-aligned text again.

[center:[size:2x2:CENTERED TITLE]]

[print_image:smile.png scale=50 align=center]

Text after the image should be left aligned.

[qrcode:https://example.com]

[barcode:123456789012:EAN13]


## Additional command tests

ASCII art, rendered as a block without Markdown wrapping:

[ascii:HI]

[ascii:font=mini:OK]

[invert:[ascii:font=small:ON]]

[center:[ascii:font=mini:HI]]

Image rotation (clockwise):

[print_image:smile.png scale=30 rotate=90 align=center]

Text after rotated image should be left aligned.

Embedded base64 PNG image:

[print_image_base64:iVBORw0KGgoAAAANSUhEUgAAADAAAAAYCAIAAAAzn+mLAAAAnUlEQVR42u2XwQrAIAxDzej//3J3EGSMUU2trox58lQeaRMrVLWkOqmAVPUoyY4kkQpAvaRT6Ae6dOd9IACVxmCS/cLY7pHNPep6WZIIswOIEqY/1LYXKGGoyJVuUTbB2R6NAtVyzagj1X094mZoHGtSGG6obawQYTwue8SKEsZv+xtW+OrizKGGFb5FTT2uK3Y6iUrCzy5oyPYNOgE5a1pEk2XJtwAAAABJRU5ErkJggg== scale=30 align=center]

Text after embedded image should be left aligned.

End of demo.
