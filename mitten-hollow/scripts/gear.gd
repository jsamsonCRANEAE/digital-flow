class_name Gear
extends RefCounted
## The seven cameras, their lenses, and the films. Only numbers and sums live here; docs/cameras.md says where each number comes from, which ones
## are worked out from others, and which are how somebody here reads the pictures.

## Real names of cameras and films belong to the companies that make them. They are fine on your own sofa. Before strangers get the game, set this
## to false (or ask those companies): then everything goes by the second name, and nothing else changes.
const REAL_NAMES := true

## What each one is:
##   name, plain: what it is called with and without REAL_NAMES          year, made: first year, and the years it was made
##   lens, plens: the lens, with and without the real name                mm: focal length     f: widest and smallest opening
##   stops: what the ring clicks to                                       glass: elements, groups (0: nobody agrees, or not written down)
##   blades: of the diaphragm                                             near: closest focus in metres       film: width and height of the picture on film, mm
##   size: of the body without the lens, mm                               shut: fastest and slowest speed the dial has
##   finder: what you look at (frame: a plain window, patch: bright lines and a second picture to lay over the first, split: a picture cut in two
##           that has to meet, waist: ground glass seen from above, left and right swapped, prism: a split picture low in a square)
## and then how the lens draws:
##   dark: how many stops the corners lose to the barrel wide open, on top of what every lens loses      bend: per cent of distortion at the corner, minus is a barrel
##   soft: how far the corners are from sharp, in parts of a thousand of the width      glow: light that spills wide open      rim: how bright the edge of a blurred light is
##   fringe: red and blue apart at the corner, parts of a thousand of the width
const CAMERAS := {
	"insta": {"name": "Kodak Instamatic 100", "plain": "Pocket Hundred", "year": 1963, "made": "from 1963", "lens": "43 mm f/11 meniscus", "plens": "43 mm f/11 meniscus", "mm": 43.0, "f": [11.0, 11.0], "stops": [11.0], "glass": [1, 1], "blades": 0, "near": 1.2, "fixed": 6.7, "film": Vector2(26.5, 26.5), "size": Vector3(106, 63, 53), "shut": [90.0, 90.0], "finder": "frame",
		"dark": 0.5, "bend": -2.0, "soft": 2.6, "glow": 0.10, "rim": 0.0, "fringe": 1.0, "say": "One lens, one speed, no worries."},
	"leica": {"name": "Leica M4", "plain": "Wetzlar Four", "year": 1967, "made": "1967 to 1975", "lens": "Summicron 50 mm f/2", "plens": "50 mm f/2", "mm": 50.0, "f": [2.0, 16.0], "stops": [2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0], "glass": [7, 6], "blades": 10, "near": 1.0, "film": Vector2(36, 24), "size": Vector3(138, 77, 33.5), "shut": [1000.0, 1.0], "finder": "patch",
		"dark": 1.3, "bend": -0.4, "soft": 0.5, "glow": 0.10, "rim": 0.25, "fringe": 0.25, "say": "You see more than the picture: what is about to walk into it."},
	"canon": {"name": "Canon AE-1", "plain": "Ota Automatic", "year": 1976, "made": "1976 to 1984", "lens": "FD 50 mm f/1.4 S.S.C.", "plens": "50 mm f/1.4", "mm": 50.0, "f": [1.4, 16.0], "stops": [1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0], "glass": [7, 6], "blades": 8, "near": 0.45, "film": Vector2(36, 24), "size": Vector3(141, 87, 48), "shut": [1000.0, 0.5], "finder": "split",
		"dark": 1.9, "bend": -1.6, "soft": 0.9, "glow": 0.22, "rim": 0.35, "fringe": 0.35, "say": "It works out the light, so you can watch the world."},
	"nikon": {"name": "Nikon F", "plain": "Tokyo Reporter", "year": 1959, "made": "from 1959", "lens": "Nikkor-P 105 mm f/2.5", "plens": "105 mm f/2.5", "mm": 105.0, "f": [2.5, 22.0], "stops": [2.5, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0], "glass": [5, 3], "blades": 6, "near": 1.2, "film": Vector2(36, 24), "size": Vector3(147, 98, 58), "shut": [1000.0, 1.0], "finder": "split",
		"dark": 0.8, "bend": 0.3, "soft": 0.4, "glow": 0.08, "rim": 0.0, "fringe": 0.2, "say": "Two steps back, and faces look like themselves."},
	"hassel": {"name": "Hasselblad 500C/M", "plain": "Goteborg Square", "year": 1970, "made": "from 1970", "lens": "Planar 80 mm f/2.8", "plens": "80 mm f/2.8", "mm": 80.0, "f": [2.8, 22.0], "stops": [2.8, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0], "glass": [7, 5], "blades": 5, "near": 0.9, "film": Vector2(56, 56), "size": Vector3(106, 103, 88), "shut": [500.0, 1.0], "finder": "waist",
		"dark": 1.0, "bend": -0.6, "soft": 0.25, "glow": 0.05, "rim": 0.20, "fringe": 0.15, "say": "Look down into it. Left is right and right is left."},
	"sx70": {"name": "Polaroid SX-70", "plain": "Folding Instant", "year": 1972, "made": "1972 to 1981", "lens": "116 mm f/8", "plens": "116 mm f/8", "mm": 116.0, "f": [8.0, 96.0], "stops": [8.0], "glass": [4, 0], "blades": 0, "near": 0.26, "film": Vector2(79, 77), "size": Vector3(103, 30, 180), "shut": [175.0, 0.07], "finder": "prism", "only": "sx70",
		"dark": 0.5, "bend": -0.3, "soft": 0.8, "glow": 0.12, "rim": 0.15, "fringe": 0.3, "say": "The picture comes out of the front and wakes up in your hand."},
	"holga": {"name": "Holga 120N", "plain": "Plastic Wonder", "year": 2003, "made": "from about 2003", "lens": "60 mm f/8, plastic", "plens": "60 mm f/8, plastic", "mm": 60.0, "f": [13.0, 20.0], "stops": [13.0, 20.0], "glass": [1, 1], "blades": 0, "near": 1.0, "film": Vector2(56, 56), "size": Vector3(140, 102, 75), "shut": [100.0, 100.0], "finder": "frame",
		"dark": 3.0, "bend": -4.5, "soft": 15.0, "glow": 0.55, "rim": 0.0, "fringe": 7.0, "say": "It gets everything wrong, and people love it for that."}}
