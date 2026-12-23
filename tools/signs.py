"""The signs painted into the background art: shop signs, lanterns, a hat, the seats board, the danger tags.

Each sign: take the Japanese strokes out with a rank filter (light boards keep the light colour of the neighbourhood, dark ones
the dark), then lay the English on it with the slope of the board."""
from PIL import Image, ImageDraw, ImageFilter

from lettering import BOLD, line, rgb

FINE = 4


def sign(im, old, text, box, size, ink, slope=0.0, turn=False, dark=False, window=None):
    """old: polygon around the Japanese; box: where the text goes at its left end; slope: px down per px right;
    turn: text runs downwards; window: polygons that show the board where something stands before it."""
    mask = Image.new("L", im.size)
    for shape in window or [old]:
        ImageDraw.Draw(mask).polygon(shape, fill=255)
    paper = im.convert("RGB").filter(ImageFilter.RankFilter(5, 5 if dark else 20))
    im.paste(paper.filter(ImageFilter.GaussianBlur(1)), (0, 0), mask)
    x0, y0, x1, y1 = box
    w, h = (y1 - y0, x1 - x0) if turn else (x1 - x0, y1 - y0)
    word = Image.new("RGBA", (w * FINE, h * FINE), (*rgb(ink), 0))
    line(word, text, (0, 0, *word.size), size * FINE, ink, BOLD, squeeze=0.6)
    if turn:
        word = word.transpose(Image.ROTATE_270)
    page = Image.new("RGBA", (im.width * FINE, im.height * FINE), (*rgb(ink), 0))
    page.paste(word, (x0 * FINE, y0 * FINE))
    page = page.transform(page.size, Image.AFFINE, (1, 0, 0, -slope, 1, slope * x0 * FINE), Image.BICUBIC).resize(im.size, Image.BOX)
    if window:
        page.putalpha(Image.composite(page.getchannel("A"), Image.new("L", im.size), mask))
    im.alpha_composite(page)
    return im


def fair(dx, dy, down, red, brown, white):
    """The festival street, in colour (opening) and in sepia (wireless lobby), the second one moved by dx, dy (lanterns: down)."""
    def at(*points):
        return [(x + dx, y + dy) for x, y in points]

    def draw(im):
        for text, x, y in (("SUMMER", 29, 32 + down), ("FEST", 55, 29 + down)):
            sign(im, at((x, y), (x + 13, y), (x + 13, y + 23), (x, y + 23)), text, (x + dx, y + dy - 1, x + dx + 13, y + dy + 24), 9, red,
                 turn=True)
        sign(im, at((39, 85), (77, 90), (77, 103), (39, 100)), "GIFTS", (39 + dx, 85 + dy, 78 + dx, 100 + dy), 14, brown, 0.09)
        return sign(im, at((13, 126), (26, 126), (28, 139), (13, 139)), "BOSS", (12 + dx, 126 + dy, 28 + dx, 139 + dy), 8, white, 0.05,
                    dark=True)
    return draw


def awning(im):
    return sign(im, [(15, 148), (94, 148), (94, 166), (15, 166)], "SOUVENIRS", (17, 149, 93, 165), 15, "d8a0c8", dark=True)


def seats(im):
    left = [(157, 243), (169, 243), (170, 271), (157, 271)]
    right = [(226, 243), (239, 243), (239, 271), (207, 271), (207, 263)]
    return sign(im, None, "SEATS", (155, 242, 240, 271), 28, "e6dcdc", dark=True, window=[left, right])


def danger(ink):
    def draw(im):
        return sign(im, [(22, 64), (37, 56), (34, 77), (20, 82)], "!", (20, 59, 38, 82), 21, ink)
    return draw


SIGNS = {"opcg_01_00": fair(0, 0, 0, "b03038", "3a2020", "e8dcc0"), "MatchingBg00": fair(-3, -3, 4, "a05010", "4a2808", "d8b070"),
         "edcg_d1": seats, "bgcg_32": danger("7a3038"), "bgcg_42": danger("401818")}
SIGN_PAIRS = {("bgcg_16", "bgcg_17"): awning}
