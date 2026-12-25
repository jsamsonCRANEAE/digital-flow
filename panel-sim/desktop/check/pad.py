"""A virtual Xbox controller for the Windows check. Windows sees it as a real one, plugged in.

Reads one order a line: "press a 1", "stick l 0.5 -0.2", "trigger r 0.4", "off". Says "ready", "ok", and "shook <strong> <weak>" when the program makes it vibrate.
"""
import sys

import vgamepad as vg

B = vg.XUSB_BUTTON
KEYS = {"a": B.XUSB_GAMEPAD_A, "b": B.XUSB_GAMEPAD_B, "x": B.XUSB_GAMEPAD_X, "y": B.XUSB_GAMEPAD_Y, "lb": B.XUSB_GAMEPAD_LEFT_SHOULDER, "rb": B.XUSB_GAMEPAD_RIGHT_SHOULDER, "view": B.XUSB_GAMEPAD_BACK, "menu": B.XUSB_GAMEPAD_START, "up": B.XUSB_GAMEPAD_DPAD_UP, "down": B.XUSB_GAMEPAD_DPAD_DOWN, "left": B.XUSB_GAMEPAD_DPAD_LEFT, "right": B.XUSB_GAMEPAD_DPAD_RIGHT}


def say(s):
    print(s, flush=True)


def shook(client, target, large_motor, small_motor, led_number, user_data):  # these exact names, or it is refused
    say(f"shook {large_motor} {small_motor}")


pad = vg.VX360Gamepad()
pad.register_notification(callback_function=shook)
pad.update()
say("ready")
for line in sys.stdin:
    w = line.split()
    if not w:
        continue
    if w[0] == "press":
        (pad.press_button if w[2] == "1" else pad.release_button)(button=KEYS[w[1]])
    elif w[0] == "stick":  # the page counts down as positive, Windows counts up
        x, y = float(w[2]), -float(w[3])
        (pad.left_joystick_float if w[1] == "l" else pad.right_joystick_float)(x_value_float=x, y_value_float=y)
    elif w[0] == "trigger":
        (pad.left_trigger_float if w[1] == "l" else pad.right_trigger_float)(value_float=float(w[2]))
    elif w[0] == "off":
        pad.reset()
        pad.update()
        break
    pad.update()
    say("ok")
