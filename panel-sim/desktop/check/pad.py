"""A virtual controller for the Windows check. Windows sees it as a real one, plugged in.

An Xbox one where Windows has the driver for it, as every desktop edition does. Windows Server has not, so there it is a PlayStation one.
Reads one order a line: "press a 1", "stick l 0.5 -0.2", "off". Says "ready <kind>", "ok", and "shook <strong> <weak>" when the program makes it vibrate.
"""
import sys

import vgamepad as vg

X, P, WAY = vg.XUSB_BUTTON, vg.DS4_BUTTONS, vg.DS4_DPAD_DIRECTIONS
XBOX = {"a": X.XUSB_GAMEPAD_A, "b": X.XUSB_GAMEPAD_B, "x": X.XUSB_GAMEPAD_X, "y": X.XUSB_GAMEPAD_Y, "lb": X.XUSB_GAMEPAD_LEFT_SHOULDER, "rb": X.XUSB_GAMEPAD_RIGHT_SHOULDER, "view": X.XUSB_GAMEPAD_BACK, "menu": X.XUSB_GAMEPAD_START, "up": X.XUSB_GAMEPAD_DPAD_UP, "down": X.XUSB_GAMEPAD_DPAD_DOWN, "left": X.XUSB_GAMEPAD_DPAD_LEFT, "right": X.XUSB_GAMEPAD_DPAD_RIGHT}
PLAY = {"a": P.DS4_BUTTON_CROSS, "b": P.DS4_BUTTON_CIRCLE, "x": P.DS4_BUTTON_SQUARE, "y": P.DS4_BUTTON_TRIANGLE, "lb": P.DS4_BUTTON_SHOULDER_LEFT, "rb": P.DS4_BUTTON_SHOULDER_RIGHT, "view": P.DS4_BUTTON_SHARE, "menu": P.DS4_BUTTON_OPTIONS}
HAT = {"up": WAY.DS4_BUTTON_DPAD_NORTH, "down": WAY.DS4_BUTTON_DPAD_SOUTH, "left": WAY.DS4_BUTTON_DPAD_WEST, "right": WAY.DS4_BUTTON_DPAD_EAST}


def say(s):
    print(s, flush=True)


def shook(client, target, large_motor, small_motor, led_number, user_data):
    say(f"shook {large_motor} {small_motor}")


try:
    pad, xbox = vg.VX360Gamepad(), True
except Exception as e:
    print(f"No virtual Xbox controller here ({e}), so a PlayStation one", file=sys.stderr)
    pad, xbox = vg.VDS4Gamepad(), False
pad.register_notification(callback_function=shook)
pad.update()
say("ready " + ("Xbox" if xbox else "PlayStation"))
for line in sys.stdin:
    w = line.split()
    if not w:
        continue
    if w[0] == "press" and not xbox and w[1] in HAT:
        pad.directional_pad(direction=HAT[w[1]] if w[2] == "1" else WAY.DS4_BUTTON_DPAD_NONE)
    elif w[0] == "press":
        (pad.press_button if w[2] == "1" else pad.release_button)(button=(XBOX if xbox else PLAY)[w[1]])
    elif w[0] == "stick":  # the page counts down as positive. So does a PlayStation controller; an Xbox one counts up
        x, y = float(w[2]), float(w[3])
        (pad.left_joystick_float if w[1] == "l" else pad.right_joystick_float)(x_value_float=x, y_value_float=-y if xbox else y)
    elif w[0] == "off":
        pad.reset()
        pad.update()
        break
    pad.update()
    say("ok")
