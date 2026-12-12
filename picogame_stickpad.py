# picogame stickpad: analogue sticks and triggers on the board's own ADC pins (a PyGamer's thumbstick,
# a game controller in the CP Desktop Lab) as a Buttons SOURCE. Past a threshold the left stick is the
# D-pad and a trigger is L2/R2, so games need no changes; Buttons.axis() reads how far they are pushed.
# Same shape as picogame_i2cpad and picogame_tiltpad: one driver and a recipe, no library per board.
#
# ON by itself when the board names JOYSTICK_X and JOYSTICK_Y, since a stick wired under those names is
# there to steer. settings.toml changes or stops that:
#   PICOGAME_STICKPAD = "0"                                # off
#   PICOGAME_STICKPAD = "x=A0 y=A1 invy=1"                 # other pins, Y the other way round
#   PICOGAME_STICKPAD = "dead=15 on=60 off=45"             # the board's pins, other thresholds
#
# RECIPE tokens (space separated):
#   x= y=        the left stick's pins (default JOYSTICK_X, JOYSTICK_Y)
#   rx= ry=      a right stick, axis() only (default JOYSTICK2_X, JOYSTICK2_Y when the board has them)
#   lt= rt=      triggers that read low when released, L2/R2 (default TRIGGER_L, TRIGGER_R if present)
#   dead=12      the deadzone, percent of the way from the centre to the rail: axis() reads 0 inside it
#   on=50        percent of axis()'s full scale at which a direction (or L2/R2) engages ...
#   off=35       ... and releases: two thresholds, so a thumb resting near one does not chatter
#   invx=1 invy=1   flip a stick's axis (by default a low reading is left and up)
#
# A stick's CENTRE is measured at attach rather than assumed: a stick resting a little off centre would
# otherwise hold a direction down forever. Each pin costs one ADC read per poll.

import picogame_input as _pi


def _scale(v, mid, dead, full):
    """A raw reading -> -127..127 around a measured centre `mid`: 0 within +/-`dead`, then a straight
    line from the deadzone's edge to the rail (0 or `full`) on each side, since the centre is rarely
    mid-range."""
    if v > mid + dead:
        r = full - mid - dead
        return min(127, (v - mid - dead) * 127 // r) if r > 0 else 127
    if v < mid - dead:
        r = mid - dead
        return -min(127, (mid - dead - v) * 127 // r) if r > 0 else -127
    return 0

# recipe key -> (default board pin, axis index, low button, high button)
_KEYS = {
    "x": ("JOYSTICK_X", _pi.LX, _pi.LEFT, _pi.RIGHT),
    "y": ("JOYSTICK_Y", _pi.LY, _pi.UP, _pi.DOWN),
    "rx": ("JOYSTICK2_X", _pi.RX, 0, 0),
    "ry": ("JOYSTICK2_Y", _pi.RY, 0, 0),
    "lt": ("TRIGGER_L", _pi.LT, 0, _pi.L2),
    "rt": ("TRIGGER_R", _pi.RT, 0, _pi.R2),
}


def parse_recipe(text):
    """A PICOGAME_STICKPAD value -> recipe dict. Pins stay names until attach. Raises ValueError."""
    r = {"pins": {}, "dead": 12, "on": 50, "off": 35, "invx": False, "invy": False}
    for tok in str(text).split():
        key, _, val = tok.partition("=")
        if key in _KEYS:
            r["pins"][key] = val
        elif key in ("dead", "on", "off"):
            r[key] = int(val)
        elif key in ("invx", "invy"):
            r[key] = val != "0"
        else:
            raise ValueError("stickpad: unknown token " + tok)
    if r["off"] >= r["on"]:
        raise ValueError("stickpad: off must be below on (it is the release threshold)")
    return r


class StickPad:
    """Analogue sticks and triggers as a picogame button source. `read()` -> logical bitmask."""

    def __init__(self, recipe):
        import analogio
        self._ins = []
        self.mapped = 0
        on, off = recipe["on"], recipe["off"]
        self._on = on * 127 // 100
        self._off = off * 127 // 100
        for key, (default, idx, lo, hi) in _KEYS.items():
            name = recipe["pins"].get(key)
            pin = _pi._resolve_pin(name if name else default)
            if pin is None:
                if name:
                    raise ValueError("stickpad: pin %r not found on this board" % name)
                continue
            a = analogio.AnalogIn(pin)
            if idx >= _pi.LT:                            # a trigger rests at 0
                mid, dead = 0, recipe["dead"] * 65535 // 100
            else:
                mid, dead = self._centre(a), recipe["dead"] * 32768 // 100
            inv = recipe["invx"] if idx in (_pi.LX, _pi.RX) else \
                recipe["invy"] if idx in (_pi.LY, _pi.RY) else False
            self._ins.append((a, idx, lo, hi, mid, dead, -1 if inv else 1))
            self.mapped |= lo | hi
        if not self._ins:
            raise ValueError("stickpad: no stick pins on this board")
        self._aval = [0] * 6
        self._state = 0                                  # held across reads for the hysteresis

    @staticmethod
    def _centre(a):
        acc = 0
        for _ in range(8):
            acc += a.value
        return acc >> 3

    def read(self):
        """Current logical bitmask; also updates what axis() reports."""
        st = self._state
        on = self._on
        off = self._off
        av = self._aval
        for a, idx, lo, hi, mid, dead, sign in self._ins:
            v = sign * _scale(a.value, mid, dead, 65535)
            av[idx] = v
            if hi:
                if st & hi:
                    if v < off:
                        st &= ~hi
                elif v > on:
                    st = (st | hi) & ~lo
            if lo:
                if st & lo:
                    if -v < off:
                        st &= ~lo
                elif -v > on:
                    st = (st | lo) & ~hi
        self._state = st
        return st

    def axis(self, n):
        """Axis n (picogame_input.LX ... RT) from the last read(), 0 for one this pad lacks."""
        return self._aval[n] if 0 <= n < 6 else 0

    def deinit(self):
        for entry in self._ins:
            entry[0].deinit()
        self._ins = []


def attach(spec):
    """The pad for a PICOGAME_STICKPAD value ("" = the board's own pins). Used by
    picogame_input.Buttons; returns a list, like picogame_i2cpad.attach."""
    return [StickPad(parse_recipe(spec))]
