"""picogame_stickpad and Buttons.axis() - analogue sticks as a button source. A fake analogio and
fake board pins stand in for the ADC; the CP Desktop Lab run (sticks.toml) covers the real path."""
import _bootstrap  # noqa: F401

import os
import sys
import types

import board

import picogame_input as I

VALUES = {}


class _AnalogIn:
    def __init__(self, pin):
        self.pin = pin
        self.deinits = 0

    @property
    def value(self):
        return VALUES[self.pin]

    def deinit(self):
        self.deinits += 1


sys.modules["analogio"] = types.SimpleNamespace(AnalogIn=_AnalogIn)
import picogame_stickpad as S  # noqa: E402

_PINS = ("JOYSTICK_X", "JOYSTICK_Y", "TRIGGER_R")


def _board(*names):
    """Name these pins on the sim board, drop the rest; each pin's value starts at rest."""
    for n in _PINS:
        if hasattr(board, n):
            delattr(board, n)
    for n in names:
        setattr(board, n, n)
        VALUES[n] = 0 if n.startswith("TRIGGER") else 32768


def _pad(spec="", *names):
    _board(*(names or ("JOYSTICK_X", "JOYSTICK_Y")))
    return S.StickPad(S.parse_recipe(spec))


def test_scale_axis_deadzone_and_rails():
    assert S._scale(500, 500, 50, 1000) == 0
    assert S._scale(550, 500, 50, 1000) == 0          # the deadzone's edge still reads 0
    assert S._scale(1000, 500, 50, 1000) == 127
    assert S._scale(0, 500, 50, 1000) == -127
    assert S._scale(775, 500, 50, 1000) == 63         # half way from the edge to the rail
    assert S._scale(225, 500, 50, 1000) == -63        # the same on the low side
    last = -128
    for v in range(0, 1001, 10):                          # monotonic, no step at the edge
        a = S._scale(v, 500, 50, 1000)
        assert a >= last and abs(a - last) <= 3, (v, a, last)
        last = a


def test_centre_is_measured_so_an_offset_rest_reads_zero():
    _board("JOYSTICK_X", "JOYSTICK_Y")
    VALUES["JOYSTICK_X"] = 37204                          # a stick resting 13.5 % right of centre
    pad = S.StickPad(S.parse_recipe(""))
    assert pad.read() == 0 and pad.axis(I.LX) == 0
    VALUES["JOYSTICK_X"] = 65535
    pad.read()
    assert pad.axis(I.LX) == 127
    VALUES["JOYSTICK_X"] = 0
    pad.read()
    assert pad.axis(I.LX) == -127


def test_directions_engage_and_release_on_two_thresholds():
    pad = _pad()
    assert pad.mapped == I.UP | I.DOWN | I.LEFT | I.RIGHT
    VALUES["JOYSTICK_X"] = 32768 + 22000                  # about 55 % of the travel past the deadzone
    assert pad.read() == I.RIGHT
    VALUES["JOYSTICK_X"] = 32768 + 17000                  # under on, over off: still held
    assert pad.read() == I.RIGHT
    VALUES["JOYSTICK_X"] = 32768 + 12000                  # under off: released
    assert pad.read() == 0
    VALUES["JOYSTICK_Y"] = 0
    assert pad.read() == I.UP and pad.axis(I.LY) == -127


def test_invert_and_own_thresholds():
    pad = _pad("invy=1 dead=0 on=20 off=10")
    VALUES["JOYSTICK_Y"] = 0
    assert pad.read() == I.DOWN and pad.axis(I.LY) == 127


def test_trigger_is_r2_and_reads_from_zero():
    pad = _pad("", "JOYSTICK_X", "JOYSTICK_Y", "TRIGGER_R")
    assert pad.mapped & I.R2
    assert pad.read() == 0 and pad.axis(I.RT) == 0
    VALUES["TRIGGER_R"] = 65535
    assert pad.read() == I.R2 and pad.axis(I.RT) == 127
    assert pad.axis(I.LT) == 0                            # no left trigger on this board


