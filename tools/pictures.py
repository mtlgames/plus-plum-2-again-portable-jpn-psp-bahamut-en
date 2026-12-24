"""The lettering drawn into single pictures: headings, round calls, name lists, how-to and score boards.

One function per picture (or per pair of halves); each gets the Japanese picture and returns the English one. Coordinates are
pixels of that picture. The credits are in credits.py."""
from PIL import Image, ImageDraw

from lettering import BOLD, EXTRA, LILITA, Style, heading, line, rgb, sign

PICTURES, PAIRS = {}, {}

GOLD = Style("fff91a", "fb980b", "825611", "c37213", (7, 3))
PINK = Style("fa9b99", "c95c5e", "863638", "92393a", (7, 3))
BLUE = Style("b8dcfb", "8a9af7", "2c396c", "3c4b86", (7, 3))
PAPER, PINK_EDGE, GOLD_EDGE = "fde6d6", "89393b", "8a5910"


def picture(*names):
    def add(draw):
        for name in names:
            (PAIRS if isinstance(name, tuple) else PICTURES)[name] = draw
        return draw
    return add


def clear(im, box, colour=(0, 0, 0, 0)):
    im.paste(colour, box)


def smear(im, box, column):
    """Fill box with what stands in `column`, row by row."""
    im.paste(im.crop((column, box[1], column + 1, box[3])).resize((box[2] - box[0], box[3] - box[1]), Image.NEAREST), box[:2])


def mirror(im, box, start, wide=60):
    """Fill box with the `wide` px from `start` on of the same rows, flipped back and forth: for paper and walls."""
    width = box[2] - box[0]
    piece = im.crop((start, box[1], start + min(width, wide), box[3]))
    x = box[0]
    while x < box[2]:
        im.paste(piece.crop((0, 0, min(piece.width, box[2] - x), piece.height)), (x, box[1]))
        x += piece.width
        piece = piece.transpose(Image.FLIP_LEFT_RIGHT)


# --- headings on the green paper ---------------------------------------------------------------------------------------

def paper_heading(text, old_box, box):
    def draw(im):
        mirror(im, old_box, 62)
        return heading(im, text, box, GOLD)
    return draw


picture(("charaselectbg00", "charaselectbg01"))(paper_heading("Character Select", (138, 0, 345, 59), (134, 4, 346, 57)))
picture(("charaselectstory00", "charaselectstory01"))(paper_heading("Character Select", (138, 0, 345, 59), (134, 4, 346, 57)))
picture(("ScoreBg00", "ScoreBg01"))(paper_heading("High Scores", (145, 0, 345, 50), (150, 3, 340, 48)))


@picture(("OptionBg00", "OptionBg01"))
def option_bg(im):
    paper_heading("Options", (154, 0, 322, 48), (170, 3, 312, 47))(im)
    for y in (80, 104):  # small and large at the ends of the volume bars
        for x, plus in ((202, False), (412, True)):
            d = ImageDraw.Draw(im)  # frame too: the kanji touch it, so clearing only the inside leaves bits of them
            d.rectangle((x, y, x + 17, y + 17), fill=(253, 246, 226, 255), outline=(211, 84, 17, 255))
            d.rectangle((x + 4, y + 8, x + 13, y + 9), fill=(211, 84, 17, 255))
            if plus:
                d.rectangle((x + 8, y + 4, x + 9, y + 13), fill=(211, 84, 17, 255))
    return im


# --- headings on an oval board -----------------------------------------------------------------------------------------

def board(text, box, style, oval, edge, window, floor=None, inset=0):
    """Only the columns of `window` are new. floor: from this row down the picture has paper behind the board, `inset` px in."""
    def draw(im):
        new = sign(im.size, text, box, style, oval, PAPER, edge, "fff4ea")
        x0, x1 = window
        clear(im, (x0, 0, x1, floor or im.height))
        if floor:
            clear(im, (x0 + inset, floor, x1 - inset, box[3] + 9), (*rgb(PAPER), 255))
        im.alpha_composite(new.crop((x0, 0, x1, im.height)), (x0, 0))
        return im
    return draw


