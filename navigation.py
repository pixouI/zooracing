"""Bane: foelg stregen, 4,6 m fra roed markering -> 1,5 m ligeud.

Genvejen ignorerer sensor-PD. Ved B: foelg stregen hvis den findes,
ellers soeg kort mod hoejre; stop hvis stregen stadig mangler.
"""

from math import pi

DIAMETER_WHEEL = 8.5                  # cm; beholdt fra din navigation.py
STEPS_ON_FULL_ROTATION = 200          # full-step
LENGHT_TRACK = 10.3                   # m, reference
LENGTH_TO_WHIP_OUT = 4.6             # m fra roed markering til A
LENGHT_BETWEEN_WHIP_OUT = 1.5        # m ligeud fra A til B

BLACK_THRESHOLD = 30000              # Juster efter dine faktiske maalinger
RED_GAP_MIN_M = 0.025                 # Roed tape ser hvid ud for IR-sensorerne
RED_GAP_MAX_M = 0.15
SEARCH_RIGHT_MAX_M = 0.15            # Hoejst 15 cm soegning efter B

FOLLOW_LINE = "FOLLOW_LINE"
SHORTCUT = "SHORTCUT"
CHECK_LINE = "CHECK_LINE"
SEARCH_RIGHT = "SEARCH_RIGHT"
STOPPED = "STOPPED"


class Navigation:
    def __init__(self):
        self.steps_per_meter = STEPS_ON_FULL_ROTATION * 100.0 / (pi * DIAMETER_WHEEL)
        self.state = FOLLOW_LINE
        self.marker_origin = None
        self.shortcut_done = False
        self.shortcut_origin = None
        self.search_origin = None
        self.black_center_samples = 0
        self.gap_origin = None
        self.gap_armed = False
        self.reacquire_samples = 0
        self.last_marker = -1e20
        self.line_loss_origin = None

    def update(self, left_steps, right_steps, sensor_values=None):
        # Kun KOMMANDEREDE steps: uden encodere er afstanden et estimat.
        distance = (left_steps + right_steps) / 2.0

        if self.state == STOPPED:
            return self.state

        if self.state == SHORTCUT:
            if distance - self.shortcut_origin >= LENGHT_BETWEEN_WHIP_OUT * self.steps_per_meter:
                self.state = CHECK_LINE
            return self.state

        if self.state == CHECK_LINE:
            if sensor_values is not None:
                if any(value > BLACK_THRESHOLD for value in sensor_values):
                    self.state = FOLLOW_LINE
                    self.gap_origin = None
                    self.black_center_samples = 0
                else:
                    self.search_origin = distance
                    self.state = SEARCH_RIGHT
            return self.state

        if self.state == SEARCH_RIGHT:
            if distance - self.search_origin >= SEARCH_RIGHT_MAX_M * self.steps_per_meter:
                self.state = STOPPED
            elif sensor_values is not None and any(value > BLACK_THRESHOLD for value in sensor_values):
                # Ogsaa hvis yderste HOEJRE sensor opdager stregen foerst.
                self.state = FOLLOW_LINE
                self.gap_origin = None
                self.black_center_samples = 0
            return self.state

        # FOLLOW_LINE: Se efter den brede roede markering (et kort hvidt hul).
        if sensor_values is not None:
            black = [value > BLACK_THRESHOLD for value in sensor_values]
            any_black = any(black)
            if any_black:
                if self.gap_origin is not None:
                    gap_m = (distance - self.gap_origin) / self.steps_per_meter
                    if (self.gap_armed and RED_GAP_MIN_M <= gap_m <= RED_GAP_MAX_M
                            and distance - self.last_marker >= 5.0 * self.steps_per_meter):
                        # Begynd taelling ved forreste kant af den roede markering.
                        self.marker_origin = self.gap_origin
                        self.last_marker = self.gap_origin
                        self.shortcut_done = False
                    self.gap_origin = None
                    self.gap_armed = False
                self.black_center_samples = self.black_center_samples + 1 if black[2] else 0
                self.line_loss_origin = None
            else:
                if self.gap_origin is None:
                    self.gap_origin = distance
                    self.gap_armed = self.black_center_samples >= 2
                self.black_center_samples = 0
                if self.line_loss_origin is None:
                    self.line_loss_origin = distance
                elif distance - self.line_loss_origin >= 0.20 * self.steps_per_meter:
                    self.state = STOPPED  # Langvarigt linjetab, ikke en roed markering.

        if (self.marker_origin is not None and not self.shortcut_done
                and distance - self.marker_origin >= LENGTH_TO_WHIP_OUT * self.steps_per_meter):
            self.state = SHORTCUT
            self.shortcut_origin = distance
            self.shortcut_done = True
        return self.state
