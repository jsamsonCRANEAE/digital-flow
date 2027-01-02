class_name FishBuild
extends RefCounted
## How the fish look. Each kind is drawn once, from the side: Look.at() says what is at a spot (which colour, and how thick the fish is there).
## The little cubes in your mittens and the drawing in the fish book are both made from that, so they always agree. All of it happens on spare cores.

enum {NONE, BODY, FIN, EYE, MARK}
## Shapes are in lengths of the whole fish: 0 is the nose, 1 the tip of the tail, up is plus.
##   body: [along, top, bottom, half as wide]      root: where the tail begins      tail: [shape, half as high, how deep the notch]
##   fins: [from, to, height (minus hangs down), lean, spiky]      hand: the fin at its side [along, up, long, high]
##   col: back, side, belly, fins      pat: what is painted on it      eye: [along, up, how big, the ring round it]      hair: whiskers
const LOOK := {
	"perch": {"body": [[0.0, 0.0, -0.02, 0.02], [0.12, 0.07, -0.075, 0.055], [0.38, 0.155, -0.12, 0.075], [0.65, 0.095, -0.085, 0.05], [1.0, 0.04, -0.04, 0.02]], "root": 0.80, "tail": ["fork", 0.13, 0.35], "fins": [[0.26, 0.52, 0.10, 0.2, true], [0.55, 0.70, 0.065, 0.3, false], [0.56, 0.68, -0.07, 0.3, false], [0.30, 0.40, -0.075, 0.4, false]], "hand": [0.27, -0.035, 0.10, 0.03],
		"col": ["4d6b34", "9fae52", "f2edd0", "e2572f"], "pat": ["bars", "2f4428"], "eye": [0.10, 0.028, 0.024, "e8b23c"]},
	"roach": {"body": [[0.0, -0.005, -0.025, 0.02], [0.14, 0.07, -0.075, 0.05], [0.42, 0.135, -0.135, 0.07], [0.70, 0.08, -0.08, 0.045], [1.0, 0.035, -0.035, 0.018]], "root": 0.79, "tail": ["fork", 0.15, 0.55], "fins": [[0.38, 0.50, 0.11, 0.5, false], [0.55, 0.68, -0.075, 0.4, false], [0.38, 0.46, -0.07, 0.5, false]], "hand": [0.23, -0.045, 0.085, 0.024],
		"col": ["5b7f92", "c9d6dc", "f6f7f4", "d8643c"], "pat": ["scales", "a7bcc6"], "eye": [0.085, 0.018, 0.026, "d8402c"]},
	"stickle": {"body": [[0.0, 0.0, -0.02, 0.02], [0.16, 0.085, -0.075, 0.055], [0.42, 0.125, -0.115, 0.07], [0.72, 0.045, -0.045, 0.035], [1.0, 0.018, -0.018, 0.016]], "root": 0.84, "tail": ["fan", 0.09, 0.0], "fins": [[0.55, 0.74, 0.06, 0.3, false], [0.56, 0.74, -0.055, 0.3, false]], "spines": [0.24, 0.36, 0.49], "hand": [0.27, -0.01, 0.08, 0.035],
		"col": ["4f7360", "a8bda0", "e9624a", "d9cfa4"], "pat": ["plates", "7d9a86"], "eye": [0.105, 0.030, 0.036, "7fd0e0"]},
	"carp": {"body": [[0.0, -0.01, -0.05, 0.03], [0.12, 0.085, -0.09, 0.07], [0.36, 0.175, -0.145, 0.105], [0.68, 0.105, -0.10, 0.07], [1.0, 0.05, -0.045, 0.03]], "root": 0.79, "tail": ["fork", 0.16, 0.4], "fins": [[0.30, 0.66, 0.085, 0.3, false], [0.58, 0.68, -0.07, 0.4, false], [0.36, 0.46, -0.075, 0.4, false]], "hand": [0.24, -0.075, 0.10, 0.032],
		"col": ["7a5a2c", "c8963f", "f1d9a0", "a8623a"], "pat": ["scales", "a3762f"], "eye": [0.085, 0.025, 0.021, "f0d070"], "hair": [[0.02, -0.035, -0.01, -0.085, "8a5a30"], [0.045, -0.045, 0.045, -0.10, "8a5a30"]]},
	"pike": {"body": [[0.0, 0.012, -0.012, 0.03], [0.10, 0.025, -0.028, 0.038], [0.22, 0.058, -0.055, 0.045], [0.55, 0.078, -0.070, 0.055], [0.85, 0.055, -0.05, 0.035], [1.0, 0.03, -0.03, 0.018]], "root": 0.84, "tail": ["fork", 0.095, 0.5], "fins": [[0.70, 0.84, 0.08, 0.4, false], [0.72, 0.84, -0.075, 0.4, false], [0.48, 0.55, -0.055, 0.4, false]], "hand": [0.235, -0.032, 0.07, 0.022],
		"col": ["3f5a2e", "71893f", "eee9c4", "c07a3a"], "pat": ["beans", "d8d894"], "eye": [0.105, 0.016, 0.017, "f0c93c"], "jaw": 0.085},
	"grayling": {"body": [[0.0, -0.005, -0.02, 0.02], [0.13, 0.055, -0.055, 0.045], [0.38, 0.095, -0.095, 0.058], [0.70, 0.055, -0.055, 0.038], [1.0, 0.028, -0.028, 0.018]], "root": 0.81, "tail": ["fork", 0.13, 0.55], "fins": [[0.26, 0.60, 0.165, -0.25, false], [0.76, 0.81, 0.04, 0.7, false], [0.62, 0.72, -0.06, 0.4, false], [0.42, 0.50, -0.065, 0.4, false]], "hand": [0.24, -0.04, 0.08, 0.022],
		"col": ["5a6a86", "aebfc9", "f0f0ea", "9a5d96"], "pat": ["sail", "e27aa0"], "eye": [0.09, 0.015, 0.024, "e8c870"]},
	"char": {"body": [[0.0, 0.0, -0.022, 0.02], [0.13, 0.055, -0.058, 0.045], [0.40, 0.092, -0.095, 0.06], [0.72, 0.058, -0.055, 0.04], [1.0, 0.032, -0.03, 0.02]], "root": 0.82, "tail": ["fork", 0.115, 0.3], "fins": [[0.40, 0.53, 0.075, 0.4, false], [0.77, 0.81, 0.035, 0.7, false], [0.63, 0.74, -0.065, 0.4, true], [0.45, 0.53, -0.06, 0.4, true]], "hand": [0.24, -0.05, 0.085, 0.024],
		"col": ["33566a", "5f8a8c", "e8562e", "e8562e"], "pat": ["dots", "f5c6b0"], "eye": [0.095, 0.018, 0.022, "f0e0c0"], "edge": "fff6ea"},
	"burbot": {"body": [[0.0, -0.01, -0.03, 0.05], [0.10, 0.045, -0.055, 0.075], [0.26, 0.07, -0.08, 0.075], [0.60, 0.058, -0.05, 0.042], [1.0, 0.018, -0.018, 0.018]], "root": 0.88, "tail": ["fan", 0.062, 0.0], "fins": [[0.34, 0.40, 0.045, 0.2, false], [0.44, 0.985, 0.045, 0.1, false], [0.48, 0.985, -0.042, 0.1, false]], "hand": [0.22, -0.015, 0.075, 0.034],
		"col": ["54452e", "9a8048", "f0e6c4", "7a6338"], "pat": ["marble", "3d3322"], "eye": [0.075, 0.020, 0.016, "d8b050"], "hair": [[0.045, -0.045, 0.035, -0.11, "c0a468"]]},
	"trout": {"body": [[0.0, 0.0, -0.025, 0.025], [0.13, 0.068, -0.070, 0.05], [0.40, 0.112, -0.112, 0.065], [0.72, 0.070, -0.068, 0.045], [1.0, 0.046, -0.044, 0.024]], "root": 0.83, "tail": ["fan", 0.125, 0.0], "fins": [[0.38, 0.52, 0.080, 0.4, false], [0.76, 0.81, 0.040, 0.7, false], [0.62, 0.73, -0.065, 0.4, false], [0.45, 0.53, -0.058, 0.4, false]], "hand": [0.24, -0.055, 0.085, 0.026],
		"col": ["6a5630", "b08a48", "f0deae", "a07a40"], "pat": ["trout", "3a2c22"], "eye": [0.10, 0.022, 0.024, "f0d48c"]},
	"white": {"body": [[0.0, -0.005, -0.018, 0.018], [0.12, 0.045, -0.050, 0.038], [0.38, 0.098, -0.090, 0.055], [0.70, 0.060, -0.055, 0.038], [1.0, 0.030, -0.030, 0.018]], "root": 0.81, "tail": ["fork", 0.14, 0.60], "fins": [[0.38, 0.49, 0.095, 0.5, false], [0.76, 0.81, 0.038, 0.7, false], [0.64, 0.74, -0.055, 0.4, false], [0.45, 0.52, -0.058, 0.4, false]], "hand": [0.22, -0.045, 0.080, 0.022],
		"col": ["6f8894", "d6e0e4", "fbfbf8", "7f8f9a"], "pat": ["shine", "ffffff"], "eye": [0.085, 0.012, 0.025, "f2f2e4"]},
	"tench": {"body": [[0.0, -0.005, -0.040, 0.03], [0.13, 0.085, -0.085, 0.06], [0.40, 0.135, -0.130, 0.080], [0.72, 0.100, -0.095, 0.055], [1.0, 0.070, -0.066, 0.030]], "root": 0.81, "tail": ["fan", 0.125, 0.0], "fins": [[0.42, 0.56, 0.105, 0.3, false], [0.60, 0.72, -0.075, 0.3, false], [0.40, 0.50, -0.085, 0.3, false]], "hand": [0.24, -0.065, 0.100, 0.036],
		"col": ["46502a", "7a8038", "d8b860", "3e4226"], "pat": ["scales", "6a7030"], "eye": [0.095, 0.028, 0.018, "e0502c"], "hair": [[0.03, -0.035, 0.012, -0.065, "6a6a34"]]},
	"pollack": {"body": [[0.0, -0.010, -0.018, 0.022], [0.14, 0.060, -0.065, 0.048], [0.36, 0.100, -0.100, 0.064], [0.70, 0.052, -0.052, 0.036], [1.0, 0.024, -0.024, 0.018]], "root": 0.83, "tail": ["fork", 0.115, 0.25], "fins": [[0.28, 0.38, 0.080, 0.4, false], [0.42, 0.58, 0.070, 0.4, false], [0.62, 0.76, 0.048, 0.4, false], [0.38, 0.58, -0.055, 0.4, false], [0.63, 0.76, -0.045, 0.4, false]], "hand": [0.26, -0.015, 0.080, 0.022],
		"col": ["3c4a34", "a08a44", "f2ead0", "4c5638"], "pat": ["shine", "d8c070"], "eye": [0.105, 0.022, 0.034, "f0e6b8"]},
	"bass": {"body": [[0.0, -0.002, -0.022, 0.022], [0.14, 0.068, -0.062, 0.050], [0.38, 0.118, -0.098, 0.066], [0.70, 0.066, -0.058, 0.040], [1.0, 0.036, -0.034, 0.020]], "root": 0.82, "tail": ["fork", 0.13, 0.35], "fins": [[0.30, 0.48, 0.085, 0.2, true], [0.54, 0.68, 0.065, 0.3, false], [0.58, 0.69, -0.065, 0.3, false], [0.34, 0.42, -0.060, 0.4, false]], "hand": [0.27, -0.030, 0.080, 0.026],
		"col": ["5a6a78", "c0ccd2", "fafaf6", "7a8894"], "pat": ["scales", "a4b2ba"], "eye": [0.095, 0.018, 0.024, "f0d878"]},
	"wrasse": {"body": [[0.0, 0.002, -0.040, 0.03], [0.14, 0.088, -0.085, 0.055], [0.40, 0.138, -0.125, 0.072], [0.74, 0.085, -0.080, 0.046], [1.0, 0.060, -0.056, 0.028]], "root": 0.82, "tail": ["fan", 0.10, 0.0], "fins": [[0.24, 0.60, 0.060, 0.1, true], [0.60, 0.74, 0.080, 0.3, false], [0.58, 0.73, -0.068, 0.3, false], [0.32, 0.41, -0.062, 0.3, false]], "hand": [0.26, -0.035, 0.085, 0.032],
		"col": ["7a3c2e", "b8604a", "f0c8a0", "4f8a78"], "pat": ["dots", "f4ead2"], "eye": [0.11, 0.035, 0.022, "f0b040"]},
	"mullet": {"body": [[0.0, 0.002, -0.022, 0.030], [0.12, 0.052, -0.052, 0.052], [0.38, 0.092, -0.088, 0.066], [0.72, 0.060, -0.056, 0.040], [1.0, 0.034, -0.032, 0.020]], "root": 0.82, "tail": ["fork", 0.13, 0.50], "fins": [[0.40, 0.47, 0.070, 0.4, true], [0.62, 0.71, 0.060, 0.4, false], [0.61, 0.71, -0.058, 0.4, false], [0.36, 0.43, -0.052, 0.4, false]], "hand": [0.24, 0.008, 0.075, 0.022],
		"col": ["56646e", "b4c0c6", "f8f8f4", "6e7c84"], "pat": ["lines", "7c8a94"], "eye": [0.085, 0.012, 0.022, "e0d8b0"]},
	"eel": {"body": [[0.0, 0.006, -0.012, 0.014], [0.07, 0.022, -0.024, 0.022], [0.30, 0.030, -0.030, 0.027], [0.75, 0.024, -0.024, 0.018], [1.0, 0.004, -0.004, 0.006]], "root": 0.97, "tail": ["fan", 0.012, 0.0], "fins": [[0.34, 0.995, 0.020, 0.0, false], [0.46, 0.995, -0.018, 0.0, false]], "hand": [0.115, -0.004, 0.035, 0.016],
		"col": ["33402f", "5f6c3c", "e9dfa8", "46532f"], "pat": ["plain", "46532f"], "eye": [0.045, 0.006, 0.010, "f0e090"]},
	"mitten": {"body": [[0.0, 0.05, -0.05, 0.05], [0.10, 0.125, -0.125, 0.075], [0.35, 0.165, -0.165, 0.09], [0.80, 0.135, -0.135, 0.085], [1.0, 0.125, -0.125, 0.08]], "root": 0.72, "tail": ["fork", 0.20, 0.30], "fins": [[0.50, 0.60, -0.05, 0.5, false]], "hand": [0.36, -0.06, 0.10, 0.05],
		"col": ["d04a48", "d04a48", "d04a48", "fff3df"], "pat": ["knit", "fff3df"], "eye": [0.095, 0.045, 0.034, "fff3df"], "thumb": [0.36, 0.60, 0.15], "stuff": 5},
	"flurry": {"body": [[0.0, 0.09, -0.09, 0.08], [0.05, 0.155, -0.155, 0.15], [0.17, 0.245, -0.245, 0.23], [0.44, 0.315, -0.315, 0.30], [0.70, 0.255, -0.255, 0.24], [0.88, 0.14, -0.14, 0.13], [1.0, 0.055, -0.055, 0.05]], "root": 0.74, "tail": ["fan", 0.13, 0.0], "fins": [[0.24, 0.42, 0.08, 0.3, false], [0.34, 0.42, -0.06, 0.4, false]], "hand": [0.20, -0.14, 0.10, 0.045],
		"col": ["7cb6e0", "a9d4ee", "f4f8ff", "5f9ad0"], "pat": ["globe", "ffffff"], "eye": [0.11, 0.055, 0.045, "ffffff"], "glow": 0.10, "stuff": 9},
	"boot": {"body": [[0.0, 0.06, -0.05, 0.05], [0.12, 0.125, -0.11, 0.09], [0.34, 0.15, -0.14, 0.10], [1.0, 0.15, -0.14, 0.10]], "root": 0.36, "tail": ["none", 0.0, 0.0], "fins": [], "hand": [0.20, -0.06, 0.08, 0.04],
		"col": ["2f8a80", "4fb0a0", "d6efd0", "e8a03c"], "pat": ["boot", "8a5a36"], "eye": [0.10, 0.070, 0.040, "fff3c0"], "stuff": 11},
	"lamp": {"body": [[0.0, 0.03, -0.06, 0.04], [0.14, 0.13, -0.15, 0.10], [0.42, 0.185, -0.19, 0.13], [0.78, 0.09, -0.09, 0.07], [1.0, 0.04, -0.04, 0.03]], "root": 0.80, "tail": ["fork", 0.15, 0.35], "fins": [[0.42, 0.66, 0.08, 0.4, false], [0.48, 0.62, -0.07, 0.4, false]], "hand": [0.40, -0.06, 0.09, 0.04], "off": 0.14,
		"col": ["27336e", "3a4a94", "6a78c0", "5a68b8"], "pat": ["sparks", "ffe9a0"], "eye": [0.25, 0.035, 0.045, "cfe0ff"], "lamp": [0.07, 0.235, 0.062]},
	"herring": {"body": [[0.0, 0.0, -0.022, 0.015], [0.13, 0.05, -0.06, 0.035], [0.42, 0.082, -0.115, 0.048], [0.72, 0.05, -0.06, 0.032], [1.0, 0.025, -0.025, 0.016]], "root": 0.81, "tail": ["fork", 0.13, 0.68], "fins": [[0.44, 0.55, 0.075, 0.5, false], [0.66, 0.76, -0.04, 0.4, false], [0.48, 0.54, -0.045, 0.5, false]], "hand": [0.22, -0.055, 0.07, 0.02],
		"col": ["2f5f8c", "c4dbe8", "fbfcfc", "8fa9ba"], "pat": ["shine", "ffffff"], "eye": [0.085, 0.010, 0.026, "f4f0d8"]},
	"mackerel": {"body": [[0.0, 0.0, -0.016, 0.015], [0.15, 0.05, -0.052, 0.042], [0.42, 0.080, -0.088, 0.055], [0.75, 0.042, -0.045, 0.032], [1.0, 0.014, -0.014, 0.013]], "root": 0.84, "tail": ["fork", 0.13, 0.72], "fins": [[0.28, 0.40, 0.075, 0.5, true], [0.56, 0.64, 0.045, 0.5, false], [0.70, 0.80, 0.020, 0.2, true], [0.58, 0.66, -0.045, 0.5, false], [0.71, 0.80, -0.020, 0.2, true]], "hand": [0.24, 0.0, 0.065, 0.018],
		"col": ["1f6f86", "b9d8dc", "fafbf8", "5f8894"], "pat": ["waves", "173846"], "eye": [0.095, 0.010, 0.023, "e8e4c8"]},
	"cod": {"body": [[0.0, -0.005, -0.045, 0.03], [0.14, 0.075, -0.085, 0.06], [0.34, 0.115, -0.125, 0.078], [0.68, 0.06, -0.06, 0.042], [1.0, 0.026, -0.026, 0.02]], "root": 0.83, "tail": ["fan", 0.10, 0.0], "fins": [[0.28, 0.40, 0.085, 0.4, false], [0.43, 0.58, 0.065, 0.4, false], [0.62, 0.76, 0.05, 0.4, false], [0.47, 0.60, -0.06, 0.4, false], [0.63, 0.76, -0.045, 0.4, false]], "hand": [0.27, -0.02, 0.09, 0.028],
		"col": ["7a6a3a", "b3a25c", "f6f1dc", "8f7f4a"], "pat": ["cod", "6a5a2e"], "eye": [0.10, 0.030, 0.027, "ead9a0"], "hair": [[0.05, -0.065, 0.055, -0.12, "d8c690"]]},
	"flounder": {"body": [[0.0, -0.01, -0.05, 0.03], [0.12, 0.085, -0.095, 0.034], [0.42, 0.19, -0.195, 0.04], [0.78, 0.085, -0.085, 0.034], [1.0, 0.035, -0.035, 0.022]], "root": 0.81, "tail": ["fan", 0.095, 0.0], "fins": [[0.12, 0.76, 0.055, 0.0, false], [0.24, 0.76, -0.055, 0.0, false]], "hand": [0.28, -0.03, 0.075, 0.028],
		"col": ["8a6f48", "9c8054", "8a6f48", "a98c5c"], "pat": ["freckles", "e07a34"], "eye": [0.095, 0.045, 0.024, "e8cf80"], "eye2": [0.135, -0.008], "pale": "f6f0e4"},
	"garfish": {"body": [[0.0, 0.006, -0.008, 0.008], [0.16, 0.009, -0.012, 0.010], [0.22, 0.026, -0.028, 0.022], [0.55, 0.036, -0.038, 0.028], [0.88, 0.022, -0.024, 0.018], [1.0, 0.012, -0.012, 0.012]], "root": 0.90, "tail": ["fork", 0.062, 0.6], "fins": [[0.74, 0.88, 0.042, 0.5, false], [0.72, 0.88, -0.044, 0.5, false]], "hand": [0.29, 0.0, 0.05, 0.014],
		"col": ["1f7a5c", "a8dcc4", "fbfdf8", "2f8f6c"], "pat": ["shine", "ffffff"], "eye": [0.215, 0.004, 0.016, "f4f4d8"]},
	"lump": {"body": [[0.0, 0.03, -0.09, 0.07], [0.12, 0.16, -0.17, 0.15], [0.42, 0.275, -0.245, 0.215], [0.78, 0.13, -0.13, 0.11], [1.0, 0.05, -0.05, 0.05]], "root": 0.80, "tail": ["fan", 0.11, 0.0], "fins": [[0.58, 0.72, 0.075, 0.3, false], [0.58, 0.72, -0.07, 0.3, false]], "hand": [0.36, -0.10, 0.13, 0.055],
		"col": ["3f7f9a", "6fb4c4", "f3a08a", "e8836c"], "pat": ["bumps", "2c6076"], "eye": [0.13, 0.065, 0.034, "ffe9b8"]},
	"letter": {"body": [[0.0, 0.18, -0.18, 0.030], [0.02, 0.20, -0.20, 0.045], [0.98, 0.20, -0.20, 0.045], [1.0, 0.18, -0.18, 0.030]], "root": 0.70, "tail": ["fork", 0.17, 0.35], "fins": [[0.30, 0.46, 0.065, 0.4, false], [0.32, 0.46, -0.06, 0.4, false]], "hand": [0.20, -0.12, 0.06, 0.03],
		"col": ["f7ead0", "f7ead0", "f7ead0", "d9534a"], "pat": ["letter", "a98f70"], "eye": [0.085, 0.040, 0.036, "ffffff"], "stuff": 10},
}
const DARK := Color("1c1a26")

