"""The six pages of the credits (staff00-05): white text on black, scrolled as one strip, so a line cut by a page edge goes on
at the top of the next page. Coordinates: middle of each line, as on the Japanese page.

Readings: the voice actors' usual romanisation; staff names have no published one except Tatsuya Ohashi and Satoshi Kuramochi
(MobyGames), so the others are the common readings (docs/status.md lists them)."""
from PIL import ImageDraw

from lettering import BOLD, line

WHITE = "ffffff"
CAST = [("Teo", "Kappei Yamaguchi"), ("Kanan", "Kahoru Sasajima"), ("Mana", "Megumi Toyoguchi"), ("Flora", "Satsuki Yukino"),
        ("Art", "Katsuyuki Konishi"), ("Aria", "Kumi Sakuma"), ("Elmo", "Kumi Senoo"), ("Pickle", "Hisayo Mochizuki"),
        ("Kakku", "Takayasu Usui"), ("Hibuu", "Takashi Nagasako"), ("February", "Yuki Matsuoka"), ("Cannon Monk", "Takashi Nagasako"),
        ("Mayor", "Naruhisa Tajitsu"), ("Announcer", "Kahoru Sasajima"), ("Hidemaro the Genie", "Katsuyuki Konishi")]
# page -> [(y, text)]; "- x -" = small heading between squares, "= x =" = big heading over a rule
PAGES = {
    0: [(238, "= Cast =")],
    1: [(246, "= Staff ="), (293, "- Planning -"), (326, "Tatsuya Ohashi"), (377, "- Character Design -"), (411, "Sp")],
    2: [(12, "- Scenario -"), (45, "Tatsuya Ohashi"), (95, "- Programming -"), (127, "Toshio Kurisawa"), (176, "- Design -"), (209, "Sp"),
        (231, "Satoshi Kuramochi"), (253, "Tatsuya Ohashi"), (302, "- Sound -"), (335, "Cube Co., Ltd."), (384, "- Sales & Publicity -"),
        (416, "Ichigo Kato"), (438, "Tomoko Izawa")],
    3: [(40, "- Special Thanks -"), (73, "Arts Vision Co., Ltd."), (95, "Wit Promotion Co., Ltd."), (117, "81 Produce Co., Ltd."),
        (139, "Office CHK Co., Ltd."), (161, "Theatre Company 21st Century Fox"), (183, "Ken Production Co., Ltd."),
        (205, "Sigma Seven Co., Ltd."), (227, "Production Baobab Co., Ltd."), (249, "Digital Hearts Co., Ltd."), (298, "- Debugging -"),
        (330, "TAKUYO Debug Team"), (424, "= Original Staff =")],
    4: [(23, "- Programming -"), (54, "Tomoya Sugigami"), (103, "- Special Thanks -"), (136, "HOO"), (158, "Yoshiaki Ito"), (181, "denbe_aki"),
        (228, "- Debugging -"), (260, "Shintaro Ono"), (282, "Hayato Yunoki"), (304, "Hideo Ono"), (326, "Natsuki Watanabe"),
        (348, "Yuji Oikawa"), (370, "Akira Onuki")],
    5: [(24, "- Producer -"), (57, "Tatsuya Ohashi"), (138, "- Executive Producer -"), (171, "Shigehiro Taguchi"),
        (332, "- Production & Copyright -"), (365, "TAKUYO CO., LTD.")],
}
CAST_AT = {0: 292, 1: 292 - 448}  # middle of the first cast line on the page
RULE = {0: 251, 1: 259, 3: 437}
KEEP = {0: (75, 100, 405, 150), 5: (160, 390, 320, 430)}  # the winged title plate, the TAKUYO logo


def page(n):
    def draw(im):
        kept = n in KEEP and im.crop(KEEP[n])
        im.paste((0, 0, 0, 255), (0, 0, *im.size))
        if kept:
            im.paste(kept, KEEP[n][:2])
        d = ImageDraw.Draw(im)
        if n in RULE:
            d.rectangle((40, RULE[n], 439, RULE[n] + 1), fill=(255, 255, 255, 255))
        if n == 0:
            d.rectangle((149, 117, 331, 139), fill=im.getpixel((240, 116)))
            line(im, "Plus Plum 2 again", (149, 117, 331, 140), 18, "3e5198", BOLD)
        for y, text in PAGES[n]:
            mark, text = (text[0], text[2:-2]) if text[0] in "-=" else ("", text)
            row(im, text, (40, 440), y)
            if mark == "-":
                half = width(text) / 2 + 22
                for x in (240 - half, 240 + half):
                    d.rectangle((round(x) - 3, y - 2, round(x) + 2, y + 3), fill=(255, 255, 255, 255))
        for i, (who, voice) in enumerate(CAST if n in CAST_AT else ()):
            y = CAST_AT[n] + 22 * i
            if -10 < y < im.height + 10:
                row(im, who, (40, 218), y, "r")
                row(im, ":", (230, 250), y)
                row(im, voice, (262, 470), y, "l")
        return im
    return draw


def width(text):
    from cells import SS, font
    return font(BOLD, 17 * SS).getlength(text) / SS


def row(im, text, across, y, align="c"):
    """A line around y, which may hang over the edge of the page."""
    from PIL import Image
    strip = Image.new("RGBA", (im.width, 24))
    line(strip, text, (across[0], 0, across[1], 24), 17, WHITE, BOLD, align)
    im.alpha_composite(strip.crop((0, max(12 - y, 0), im.width, min(24, im.height - y + 12))), (0, max(y - 12, 0)))


CREDITS = {f"staff{n:02}": page(n) for n in range(6)}
