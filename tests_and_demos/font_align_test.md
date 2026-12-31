# FONT / WRAP / ALIGN TEST

## 1. Fixed-width boundaries

49 characters:
123456789012345678901234567890123456789012345678
9

60 characters:
123456789012345678901234567890123456789012345678
901234567890

## 2. Font B width discovery

[font_b:1234567890123456789012345678901234567890123456789012345678901234
56789012]

## 3. Scaling: expected nominal columns

Font A 48 / horizontal multiplier.
Vertical multiplier changes height, not columns.

Size 1x1: 49 chars; boundary check.
[size:1x1:123456789012345678901234567890123456789012345678
9]

Size 1x2: 49 chars; boundary check.
[size:1x2:123456789012345678901234567890123456789012345678
9]

Size 2x1: 25 chars; boundary check.
[size:2x1:123456789012345678901234
5]

Size 2x2: 25 chars; boundary check.
[size:2x2:123456789012345678901234
5]

Size 4x4: 13 chars; boundary check.
[size:4x4:123456789012
3]


@ 8x8 printed as a normal font, test not valid.


## 4. Alignment and restoration

@ Seems to be behaving correctly

## 5. Aligned scaled text

@ Seems to be behaving correctly

## 6. Nested font / size / alignment

@ Seems to be behaving correctly

## 7. Word wrapping vs hard wrapping
The following line has spaces. Watch whether the
@ a space is added at beginning of line| |renderer wraps at word boundaries or the printe
|@ wrapped at r of printer|r wraps midword.

[size:2x1:ALPHA BRAVO CHARLIE DELT|@WRAPS ON A OF DELTA|A ECHO FOXTROT]

@ Did not wrap originally, extended the line, now wraps on November correctly.

[font_b:ALPHA BRAVO CHARLIE DELTA ECHO FOXTROT GOLF HOTEL INDIA JULIET KILO LIMA MIKE NOVEMBER OSCAR PAPA]

## 8. Style changes within a line

Seems to be OK.

## 9. Other layout influences
Heading size/alignment restoration:

### Heading three

Seems OK

- List item with a long continuation that may wrap differently from a normal paragraph|@ WRAPS OK|
 when it reaches the configured line width.

END OF TEST