# ---------------------------------------------------------------- one fish from the side
class Look:
	const N := 96
	var q: Dictionary; var top := PackedFloat32Array(); var bot := PackedFloat32Array(); var half := PackedFloat32Array(); var col: Array[Color] = []; var mark := Color.WHITE; var root := 0.8; var pat := ""; var off := 0.0
	var c := Color.WHITE; var w := 0.0; var k := 0.0; var glow := 0.0; var stuff := 0; var one := false      # what at() found: colour, half as thick as the fish is there, how far up its side, whether it shines, what it is made of, and whether only one side has it
	func _init(id: String) -> void:
		q = LOOK[id]; root = q.root; off = q.get("off", 0.0); pat = q.pat[0]; mark = Color(q.pat[1]); for s: String in q.col: col.append(Color(s))
		var b: Array = q.body
		for i in N:
			var u := i / float(N - 1); var j := 0
			while j < b.size() - 2 and u > float(b[j + 1][0]): j += 1
			var t := clampf((u - float(b[j][0])) / (float(b[j + 1][0]) - float(b[j][0])), 0.0, 1.0); var o := [0.0, 0.0, 0.0]
			for n in 3: # a smooth line through the points
				var p0: float = b[maxi(j - 1, 0)][n + 1]; var p1: float = b[j][n + 1]; var p2: float = b[j + 1][n + 1]; var p3: float = b[mini(j + 2, b.size() - 1)][n + 1]; o[n] = lerpf(lerpf(p1, p2, t), 0.5 * (2.0 * p1 + (p2 - p0) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t + (3.0 * p1 - p0 - 3.0 * p2 + p3) * t * t * t), 0.85)
			top.append(o[0]); bot.append(o[1]); half.append(o[2])
	static func h2(x: int, y: int) -> float: var n := (x * 374761393 + y * 668265263) & 0x7fffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff; return float((n ^ (n >> 16)) & 1023) / 1023.0
	## Anything there? NONE, or which part it is.
	func at(z: float, y: float) -> int:
		glow = 0.0; stuff = int(q.get("stuff", 0)); one = false; k = 0.0; var m := NONE; z = (z - off) / (1.0 - off); y /= 1.0 - off
		if q.has("lamp"): m = _lamp(z * (1.0 - off) + off, y * (1.0 - off)); if m != NONE: return m
		if z < -0.001 or z > 1.0: return NONE
		var u := z / root
		if u <= 1.0:
			var i := clampi(int(u * (N - 1)), 0, N - 1); var t := top[i]; var b := bot[i]
			if y <= t and y >= b:
				k = (y - (t + b) * 0.5) / maxf((t - b) * 0.5, 0.0001); w = half[i] * sqrt(maxf(0.0, 1.0 - k * k)) if pat != "letter" else half[i]; return _skin(u, z, y)
		if pat == "boot": m = _boot(z, y); if m != NONE: return m
		if q.has("thumb"): # the mitten has one, and uses it to steer
			var d := Vector2((z - (float(q.thumb[0]) + float(q.thumb[1])) * 0.5) / 0.085, (y - 0.17) / float(q.thumb[2]) * 1.15); d.x -= d.y * 0.25; if d.length() < 1.0: w = 0.045 * sqrt(1.0 - d.length_squared()); _knit(z, y, 0.0); return BODY
		stuff = 0; var tail: Array = q.tail
		if z > root - 0.02 and tail[0] != "none":
			var d := (z - root) / (1.0 - root); var high: float; var notch := 0.0
			if tail[0] == "fan": high = lerpf(absf(bot[N - 1]), float(tail[1]), smoothstep(-0.1, 0.75, d)) * (1.0 if d < 0.86 else sqrt(maxf(0.0, 1.0 - pow((d - 0.86) / 0.16, 2.0))) * 0.35 + 0.65)
			else: high = lerpf(absf(bot[N - 1]), float(tail[1]), pow(clampf(d, 0.0, 1.0), 1.1)); notch = float(tail[2]) * (1.0 - absf(y) / maxf(float(tail[1]), 0.001))
			if absf(y) <= high and d <= 1.0 - maxf(0.0, notch): w = 0.0; return _fin(d, y, d > 0.86 - maxf(0.0, notch))
		for f: Array in q.fins:
			var lean: float = f[3]; var high: float = f[2]; var i := clampi(int(clampf(z / root, 0.0, 1.0) * (N - 1)), 0, N - 1); var base := (top[i] if high > 0.0 else bot[i]); var up := (y - base) * signf(high)
			if z > root and (high > 0.0 and y < 0.0 or high < 0.0 and y > 0.0): continue
			if up < 0.0 or up > absf(high): continue
			var x := (z - float(f[0]) - up * lean) / (float(f[1]) - float(f[0])); if x < 0.0 or x > 1.0: continue
			var crest := absf(high) * (pow(sin(PI * pow(x, 0.55)), 0.55) if not f[4] else (1.0 - x * 0.55) * (0.74 + 0.26 * absf(sin(x * PI * 5.0))) * minf(1.0, x * 9.0)); if f[1] > 0.9: crest = absf(high) * minf(1.0, minf(x * 12.0, (1.0 - x) * 10.0))
			if pat == "sail" and high > 0.1: crest = absf(high) * minf(1.0, x * 6.0) * (0.62 + 0.38 * x) * (1.0 if x < 0.9 else 0.8)
			if up <= crest: w = 0.0; return _fin(up / absf(high), x * 9.0, up > crest * 0.8)
		if q.has("spines"): for s: float in q.spines: if y > 0.0 and y < top[clampi(int(s / root * (N - 1)), 0, N - 1)] + 0.085 and absf(z - s - y * 0.25) < 0.012: w = 0.0; c = col[0].lightened(0.35); return FIN
		if q.has("hair"): for l: Array in q.hair: var p := Geometry2D.get_closest_point_to_segment(Vector2(z, y), Vector2(l[0], l[1]), Vector2(l[2], l[3])); if p.distance_to(Vector2(z, y)) < 0.009: w = 0.0; c = Color(l[4]); return MARK
		return NONE
	func _fin(d: float, y: float, rim: bool) -> int:
		c = col[3] if int(floor(y * (26.0 if pat != "sail" else 2.0) + d * 3.0)) % 2 == 0 else col[3].darkened(0.13)
		if q.has("edge") and rim: c = Color(q.edge)
		if pat == "sail" and h2(int(d * 9.0), int(y * 1.4)) > 0.66: c = mark
		if pat == "letter": c = [Color("d9534a"), Color("fff6e6"), Color("4a6fb5"), Color("fff6e6")][posmod(int(floor((d * 1.0 + y * 3.0) * 5.0)), 4)]
		if pat == "mitten": stuff = 6
		return FIN
	func _skin(u: float, z: float, y: float) -> int:
		var e: Array = q.eye
		for n in 2: # one on each side; the flounder keeps both on the same
			if n == 1 and not q.has("eye2"): break
			var ez: float = e[0] if n == 0 else q.eye2[0]; var ey: float = e[1] if n == 0 else q.eye2[1]; var d := Vector2(z - ez, y - ey).length() / float(e[2])
			if d < 1.0: one = q.has("eye2"); stuff = 9; w += 0.004; c = Color(e[3]) if d > 0.62 else DARK; if Vector2(z - ez + float(e[2]) * 0.28, y - ey - float(e[2]) * 0.28).length() < float(e[2]) * 0.27: c = Color.WHITE; glow = 0.15
			if d < 1.0: return EYE
		if z < 0.05 and absf(y - bot[2] * 0.35) < 0.007 or q.has("jaw") and z < float(q.jaw) and absf(y + 0.004) < 0.006: c = col[0].darkened(0.5); return MARK
		var a: Array = q.hand; var h := Vector2((z - float(a[0]) - float(a[2]) * 0.5) / (float(a[2]) * 0.5), (y - float(a[1]) + (z - float(a[0])) * 0.25) / (float(a[3]) * (0.45 + 0.55 * clampf((z - float(a[0])) / float(a[2]), 0.0, 1.0))))
		if h.length() < 1.0 and pat != "boot": w += 0.012; c = col[3].lightened(0.06) if int(floor(y * 70.0)) % 2 == 0 else col[3].darkened(0.06); stuff = 0; if pat != "letter" or true: return FIN
		var n_ := h2(int(z * 48.0), int(y * 48.0 + 400.0)); var line := 0.34 + 0.12 * (n_ - 0.5)
		c = col[0] if k > line else (col[1] if k > -0.42 + 0.14 * (n_ - 0.5) else col[2])
		if absf(z - float(a[0]) + 0.018 - 0.05 * (1.0 - k * k)) < 0.0065 and absf(k) < 0.72 and not pat in ["letter", "knit", "globe", "boot"]: c = c.darkened(0.22)      # the gill
		match pat:
			"bars": if k > -0.35 and u > 0.24 and absf(fposmod(u * 7.2 - 0.05, 1.0) - 0.5) < 0.17 + 0.10 * k and u < 0.95: c = mark.lerp(c, 0.12)
			"scales": if u > 0.22 and k < 0.55 and k > -0.6 and posmod(int(floor(z * 40.0)) + posmod(int(floor(y * 46.0)), 2) * 2, 4) == 0: c = mark
			"plates": if u > 0.25 and absf(k) < 0.5 and posmod(int(floor(z * 34.0)), 3) == 0: c = mark
			"beans": if u > 0.18 and k > -0.5 and k < 0.8 and h2(int(z * 30.0 + floor(y * 42.0) * 1.5), int(y * 42.0 + 90.0)) > 0.70: c = mark
			"dots": if u > 0.2 and k > -0.30 and h2(int(z * 36.0), int(y * 36.0 + 90.0)) > 0.80: c = mark
			"trout":
				if u > 0.14 and k > -0.35 and h2(int(z * 36.0), int(y * 36.0 + 90.0)) > 0.80: c = mark
				elif u > 0.25 and absf(k) < 0.45 and h2(int(z * 22.0 + 5.0), int(y * 22.0 + 90.0)) > 0.87: c = Color("d8472e")
			"lines": if k > -0.35 and k < 0.75 and u > 0.16 and posmod(int(floor((y + 1.0) * 44.0)), 3) == 0: c = mark
			"marble": if k > -0.55 and sin(z * 31.0 + 2.6 * sin(y * 40.0) + 1.5 * sin(z * 13.0)) * cos(y * 44.0 + 2.0 * sin(z * 19.0)) > 0.12: c = mark.lerp(c, 0.10)
			"waves": if k > 0.12 and sin(z * 88.0 + 3.0 * sin(y * 52.0)) > 0.25: c = mark
			"shine": if k < 0.30 and k > 0.06: c = mark; glow = 0.06
			"cod": if k > 0.02 and h2(int(z * 40.0), int(y * 40.0 + 90.0)) > 0.66: c = mark
			"freckles":
				if h2(int(z * 15.0 + 3.0), int(y * 15.0 + 90.0)) > 0.82: c = mark
				elif h2(int(z * 30.0), int(y * 30.0 + 90.0)) > 0.72: c = c.darkened(0.22)
			"bumps": if absf(fposmod(k * 2.0 + 0.25, 1.0) - 0.5) < 0.16 and posmod(int(floor(z * 26.0)), 2) == 0: c = mark; w += 0.014
			"sail": if k > -0.1 and u > 0.24 and u < 0.62 and h2(int(z * 40.0), int(y * 40.0 + 90.0)) > 0.84: c = Color("33364e")
			"sparks": if u > 0.34 and absf(k + 0.18) < 0.13 and posmod(int(floor(z * 24.0)), 3) == 0: c = mark; glow = 0.9
			"knit": _knit(z, y, u)
			"globe": _globe(z, y)
			"letter": _letter(z, y)
			"boot": stuff = 0
		glow = maxf(glow, float(q.get("glow", 0.0))); return BODY
	func _knit(z: float, y: float, u: float) -> void:
		stuff = 5; c = col[0]; var r := int(floor((z + y * 0.1) * 26.0)); if posmod(r, 7) == 3 and u > 0.28: c = mark
		if posmod(r, 7) == 5 and u > 0.28 and posmod(int(floor((y + 1.0) * 26.0)), 2) == 0: c = Color("f0b040")
		if u > 0.86: stuff = 6; c = col[3]; w += 0.022      # the cuff
	func _globe(z: float, y: float) -> void: # a small winter, all round
		stuff = 9; c = col[0].lerp(col[1], 0.5 - k * 0.5); if y < -0.14 + 0.02 * sin(z * 24.0): c = Color("f7faff"); return
		var t := absf(z - 0.42); if y < 0.055 and t < (0.060 - fposmod(y + 0.14, 0.065) * 0.55) * (1.0 - (y + 0.14) / 0.30): c = Color("3f7f5c"); return
		if h2(int(z * 30.0), int(y * 30.0 + 90.0)) > 0.86: c = Color.WHITE; glow = 0.35
	func _letter(z: float, y: float) -> void:
		stuff = 10; c = col[1]; var x := (z / root - 0.02) / 0.96; var v := 0.20 - y; var flap := 0.235 * (1.0 - absf(x - 0.5) * 2.0)
		if absf(v - flap) < 0.011 or absf(z - 0.005) < 0.007 or absf(absf(y) - 0.193) < 0.007: c = mark
		elif Vector2((x - 0.5) * 0.7, y + 0.03).length() < 0.046: c = Color("c8403c"); w += 0.012
		elif x > 0.76 and x < 0.93 and y > 0.045 and y < 0.165: c = Color("fffaf0") if x < 0.785 or x > 0.905 or y < 0.062 or y > 0.148 else Color("4a78b8")
		elif v > flap and v < 0.37 and x > 0.30 and x < 0.72 and v > 0.285 and posmod(int(floor(v * 30.0)), 2) == 0: c = mark.lerp(col[1], 0.45)
	func _boot(z: float, y: float) -> int: # lying down: the opening is in front, and the toes hang
		var shaft := z > 0.26 and z < 0.80 and absf(y - 0.01) < 0.185 - 0.015 * sin(z * 18.0); var foot := Vector2((z - 0.72) / 0.165, (y + 0.20) / 0.265).length() < 1.0 and y < 0.06; stuff = 11
		if z > 0.84 and z < 1.0 and absf(y - 0.05) < 0.05 + (z - 0.84) * 0.75 and not (z > 0.93 and absf(y - 0.05) < (z - 0.93) * 1.6): w = 0.0; stuff = 0; c = col[3]; return FIN      # where the heel has worn through
		if not shaft and not foot: return NONE
		w = 0.125 * sqrt(maxf(0.10, 1.0 - pow((y - 0.01) / 0.19, 2.0))) if shaft else 0.11 * sqrt(maxf(0.12, 1.0 - pow((z - 0.72) / 0.18, 2.0))); c = mark if h2(int(z * 30.0), int(y * 30.0 + 90.0)) < 0.82 else mark.darkened(0.14)
		if z < 0.315: c = mark.lightened(0.28); w += 0.02      # the turned-down top
		elif z > 0.85 and foot and y < 0.03 or shaft and z > 0.775: c = Color("3a2a22")
		elif foot and y < -0.06 and z < 0.66 and posmod(int(floor((y + 1.0) * 26.0)), 2) == 0: c = Color("f3e3bd")      # laces
		return MARK
	func _lamp(z: float, y: float) -> int:
		var l: Array = q.lamp; var d := Vector2(z - float(l[0]), y - float(l[1])).length() / float(l[2])
		if d < 1.0: w = float(l[2]) * sqrt(1.0 - d * d) * 0.9; c = Color("fff0b0") if d < 0.75 else Color("ffc860"); glow = 1.6; stuff = 15; k = (y - float(l[1])) / float(l[2]); return MARK
		for i in 10: var t := i / 9.0; var p := Vector2(0.31, 0.15).lerp(Vector2(0.20, 0.36), t).lerp(Vector2(0.20, 0.36).lerp(Vector2(float(l[0]), float(l[1]) + 0.05), t), t); if p.distance_to(Vector2(z, y)) < 0.017: w = 0.006; c = col[0].lightened(0.15); return MARK
		return NONE