picture("sel_pause")(board("Pause", (74, 4, 182, 73), PINK, (21, 17, 235, 66), PINK_EDGE, (62, 194), 46))
picture("sel_continue")(board("Continue?", (52, 5, 204, 74), GOLD, (21, 17, 235, 66), GOLD_EDGE, (40, 216), 58))
picture("gameover")(board("Game Over", (28, 5, 222, 80), PINK, (3, 18, 252, 71), PINK_EDGE, (0, 256)))


@picture(("handi01", "handi02"))
def handicap_heading(im):
    clear(im, (92, 0, 250, 58))
    clear(im, (125, 58, 217, 80))  # nothing between the two posts
    new = sign(im.size, "Handicap Select", (100, 4, 236, 72), GOLD, (62, 13, 280, 68), PAPER, GOLD_EDGE, "fff4ea")
    im.alpha_composite(new.crop((92, 0, 250, im.height)), (92, 0))
    return im


@picture("bonus")
def bonus(im):
    board("Clear Bonus", (34, 18, 184, 78), GOLD, (2, 25, 216, 72), GOLD_EDGE, (26, 192), 66, 24)(im)
    smear(im, (33, 95, 154, 189), 160)
    for y, text in ((97, "Time Bonus"), (133, "Chain Bonus"), (170, "Stone Bonus")):
        d = ImageDraw.Draw(im)
        d.rectangle((33, y, 132, y + 15), fill=rgb("e1750f"))
        d.rectangle((34, y + 1, 131, y + 14), fill=rgb("ff8f14"))
        line(im, text, (36, y, 130, y + 15), 13, "fffaf2")
    return im


# --- round calls -------------------------------------------------------------------------------------------------------

def call(*parts):
    """Free lettering on nothing. parts: (text, box, style)"""
    def draw(im):
        im = Image.new("RGBA", im.size)
        for text, box, style in parts:
            heading(im, text, box, style)
        return im
    return draw


picture("gamestart")(call(("All Set!?", (4, 3, 210, 82), PINK), ("Ready~", (40, 88, 172, 164), GOLD), ("Fight!!", (38, 171, 182, 247), BLUE)))
picture("gamestart1")(call(("All Set!?", (3, 2, 166, 62), PINK)))
picture("gamestart2")(call(("Ready~", (28, 2, 140, 62), GOLD)))
picture("gamestart3")(call(("Fight!!", (24, 2, 146, 62), BLUE)))
WIN = Style("fff91a", "fd990b", "825611", "ff8f0f", (11, 4), 2.2)
LOSE = Style("f98f8e", "bf5759", "7d3434", "a0494c", (11, 4), 2.2)
picture("Win")(call(("WIN!", (3, 3, 225, 154), WIN)))
picture("WinLose")(call(("WIN!", (3, 3, 197, 124), WIN), ("LOSE", (3, 131, 197, 252), LOSE)))
picture("WinLose00")(call(("WIN!", (2, 2, 182, 126), WIN)))
picture("WinLose01")(call(("LOSE", (2, 2, 182, 126), LOSE)))


@picture("combo")
def combo(im):
    im = Image.new("RGBA", im.size)
    for i in range(9):
        y = round(i * 128 / 9)
        line(im, f"+{i + 1}", (0, y, 21, y + 13), 14, "dfe6fd", LILITA, rim=(1, "3b3b44"))
        line(im, "Attack", (21, y, 63, y + 13), 12, "fdb80c", LILITA, rim=(1, "855c14"), lean=0.25)
    return im


# --- character select --------------------------------------------------------------------------------------------------

def names(*texts, width=74):  # up to the right edge of the plate under them; Oniku-chan's name starts further right
    def draw(im):
        im = Image.new("RGBA", im.size)
        for i, text in enumerate(texts):
            line(im, text, (0, 20 * i, width, 20 * i + 19), 16, "cafb79", LILITA, "l", rim=(2, "72a045"), lean=0.12)
        return im
    return draw


picture("charaname01")(names("Teo", "Kanan", "Mana", "Flora", "Art", "Aria"))
picture("charaname02")(names("Elmo", "Pickle", "Cannon Monk", "Mayor", "Tonkotsu", "February"))
picture("charaname03")(names("Oniku-chan", width=66))


