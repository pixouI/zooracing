"""Step fortæller hvor langt bilen har kørt. Gyroen fortæller hvor den peger."""
from math import pi
from gyro import vinkelfejl
from stepper_motor import StepperMotor
from machine import Timer, disable_irq, enable_irq
from time import ticks_us, ticks_diff, sleep_us

SPORVIDDE_CM = 26
CM_PR_STEP = pi * 8.5 / 200  # Hjuldiameter 8,5 cm og 200 step pr. omdrejning


class DiffDrive:
    def __init__(self, gyro, pwm, delay, styrke):
        if not (0 < pwm <= 20 and 1000 <= delay <= 4000 and 0 <= styrke <= 0.1):
            raise ValueError("Tjek PWM, delay og gyrostyrke")
        self.gyro = gyro
        self.fart = 1000000 / delay
        self.styrke = styrke
        self.kurs = 0
        self.maal_cm = 0
        self.fejl = False
        self.timer = Timer(-1)
        pwm_pct = pwm / 100  # StepperMotor bruger 0.20 for 20 %.
        self.venstre = StepperMotor([0, 1, 2, 3], pwm_pct)
        self.hoejre = None
        try:
            self.hoejre = StepperMotor([4, 5, 6, 7], pwm_pct)
            self.senest = ticks_us()
            self.timer.init(freq=4000, mode=Timer.PERIODIC, callback=self.tik, hard=True)
        except BaseException:
            self.stop()
            raise

    def ligeud(self, cm):
        self.koer_stykke(cm, 0, 0)

    def drej_hoejre(self, diameter):
        if diameter <= SPORVIDDE_CM:
            raise ValueError("Diameteren skal være større end sporvidden")
        # Inderhjulet kører en kortere vej i halvcirklen.
        forhold = (diameter - SPORVIDDE_CM) / (diameter + SPORVIDDE_CM)
        self.koer_stykke(pi * diameter / 2, 180, 1 - forhold)

    def koer_stykke(self, cm, grader, drejning):
        if not 0 <= cm < float("inf"):
            raise ValueError("Ugyldig afstand")
        start_tid = ticks_us()
        start = self.maal_cm
        self.maal_cm += cm
        sidste_vinkel = self.gyro.vinkel()
        sidste_skift = ticks_us()
        while True:
            afstand = (self.venstre.step + self.hoejre.step) * CM_PR_STEP / 2
            if ticks_diff(ticks_us(), start_tid) > 30000000:
                raise RuntimeError("Samme banestykke i over 30 sekunder")
            if afstand >= self.maal_cm:
                break

            # Halvvejs gennem en halvcirkel skal bilen have drejet 90°.
            andel = (afstand - start) / cm
            maal = self.kurs + grader * andel
            vinkel = self.gyro.vinkel()
            fejl = vinkelfejl(maal, vinkel)
            rettelse = max(-0.05, min(0.05, fejl * self.styrke))

            if abs(vinkelfejl(vinkel, sidste_vinkel)) >= 0.5:
                sidste_vinkel = vinkel
                sidste_skift = ticks_us()
            if grader and ticks_diff(ticks_us(), sidste_skift) > 1000000:
                raise RuntimeError("Ingen drejning målt i svinget")
            self.styr(drejning + rettelse)
            sleep_us(2000)
        self.kurs = (self.kurs + grader) % 360

    def styr(self, drej):
        # Positivt tal sænker højre hjul. Negativt tal sænker venstre.
        venstre = round(self.fart * (1 + min(0, drej)))
        hoejre = round(self.fart * (1 - max(0, drej)))
        state = disable_irq()
        try:
            if self.fejl or ticks_diff(ticks_us(), self.senest) >= 40000:
                raise RuntimeError("Styringen kom for sent")
            self.venstre.fart = venstre
            self.hoejre.fart = hoejre
            self.senest = ticks_us()
        finally:
            enable_irq(state)

    def tik(self, timer):
        # Sluk begge motorer hvis styringen hænger i 40 ms.
        if self.fejl:
            return
        try:
            if ticks_diff(ticks_us(), self.senest) < 40000:
                self.venstre.tik()
                self.hoejre.tik()
                return
        except BaseException:
            pass
        self.fejl = True
        self.venstre.sluk()
        self.hoejre.sluk()

    def stop(self):
        self.fejl = True
        self.timer.deinit()
        self.venstre.stop()
        if self.hoejre is not None:
            self.hoejre.stop()