# ---------------------------------------------------------------- cubes
const CUTS := [0.0, 0.36, 0.58, 0.78, 1.0]      # front, middle, back and tail: it bends in between
static var _mesh := {}; static var _wait := {}; static var _mat: ShaderMaterial; static var _flat: ShaderMaterial
## A fish you can hold. It wriggles.
class Body:
	extends Node3D
	var id := ""; var cm := 10.0; var long := 0.3; var air := false; var bones: Array[Node3D] = []; var skins: Array[MeshInstance3D] = []; var _ph := randf() * 9.0
	func _init(id_: String, cm_: float) -> void:
		id = id_; cm = cm_; long = Fish.metres(cm); physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF; var up: Node3D = self
		for i in 4:
			var n := Node3D.new(); n.position.z = (float(CUTS[i]) - (0.40 if i < 2 else float(CUTS[i - 1]))) * long; up.add_child(n); bones.append(n); up = n if i > 0 else self
			var m := MeshInstance3D.new(); m.layers = 3; m.scale = Vector3.ONE * long; n.add_child(m); skins.append(m)
		wear()
	func wear() -> void: if FishBuild._mesh.has(id): for i in 4: skins[i].mesh = FishBuild._mesh[id][i]
	func ready() -> bool: return skins[0].mesh != null
	## `k`: how hard. Somebody who leaps bends like a bow, somebody you hold only now and then.
	func wag(dt: float, k: float, quick := 11.0, bend := 0.0) -> void:
		_ph += dt * quick; for i in 3: bones[i + 1].rotation.y = bend * 0.34 + sin(_ph - i * 0.9) * k * [0.16, 0.24, 0.40][i]