def moves(*texts):
    def draw(im):
        im = Image.new("RGBA", im.size)
        for i, text in enumerate(texts):
            for k, part in enumerate(text.split("\n")):
                line(im, part, (0, 26 * i + 12 * k, 118, 26 * i + 12 * k + 14), 10.5, "ffffff", EXTRA, "l", rim=(1.2, "70801c"), squeeze=0.66)
        return im
    return draw


picture("charaselect01")(moves(
    "Drops a row of Weights\non the opponent's field", "Adds a row of Color Stones\nto the bottom of their field",
    "Turns their most common\nColor Stone to its pair color", "Drops Color Stones on their\nfield in the shape of a cross"))
picture("charaselect02")(moves(
    "Turns their least common\nColor Stone into Weights", "Clears the most common\nColor Stone from your field",
    "Makes your target lighter", "Swaps your target with\nyour opponent's", "Drops your top row onto\nyour opponent's field",
    "Makes their target heavier", "(1) Blocks Special Moves\n(2) Hits with a super attack",
    "Turns every stone on their\nfield into Ice Stones", "Drops a column of\nMeatballs on their field"))


@picture("charaselectparts")
def types(im):
    for i, text in enumerate(("Attack", "Defense", "Change", "Balance", "Special")):
        x, ground = 48 * i, []
        for y in range(56, 71):  # the ground: per row the most saturated colour, the letters being near white
            row = [im.getpixel((x + dx, y)) for dx in range(3, 45)]
            ground.append(max(row, key=lambda c: (c[3], max(c[:3]) - min(c[:3]))))
        for y, colour in enumerate(ground, 56):
            clear(im, (x + 2, y, x + 46, y + 1), colour)
        line(im, text, (x + 2, 56, x + 46, 70), 12, "ffffff", squeeze=0.75)
    return im


# --- wireless versus ---------------------------------------------------------------------------------------------------

NET_NAMES = [("Teo", 60), ("Kanan", 66), ("Mana", 60), ("Flora", 74), ("Art", 66), ("Aria", 66), ("Elmo", 66), ("Pickle", 66), ("Tonkotsu", 76),
             ("February", 80), ("Cannon Monk", 86), ("Mayor", 60), ("Oniku-chan", 84)]


RED_FROM = {"Mana": 54, "Elmo": 47, "Pickle": 47, "Tonkotsu": 50, "February": 47}  # where the Japanese starts, clear of the portrait


def net_names(ink, test, flip=False):
    def draw(im):
        for i, (text, right) in enumerate(NET_NAMES):
            y, left = 18 * i, 9
            clean = left - 1
            if flip:  # portraits on the left, the ragged edge on the right
                left, right = 124 - right, 115
                clean = min(left, RED_FROM.get(text, 44))
            for py in range(y + 1, y + 17):
                for px in range(clean, right + 2):
                    if test(im.getpixel((px, py))):
                        im.putpixel((px, py), (255, 255, 255, 255))
            line(im, text, (left, y + 1, right, y + 16), 14, ink, BOLD)
        return im
    return draw


picture("net_chara1")(net_names("6372cc", lambda c: c[2] > c[0] + 6 and c[2] > 180 and abs(c[0] - c[1]) < 32))
picture("net_chara2")(net_names("d3544d", lambda c: c[0] > 200 and c[0] > c[1] + 6 and abs(c[1] - c[2]) < 14, True))


@picture("net_select")
def net_select(im):
    brown = im.getpixel((20, 145))
    for y, text in ((137, "Number of Matches"), (191, "Weight Difference to Win")):
        clear(im, (30, y, 220, y + 15), brown)
        line(im, text, (30, y, 220, y + 14), 14, "fff8f0")
        middle, half = 125, {137: 78, 191: 98}[y]
        for x in (middle - half - 6, middle + half):
            clear(im, (x, y + 4, x + 6, y + 10), (255, 248, 240, 255))
    clear(im, (0, 238, 170, 250))
    line(im, "Character Select", (0, 238, 84, 250), 11, "ffffff", BOLD, rim=(1, "8c6355"))
    line(im, "Game Settings", (85, 238, 169, 250), 11, "ffffff", BOLD, rim=(1, "8c6355"))
    return im


# --- boxes, how to play, scores ----------------------------------------------------------------------------------------