def test_recipe_errors():
    for bad in ("wobble=1", "on=30 off=40"):
        try:
            S.parse_recipe(bad)
            assert False, bad
        except ValueError:
            pass
    _board()
    try:
        S.StickPad(S.parse_recipe(""))                    # no stick pins at all
        assert False
    except ValueError:
        pass
    try:
        S.StickPad(S.parse_recipe("x=NOPE"))              # a named pin that is not there
        assert False
    except ValueError:
        pass


def test_buttons_axis_reads_the_stick():
    pad = _pad()
    b = I.Buttons(sources=[pad])
    VALUES["JOYSTICK_X"] = 32768 + 8000                   # past the deadzone, short of a direction
    b.poll()
    assert 0 < b.axis(I.LX) < 64 and not b.is_pressed(I.RIGHT)
    assert b.axis() == b.axis(I.LX)                       # LX is the default


class _Src:
    mapped = I.ALL

    def __init__(self, mask=0, axes=None):
        self.mask = mask
        if axes is not None:
            self.axis = lambda n: axes.get(n, 0)

    def read(self):
        return self.mask


def test_buttons_axis_follows_the_dpad_when_no_stick_moves():
    b = I.Buttons(sources=[src := _Src()])
    src.mask = I.LEFT | I.DOWN | I.L2
    b.poll()
    assert (b.axis(I.LX), b.axis(I.LY), b.axis(I.LT), b.axis(I.RT)) == (-127, 127, 127, 0)
    assert b.axis(I.RX) == 0                              # no button stands in for the right stick
    src.mask = 0
    b.poll()
    assert b.axis(I.LX) == 0


def test_buttons_axis_takes_the_source_pushed_furthest():
    b = I.Buttons(sources=[_Src(axes={I.LX: 30}), _Src(axes={I.LX: -90}), _Src(I.RIGHT)])
    b.poll()
    assert b.axis(I.LX) == -90                            # an analogue reading beats the D-pad


def test_buttons_attaches_a_stick_the_board_names():
    _board("JOYSTICK_X", "JOYSTICK_Y")
    b = I.Buttons(profile=(), prefer_keypad=False, usb=False)
    assert any(isinstance(s, S.StickPad) for s in b._sources)
    assert b.has(I.LEFT)
    os.environ["PICOGAME_STICKPAD"] = "0"
    try:
        b = I.Buttons(profile=(), prefer_keypad=False, usb=False)
        assert not any(isinstance(s, S.StickPad) for s in b._sources)
    finally:
        del os.environ["PICOGAME_STICKPAD"]
    _board()
    b = I.Buttons(profile=(), prefer_keypad=False, usb=False)
    assert not any(isinstance(s, S.StickPad) for s in b._sources)


def test_buttons_deinit_releases_the_stick_it_attached():
    # A launcher rebuilds Buttons in the same program: the stick's pins must be free again.
    _board("JOYSTICK_X", "JOYSTICK_Y")
    b = I.Buttons(profile=(), prefer_keypad=False, usb=False)
    pad = next(s for s in b._sources if isinstance(s, S.StickPad))
    ins = [e[0] for e in pad._ins]
    b.deinit()
    assert [a.deinits for a in ins] == [1, 1]
    b.deinit()                                            # idempotent
    assert [a.deinits for a in ins] == [1, 1]
    own = S.StickPad(S.parse_recipe(""))                  # a source the game owns is only dropped
    b = I.Buttons(sources=[own])
    b.deinit()
    assert all(e[0].deinits == 0 for e in own._ins)


def test_zz_restore_the_sim():
    # last in this file (tests run in name order): leave no fake ADC or stick pins for other modules
    _board()
    sys.modules.pop("analogio", None)
    sys.modules.pop("picogame_stickpad", None)