## Its nodes are there at once. If nobody has ever seen one, the cubes come a moment later.
static func body(id: String, cm: float) -> Body:
	soon(id); var b := Body.new(id, cm); if not _mesh.has(id): _wait[id].append(b)
	return b
## Somebody is on the way: get the cubes ready.
static func soon(id: String) -> void:
	if _mesh.has(id) or _wait.has(id): return
	_wait[id] = []; G.dark.aside(FishBuild._cells.bind(id), func(a: Array) -> void:
		if _mat == null: _mat = G.lined(0.35)
		_mesh[id] = a.map(func(x: Array) -> ArrayMesh: return Vox.build(x, _mat)); for b: Variant in _wait[id]: if is_instance_valid(b): (b as Body).wear()
		_wait.erase(id))
## Four pieces of a fish of length 1, each from its own joint on.
static func _cells(id: String) -> Array:
	var l := Look.new(id); var n := 44 if id != "eel" and id != "garfish" else 66; var q: Dictionary = LOOK[id]; var s := 1.0 / n; var all: Array[Vox] = []; for i in 4: all.append(Vox.new())
	for i in n:
		var z := (i + 0.5) * s; var part := 0; while part < 3 and z >= float(CUTS[part + 1]): part += 1
		var v := all[part]; var from := roundi(float(CUTS[part]) * n)
		for j in range(-n / 2, n / 2):
			var y := (j + 0.5) * s; var m := l.at(z, y); if m == NONE: continue
			var x := maxi(0, roundi(l.w * n - 0.35)); var c := l.c.to_rgba32(); var pale: Color = Color(q.pale) if q.has("pale") else Color.WHITE
			for t in range(-x, x + 1):
				var deep := m == EYE and absi(t) < x; var p := Vector3i(t, j, i - from); v.at[p] = v.pos.size(); v.pos.append(p); v.col.append(c if not q.has("pale") or t <= 0 else pale.to_rgba32()); v.emi.append(l.glow if not deep else 0.0); v.sno.append(0.0); v.nrm.append(Vector3.ZERO); v.knd.append(l.stuff)
	return all.map(func(v: Vox) -> Array: return Vox.outward(v.arrays(s), true))