const ORDER := ["insta", "canon", "nikon", "leica", "holga", "hassel", "sx70"]

## What each film is:
##   iso, light: what it is balanced for, in Kelvin       kind: neg, slide, bw, instant        shots
##   rms: how grainy, measured the way the makers do it: density times 1000 through a hole of 48 thousandths of a millimetre
## and then how it draws, all of it on a scale of stops above and below a grey card:
##   ev: how much more light it likes than a slide film, in stops: what is on a negative can be held back in the print, what is missing cannot be put there
##   steep: contrast       toe, top: how softly it lets go of the shadows and of the light       lift: the darkest it gets      paper: the brightest
##   cast: red, green and blue in the shadows, then in the light, in stops        sat: colour      red, green, blue: how much more (or less) of each
##   halo: how much bright light comes back through the film, its colour, how far it reaches in mm
const FILMS := {
	"gold": {"name": "Kodak Gold 200", "plain": "Sunday 200", "box": "f2c230", "iso": 200, "light": 5500, "kind": "neg", "shots": 36, "rms": 11.5, "ev": 0.25, "steep": 1.28, "toe": 0.7, "top": 1.0, "lift": 0.012, "paper": Color(0.97, 0.95, 0.90), "cast": [0.10, 0.0, -0.16, 0.16, 0.04, -0.22], "sat": 1.10, "hue": [1.08, 1.00, 0.94], "halo": [0.03, Color(1.0, 0.45, 0.2), 0.25], "price": 0, "say": "Everyday sunshine. A little golden, a little grainy."},
	"portra": {"name": "Kodak Portra 400", "plain": "Portrait 400", "box": "c98fc0", "iso": 400, "light": 5500, "kind": "neg", "shots": 36, "rms": 9.5, "ev": 0.5, "steep": 1.14, "toe": 0.9, "top": 1.2, "lift": 0.018, "paper": Color(0.97, 0.96, 0.93), "cast": [0.02, 0.0, 0.02, 0.08, 0.02, -0.07], "sat": 0.92, "hue": [1.04, 0.94, 0.94], "halo": [0.02, Color(1.0, 0.5, 0.3), 0.2], "price": 12, "say": "Kind to faces. Soft colours, and it forgives the light."},
	"ektar": {"name": "Kodak Ektar 100", "plain": "Vivid 100", "box": "e0603a", "iso": 100, "light": 5500, "kind": "neg", "shots": 36, "rms": 6.0, "ev": 0.15, "steep": 1.36, "toe": 0.6, "top": 0.9, "lift": 0.008, "paper": Color(0.97, 0.97, 0.96), "cast": [0.0, 0.0, 0.08, 0.02, 0.0, 0.0], "sat": 1.28, "hue": [1.14, 1.02, 1.08], "halo": [0.02, Color(1.0, 0.5, 0.3), 0.2], "price": 12, "say": "Hardly any grain, and colours that jump."},
	"kchrome": {"name": "Kodachrome 64", "plain": "Postcard 64", "box": "d99a2f", "iso": 64, "light": 5500, "kind": "slide", "shots": 36, "rms": 10.0, "ev": -0.1, "steep": 1.48, "toe": 0.55, "top": 0.75, "lift": 0.002, "paper": Color(0.98, 0.97, 0.94), "cast": [0.02, -0.03, 0.05, 0.08, 0.02, -0.05], "sat": 1.12, "hue": [1.22, 0.92, 0.98], "halo": [0.01, Color(1.0, 0.4, 0.2), 0.15], "price": 20, "say": "Deep reds and real blacks. Nobody makes it any more, except in here."},
	"velvia": {"name": "Fujichrome Velvia 50", "plain": "Mountain 50", "box": "3f9a5a", "iso": 50, "light": 5500, "kind": "slide", "shots": 36, "rms": 9.0, "ev": -0.25, "steep": 1.60, "toe": 0.5, "top": 0.65, "lift": 0.001, "paper": Color(0.97, 0.98, 0.98), "cast": [0.03, -0.02, 0.10, 0.02, -0.02, 0.04], "sat": 1.48, "hue": [1.06, 1.14, 1.12], "halo": [0.01, Color(1.0, 0.4, 0.3), 0.15], "price": 20, "say": "For mountains, pines and evening skies. Not for noses."},
	"trix": {"name": "Kodak Tri-X 400", "plain": "Reporter 400", "box": "55555f", "iso": 400, "light": 5500, "kind": "bw", "shots": 36, "rms": 17.0, "ev": 0.15, "steep": 1.62, "toe": 0.6, "top": 0.8, "lift": 0.006, "paper": Color(0.96, 0.955, 0.94), "cast": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0], "sat": 0.0, "hue": [0.30, 0.42, 0.28], "halo": [0.04, Color(1, 1, 1), 0.2], "price": 12, "say": "Black, white, and everything that matters."},
	"cine": {"name": "CineStill 800T", "plain": "Night Movie 800", "box": "3a5fa8", "iso": 800, "light": 3200, "kind": "neg", "shots": 36, "rms": 13.5, "ev": 0.3, "steep": 1.24, "toe": 0.8, "top": 1.3, "lift": 0.014, "paper": Color(0.95, 0.97, 0.98), "cast": [-0.22, 0.02, 0.24, -0.20, 0.0, 0.30], "sat": 1.04, "hue": [1.06, 1.0, 1.06], "halo": [1.5, Color(1.0, 0.13, 0.04), 0.95], "price": 16, "say": "For lamps after dark. Every light gets a red glow."},
	"sx70": {"name": "Polaroid SX-70 film", "plain": "Instant square", "box": "e8e2d2", "iso": 150, "light": 5500, "kind": "instant", "shots": 10, "rms": 5.0, "ev": 0.25, "steep": 1.16, "toe": 1.3, "top": 0.9, "lift": 0.045, "paper": Color(0.93, 0.92, 0.86), "cast": [-0.10, 0.06, 0.06, 0.14, 0.05, -0.18], "sat": 0.82, "hue": [1.02, 0.98, 0.90], "halo": [0.05, Color(1.0, 0.7, 0.5), 0.5], "price": 0, "only": "sx70", "say": "Ten to a pack. Soft, a bit dreamy, and done in a few minutes."}}
