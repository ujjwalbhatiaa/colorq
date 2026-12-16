# colorq — Colour Converter & WCAG Contrast Checker

A zero-dependency Python CLI for the colour questions that come up while
building interfaces: What is this hex in HSL? Does this text colour pass
WCAG AA on that background? What do I get if I blend these two?

## Install

```bash
git clone https://github.com/ujjwalbhatiaa/colorq.git
cd colorq
python3 -m colorq --help   # no dependencies, Python 3.10+
```

## Usage

```bash
python3 -m colorq show '#3b82f6'
python3 -m colorq show rebeccapurple --json
python3 -m colorq convert 'hsl(217, 91%, 60%)' hex
python3 -m colorq contrast '#767676' '#ffffff'
python3 -m colorq blend 'rgba(0,0,0,0.5)' '#ffffff'
python3 -m colorq mix '#ff0000' '#0000ff' --weight 0.25
python3 -m colorq gradient '#1e3a8a' '#93c5fd' --steps 7
python3 -m colorq best-text '#facc15'
```

Accepted inputs: `#rgb`, `#rrggbb`, `#rrggbbaa`, `rgb(r, g, b)`,
`rgba(r, g, b, a)`, `hsl(h, s%, l%)`, `hsla(...)`, and common CSS colour
names.

## Contrast checking

`contrast` implements the WCAG 2.x relative-luminance formula exactly
(sRGB linearization with the 0.03928 threshold, 0.2126/0.7152/0.0722
weights) and reports pass/fail for all four thresholds: AA large text
(3.0), AA normal text (4.5), AAA large text (4.5), AAA normal text (7.0).
Black on white gives the maximum 21.00:1; `#767676` on white gives
4.54:1, the classic lightest grey that still passes AA for normal text.

## Library use

```python
from colorq import parse, contrast_ratio

ratio = contrast_ratio(parse("#1f2937"), parse("#f9fafb"))
print(f"{ratio:.2f}:1")
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

30 tests cover parsing (hex/rgb/hsl/names, alpha, hue wrap, invalid
input), conversion round-trips, known WCAG reference ratios, blending,
mixing, gradients, and the CLI exit codes.

## License

MIT
