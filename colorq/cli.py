"""Command-line interface for colorq."""

from __future__ import annotations

import argparse
import json
import sys

from .core import (
    Color,
    best_text_on,
    blend,
    contrast_ratio,
    describe,
    gradient,
    mix,
    parse,
    wcag_levels,
)


def _color_arg(text: str) -> Color:
    try:
        return parse(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="colorq",
        description="Parse, convert and contrast-check colours from the terminal.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    show = sub.add_parser("show", help="show a colour in every format")
    show.add_argument("color", type=_color_arg)
    show.add_argument("--json", action="store_true", help="emit JSON")

    conv = sub.add_parser("convert", help="convert a colour to one format")
    conv.add_argument("color", type=_color_arg)
    conv.add_argument("to", choices=["hex", "rgb", "hsl", "hsv"])

    con = sub.add_parser("contrast", help="WCAG contrast ratio between two colours")
    con.add_argument("foreground", type=_color_arg)
    con.add_argument("background", type=_color_arg)
    con.add_argument("--json", action="store_true", help="emit JSON")

    bl = sub.add_parser("blend", help="composite a foreground over a background")
    bl.add_argument("foreground", type=_color_arg)
    bl.add_argument("background", type=_color_arg)
    bl.add_argument("--alpha", type=float, default=None,
                    help="override foreground alpha (0-1)")

    mx = sub.add_parser("mix", help="mix two colours")
    mx.add_argument("first", type=_color_arg)
    mx.add_argument("second", type=_color_arg)
    mx.add_argument("--weight", type=float, default=0.5,
                    help="share of the first colour (0-1, default 0.5)")

    gr = sub.add_parser("gradient", help="print a gradient between two colours")
    gr.add_argument("start", type=_color_arg)
    gr.add_argument("end", type=_color_arg)
    gr.add_argument("--steps", type=int, default=5)

    bt = sub.add_parser("best-text", help="black or white text for a background")
    bt.add_argument("background", type=_color_arg)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "show":
            c: Color = args.color
            if args.json:
                h, s, l = c.hsl()
                print(json.dumps({
                    "hex": c.hex(), "rgb": [c.r, c.g, c.b], "alpha": c.a,
                    "hsl": [round(h, 1), round(s, 1), round(l, 1)],
                    "luminance": round(c.luminance(), 4),
                    "best_text": best_text_on(c).hex(),
                }, indent=2))
            else:
                print(describe(c))
        elif args.command == "convert":
            c = args.color
            print({
                "hex": c.hex, "rgb": c.rgb,
                "hsl": c.hsl_str, "hsv": c.hsv_str,
            }[args.to]())
        elif args.command == "contrast":
            ratio = contrast_ratio(args.foreground, args.background)
            levels = wcag_levels(ratio)
            if args.json:
                print(json.dumps({
                    "foreground": args.foreground.hex(),
                    "background": args.background.hex(),
                    "ratio": round(ratio, 2),
                    "wcag": levels,
                }, indent=2))
            else:
                print(f"{args.foreground.hex()} on {args.background.hex()}: "
                      f"{ratio:.2f}:1")
                for name, ok in levels.items():
                    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
        elif args.command == "blend":
            print(blend(args.foreground, args.background, args.alpha).hex())
        elif args.command == "mix":
            print(mix(args.first, args.second, args.weight).hex())
        elif args.command == "gradient":
            for c in gradient(args.start, args.end, args.steps):
                print(c.hex())
        elif args.command == "best-text":
            print(best_text_on(args.background).hex())
    except ValueError as exc:
        print(f"colorq: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