const ROLLS := ["gold", "portra", "ektar", "kchrome", "velvia", "trix", "cine"]

static func named(q: Dictionary) -> String: return q.name if REAL_NAMES else q.plain
static func lens_of(q: Dictionary) -> String: return q.lens if REAL_NAMES else q.plens

# ---------------------------------------------------------------- sums. Lengths in metres unless they say mm
## How much of the world fits into the picture, upright, in degrees: nothing but the focal length and the size of the film.
static func fov(c: Dictionary, s := INF) -> float:
	var v: float = c.mm; if s < INF: v = v / (1.0 - c.mm / (s * 1000.0))      # close up the lens stands further from the film, so less fits in
	return rad_to_deg(2.0 * atan((c.film as Vector2).y * 0.5 / v))
## How large a point at distance z becomes on film, in mm, with the lens focused on s. Less than nothing: it is in front of what is sharp.
static func blur(c: Dictionary, n: float, s: float, z: float) -> float:
	var f: float = c.mm / 1000.0; return (z - s) / z * f * f / (n * (s - f)) * 1000.0
## The nearest and the furthest that still looks sharp on a print held in the hand: a point may be one 1500th of the picture's diagonal.
static func sharp(c: Dictionary, n: float, s: float) -> Vector2:
	var f: float = c.mm / 1000.0; var k: float = (c.film as Vector2).length() / 1500.0 / 1000.0; var h := f * f / (n * k) + f
	return Vector2(s * (h - f) / (h + s - 2.0 * f), s * (h - f) / (h - s) if s < h else INF)
