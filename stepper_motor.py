"""Én motor med fire spoler. Timeren kalder tik 4000 gange i sekundet."""
from machine import Pin, PWM


class StepperMotor:
    def __init__(self, pins, pwm_pct, frequency=40000):
        if len(pins) != 4 or not 0 < pwm_pct <= 0.20:
            raise ValueError("Brug fire pinde og højst 0.20 (20 %) PWM")
        self.outputs = []
        # Fuldstep. Hver kolonne svarer til én pind i pins.
        p = round(pwm_pct * 65535)
        self.step_sequence = [
            [p, p, 0, 0],
            [0, p, p, 0],
            [0, 0, p, p],
            [p, 0, 0, p],
        ]
        self.fase = 0
        self.step = 0
        self.fart = 0
        self.taeller = 0
        try:
            for nr in pins:
                output = PWM(Pin(nr, Pin.OUT, value=0), freq=frequency, duty_u16=0)
                self.outputs.append(output)
        except BaseException:
            self.stop()
            raise

    def set_step(self, step):
        # Sluk først, så der aldrig er tre spoler tændt under skiftet.
        # Brug indeks, da zip() opretter nye objekter i timerafbrydelsen.
        for i in range(4):
            if step[i] == 0:
                self.outputs[i].duty_u16(0)
        for i in range(4):
            if step[i] != 0:
                self.outputs[i].duty_u16(step[i])

    def tik(self):
        # Ved 400 step/s skal motoren tage ét step for hvert tiende tik.
        self.taeller += self.fart
        if self.taeller < 4000:
            return
        self.taeller -= 4000

        self.fase = (self.fase + 1) % len(self.step_sequence)
        self.set_step(self.step_sequence[self.fase])
        self.step += 1

    def sluk(self):
        for output in self.outputs:
            output.duty_u16(0)

    def stop(self):
        self.sluk()
        for output in self.outputs:
            output.deinit()
