import unittest

from colorq import Color, contrast_ratio, parse, relative_luminance
from colorq.cli import main
from colorq.core import best_text_on, blend, gradient, mix, wcag_levels


class ParseTests(unittest.TestCase):
    def test_hex6(self):
        self.assertEqual(parse("#3b82f6"), Color(59, 130, 246))

    def test_hex3_expands(self):
        self.assertEqual(parse("#f0a"), Color(255, 0, 170))

    def test_hex8_alpha(self):
        c = parse("#ff000080")
        self.assertEqual((c.r, c.g, c.b), (255, 0, 0))
        self.assertAlmostEqual(c.a, 128 / 255)

    def test_bare_hex6(self):
        self.assertEqual(parse("00ff00"), Color(0, 255, 0))

    def test_rgb_and_rgba(self):
        self.assertEqual(parse("rgb(10, 20, 30)"), Color(10, 20, 30))
        self.assertEqual(parse("rgba(10,20,30,0.5)"), Color(10, 20, 30, 0.5))

    def test_hsl(self):
        self.assertEqual(parse("hsl(0, 100%, 50%)"), Color(255, 0, 0))
        self.assertEqual(parse("hsl(120, 100%, 25%)"), Color(0, 128, 0))

    def test_hsl_wraps_hue(self):
        self.assertEqual(parse("hsl(480, 100%, 50%)"), Color(0, 255, 0))

    def test_named(self):
        self.assertEqual(parse("rebeccapurple"), Color(102, 51, 153))
        self.assertEqual(parse(" WHITE "), Color(255, 255, 255))

    def test_invalid(self):
        for bad in ["", "notacolour", "#12", "#12345", "rgb(1,2)",
                    "hsl(0, 200%, 50%)"]:
            with self.assertRaises(ValueError, msg=bad):
                parse(bad)

    def test_channel_range(self):
        with self.assertRaises(ValueError):
            parse("rgb(300, 0, 0)")


class ConvertTests(unittest.TestCase):
    def test_hex_round_trip(self):
        self.assertEqual(parse("#abcdef").hex(), "#abcdef")

    def test_hsl_of_red(self):
        h, s, l = Color(255, 0, 0).hsl()
        self.assertEqual((round(h), round(s), round(l)), (0, 100, 50))

    def test_hsv_of_blue(self):
        h, s, v = Color(0, 0, 255).hsv()
        self.assertEqual((round(h), round(s), round(v)), (240, 100, 100))

    def test_rgb_str_with_alpha(self):
        self.assertEqual(Color(1, 2, 3, 0.5).rgb(), "rgba(1, 2, 3, 0.5)")


class ContrastTests(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(
            contrast_ratio(Color(0, 0, 0), Color(255, 255, 255)), 21.0, places=6)

    def test_same_colour_is_1(self):
        self.assertAlmostEqual(
            contrast_ratio(parse("#777777"), parse("#777777")), 1.0)

    def test_order_does_not_matter(self):
        a, b = parse("#123456"), parse("#fedcba")
        self.assertAlmostEqual(contrast_ratio(a, b), contrast_ratio(b, a))

    def test_luminance_bounds(self):
        self.assertEqual(relative_luminance(Color(0, 0, 0)), 0.0)
        self.assertAlmostEqual(relative_luminance(Color(255, 255, 255)), 1.0)

    def test_known_grey_ratio(self):
        # #767676 on white is the classic lightest AA-passing grey (~4.54:1)
        ratio = contrast_ratio(parse("#767676"), parse("#ffffff"))
        self.assertAlmostEqual(ratio, 4.54, places=2)

    def test_wcag_levels(self):
        levels = wcag_levels(4.6)
        self.assertTrue(levels["AA normal text (>= 4.5)"])
        self.assertFalse(levels["AAA normal text (>= 7.0)"])

    def test_best_text(self):
        self.assertEqual(best_text_on(Color(255, 255, 255)), Color(0, 0, 0))
        self.assertEqual(best_text_on(Color(0, 0, 0)), Color(255, 255, 255))
        self.assertEqual(best_text_on(parse("#1e3a8a")), Color(255, 255, 255))


class BlendTests(unittest.TestCase):
    def test_blend_half(self):
        self.assertEqual(
            blend(Color(0, 0, 0, 0.5), Color(255, 255, 255)),
            Color(128, 128, 128))

    def test_blend_opaque_and_clear(self):
        bg = Color(10, 20, 30)
        self.assertEqual(blend(Color(200, 0, 0, 1.0), bg), Color(200, 0, 0))
        self.assertEqual(blend(Color(200, 0, 0, 0.0), bg), bg)

    def test_mix_endpoints(self):
        a, b = Color(255, 0, 0), Color(0, 0, 255)
        self.assertEqual(mix(a, b, 1.0), a)
        self.assertEqual(mix(a, b, 0.0), b)
        self.assertEqual(mix(a, b), Color(128, 0, 128))

    def test_gradient(self):
        steps = gradient(Color(0, 0, 0), Color(255, 255, 255), 3)
        self.assertEqual(steps, [Color(0, 0, 0), Color(128, 128, 128),
                                 Color(255, 255, 255)])

    def test_gradient_needs_two_steps(self):
        with self.assertRaises(ValueError):
            gradient(Color(0, 0, 0), Color(1, 1, 1), 1)


class CliTests(unittest.TestCase):
    def test_show_ok(self):
        self.assertEqual(main(["show", "#3b82f6"]), 0)

    def test_contrast_ok(self):
        self.assertEqual(main(["contrast", "#000", "#fff"]), 0)

    def test_gradient_ok(self):
        self.assertEqual(
            main(["gradient", "#000000", "#ffffff", "--steps", "3"]), 0)

    def test_bad_weight_returns_2(self):
        self.assertEqual(main(["mix", "#000", "#fff", "--weight", "2"]), 2)


if __name__ == "__main__":
    unittest.main()