@picture("warning01", "warning02")
def yes_no(im):
    for x0, x1, at, text in ((40, 82, 56, "Yes"), (124, 178, 146, "No")):  # at: No further right, or the row looks off centre
        im.paste(im.crop((x0, 70, x1, 82)), (x0, 84))
        line(im, "=", (at - 14, 84, at, 96), 13, "926034", BOLD, "l")
        line(im, text, (at, 84, x1, 96), 13, "926034", BOLD, "l")
    return im


@picture("Option02")
def go_back(im):
    smear(im, (19, 2, 173, 22), 18)
    return line(im, "Press START to return", (19, 3, 173, 20), 14, "fff6e0", drop=(1, 1, "a44002"))


HANDICAPS = [("First-Timer", Style("e0fdff", "8fb0f4", "3a4f9f", "3a4f9f", (0, 0), 1)), ("Beginner", None), ("Normal", None), ("Skilled", None),
             ("Expert", Style("f98f8e", "d0585a", "9b2225", "9b2225", (0, 0), 1))]
YELLOW = Style("fffd18", "fda307", "b36a10", "b36a10", (0, 0), 1)


@picture("handi00")
def handicaps(im):
    for i, (text, style) in enumerate(HANDICAPS):
        for y, h, half in ((16 * i, 14, 28), (80 + 24 * i, 21, 38)):
            smear(im, (5, y, 87, min(y + h + 3, 200)), 3)
            y += 1
            wide = min(half, len(text) * half / 8)
            heading(im, text, (46 - wide, y + 1, 46 + wide, y + h - 1), style or YELLOW, 0.08)
    return im


@picture("operate_00")
def chapters(im):
    icon = im.crop((98, 180, 108, 194))
    clear(im, (0, 20, 176, 180))
    for i, text in enumerate(("Moving Stones", "Changing Colors", "Clearing Stones", "Chains", "Ice Stones", "Special Moves", "Target Stones",
                              "Winning and Losing")):
        line(im, text, (0, 20 * (i + 1), 176, 20 * (i + 1) + 19), 17, "804815", EXTRA, "l", rim=(1.6, "f3ecc7"))
    mirror(im, (34, 181, 151, 193), 2, 32)
    im.paste(icon, (98, 180))
    line(im, "To finish:", (2, 181, 97, 193), 12,"9a5a30", BOLD, "r")
    line(im, "button", (110, 181, 150, 193), 12, "9a5a30", BOLD, "l")
    return im


@picture(("operatebg_00", "operatebg_01"))
def footer(im):
    mirror(im, (6, 223, 62, 242), 130)
    line(im, "Step", (8, 222, 60, 241), 15, "9a5a30", BOLD, "l")
    mirror(im, (98, 249, 199, 261), 30)
    mirror(im, (214, 249, 254, 261), 30)
    # from 101: the last step lays the line of operate_00 over 99-198
    line(im, "For the next step:", (101, 248, 197, 261), 12, "9a5a30", BOLD, "r")
    line(im, "button", (216, 248, 254, 261), 12, "9a5a30", BOLD, "l")
    return im


def heads(*texts):
    def draw(im):
        ground = im.getpixel((14, 1))
        for i, text in enumerate(texts):
            x = 30 * i
            for py in range(20):
                for px in range(x, x + 30):
                    c = im.getpixel((px, py))
                    if c[3] > 200 and 2 < py < 17 and 1 < px - x < 28:
                        im.putpixel((px, py), ground)
            line(im, text, (x + 2, 2, x + 28, 17), 11, "ffffff", squeeze=0.6)
        return im
    return draw


picture("ScoreParts00")(heads("Rank", "Score", "Name", "Chain"))
picture("ScoreParts01")(heads("Rank", "Score", "Name", "Wins"))


def ribbon(text, edge, shade):
    def draw(im):
        clear(im, (46, 0, 156, 13))
        smear(im, (46, 13, 156, 24), 45)
        return line(im, text, (40, 1, 160, 21), 17, "ffffff", LILITA, rim=(1.6, edge), drop=(1.5, 2.5, shade), lean=0.1)
    return draw


picture("ScoreParts02")(ribbon("Tournament Mode", "7e8fe0", "353b66"))
picture("ScoreParts03")(ribbon("Survival Battle", "e8705a", "7b2819"))