## Sharp to somebody who holds a small print in their hands: twice the disc that the strict rule above allows. The assignments ask this one.
static func clear(c: Dictionary, n: float, s: float, z: float) -> bool: return absf(blur(c, n, s, z)) < (c.film as Vector2).length() / 750.0
## How many stops darker the picture gets away from the middle: what every lens does (the fourth power of a cosine), and what this barrel adds while it is open.
static func falloff(c: Dictionary, n: float, r_mm: float) -> float:
	var a := atan(r_mm / float(c.mm)); var half := (c.film as Vector2).length() * 0.5
	return -4.0 * log(cos(a)) / log(2.0) + float(c.dark) * pow(r_mm / half, 2.0) * open(c, n)
## 1 wide open, 0 from two stops down on.
static func open(c: Dictionary, n: float) -> float: return clampf(1.0 - log(n / float(c.f[0])) / log(2.0), 0.0, 1.0)
## The grain in one dot of a picture `wide` dots across. Twice the area, and it evens out by the root of two (Selwyn's law): that is why large film looks smooth.
static func grain(c: Dictionary, film: Dictionary, wide: int) -> float:
	var dot: float = (c.film as Vector2).x * 1000.0 / wide; return float(film.rms) / 1000.0 * (48.0 * sqrt(PI) / 2.0) / dot
## Which speed the shutter needs, in parts of a second: `ev` is how bright it is out there for a film of ISO 100.
static func speed(c: Dictionary, film: Dictionary, n: float, ev: float) -> float:
	var t := pow(2.0, ev) * float(film.iso) / 100.0 / (n * n); return clampf(t, c.shut[1] if c.shut[1] < c.shut[0] else c.shut[0], c.shut[0])
const DIAL := [1000.0, 500.0, 250.0, 125.0, 60.0, 30.0, 15.0, 8.0, 4.0, 2.0, 1.0]
## The way it is written on the dial.
static func spoken(t: float) -> String:
	if t < 0.75: return "%d s" % roundi(1.0 / t)
	if t in [90.0, 100.0]: return "1/%d" % int(t)      # these two have no dial, only the one speed
	var best := 1.0; for d: float in DIAL: if absf(log(d / t)) < absf(log(best / t)): best = d
	return "1/%d" % int(best) if best > 1.0 else "1 s"
static func stop(n: float) -> String: return "f/%s" % (str(n) if fmod(n, 1.0) > 0.01 else str(int(n)))