# ---------------------------------------------------------------- drawings
const W := 168; const H := 96
static var _pics := {}; static var _asked := {}
## A drawing of one of them, for a TextureRect: 0 pencil, 1 ink, 2 watercolour, -1 for somebody who was only seen from above.
static func picture(id: String, art: int, on: TextureRect) -> void:
	var k := "%s %d" % [id, art]; if _pics.has(k): on.texture = _pics[k]; return
	if _asked.has(k): _asked[k].append(on); return
	_asked[k] = [on]; G.dark.aside(FishBuild.draw.bind(id, art), func(im: Image) -> void:
		_pics[k] = ImageTexture.create_from_image(im); for r: Variant in _asked[k]: if is_instance_valid(r): (r as TextureRect).texture = _pics[k]
		_asked.erase(k))
static func draw(id: String, art: int) -> Image:
	var l := Look.new(id); var im := Image.create(W, H, false, Image.FORMAT_RGB8); var nz := FastNoiseLite.new(); nz.seed = hash(id) & 0xffff; nz.frequency = 0.045; nz.fractal_octaves = 3
	var lo := 9.0; var hi := -9.0; for i in 60: for j in 60: if l.at((i + 0.5) / 60.0, (j - 29.5) / 60.0) != NONE: lo = minf(lo, (j - 29.5) / 60.0); hi = maxf(hi, (j - 29.5) / 60.0)
	var size := minf(W * 0.86, H * 0.80 / (hi - lo + 0.02)); var mid := (lo + hi) * 0.5; var x0 := (W - size) * 0.5; var sway := 0.055 if id in ["eel", "garfish"] else 0.014
	if id == "eel": size = W * 0.84; x0 = W * 0.08
	var part := PackedByteArray(); part.resize(W * H); var cols := PackedColorArray(); cols.resize(W * H); var ups := PackedFloat32Array(); ups.resize(W * H)
	for y in H: for x in W:
		var z := (x - x0) / size; if z < 0.0 or z > 1.0: continue
		var i := y * W + x; part[i] = l.at(z, (H * 0.5 - y) / size + mid - sway * sin(z * (7.5 if id == "eel" else 4.4) + 0.6)); cols[i] = l.c; ups[i] = l.k
	var paper := Color("f8efdb"); var wash := Color("b4d6e6")
	for y in H: for x in W:
		var i := y * W + x; var m := part[i]; var grain := (Look.h2(x, y) - 0.5) * 0.030; var o := Color(paper.r + grain, paper.g + grain, paper.b + grain)
		var edge := 0; var near := 0; var under := false
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var p := Vector2i(x, y) + d; var t := part[p.y * W + p.x] if p.x >= 0 and p.y >= 0 and p.x < W and p.y < H else 0
			if t != m: edge += 1
			if t != NONE and m == NONE: near += 1; under = under or d.y < 0
			if m != NONE and t == NONE: under = under or d.y > 0
		var n := nz.get_noise_2d(x * 1.4, y * 1.4); var c := cols[i]; var dark := clampf(1.02 - c.get_luminance() * 1.02 + maxf(0.0, -ups[i]) * 0.20, 0.0, 1.0) if m != NONE else 0.0
		if art < 0: # only a shadow, and not quite sure of itself
			if m != NONE: o = o.lerp(Color("8f9bb4"), (0.50 if edge > 0 else 0.26) + 0.10 * n)
		elif art == 0:
			if m != NONE:
				var g := Color("4a4a54"); var s := 0.0; if dark > 0.24 and posmod(x + y, 5) == 0: s = 0.34
				if dark > 0.46 and posmod(x + y, 3) == 0: s = 0.46
				if dark > 0.66 and posmod(x - y, 3) == 0: s = 0.62
				if m == EYE and dark > 0.6: s = 0.92
				o = o.lerp(g, s * (0.85 + 0.5 * n)); if edge > 0: o = o.lerp(g, 0.62 + 0.30 * n + (0.18 if under else 0.0))
			elif near > 0 and under and Look.h2(x / 3, y) > 0.45: o = o.lerp(Color("4a4a54"), 0.30)
		elif art == 1:
			var g := Color("1f2340")
			var s := dark > 0.74 or dark > 0.55 and posmod(x + y, 2) == 0 or dark > 0.36 and posmod(x + 2 * y, 5) == 0
			if m != NONE and (s or edge > 0) or m == NONE and near > 0 and under: o = g.lerp(o, 0.04)
		else:
			var r := Vector2((x - W * 0.5) / (W * 0.47), (y - H * 0.52) / (H * 0.44)).length() + n * 0.30; if r < 0.94: o = o.lerp(wash, 0.34 + 0.18 * n + (0.30 if r > 0.90 else 0.0))      # a puddle of water first, and it dries darker at its edge
			if m != NONE:
				var v := c.lerp(Color(0.18, 0.16, 0.34), maxf(0.0, -ups[i] - 0.30) * 0.22).lerp(Color.WHITE, maxf(0.0, ups[i]) * 0.10); o = paper.lerp(v, clampf(0.90 + 0.26 * n, 0.55, 1.0)); if edge > 0: o = o.lerp(v.darkened(0.58), 0.72 + 0.25 * n)
				elif Look.h2(x / 2, y) > 0.965 and ups[i] > 0.25: o = Color(1, 1, 1)
			elif near > 0: o = o.lerp(Color("4b4468"), 0.52 + 0.4 * n)
		im.set_pixel(x, y, o)
	if art == 2: for t in 9: # drops from a full brush
		var c: Color = [Color(LOOK[id].col[0]), Color(LOOK[id].col[3]), wash][t % 3]; var p := Vector2i(int(6 + Look.h2(t, 5) * (W - 12)), int((4 + Look.h2(t, 9) * 12) if t % 2 == 0 else H - 5 - Look.h2(t, 9) * 12)); for d: Vector2i in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)].slice(0, 1 + t % 4): im.set_pixelv(p + d, im.get_pixelv(p + d).lerp(c, 0.55))
	return im
