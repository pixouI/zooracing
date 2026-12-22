"""Start fra terminalen med import main og derefter main.koer()."""
from gyro import Gyro
from diff_drive import DiffDrive

LANGSIDE_CM = 55
DIAMETER_CM = 207
PWM_PROCENT = 20
DELAY_US = 2500       # Tid mellem step på det hurtigste hjul
GYRO_STYRKE = 0.01    # 1 grads fejl giver 1 procentpoint korrektion


def koer(omgange=1):
    if type(omgange) is not int or omgange < 1:
        raise ValueError("Vælg et positivt helt antal omgange")
    gyro = Gyro()
    try:
        bil = DiffDrive(gyro, PWM_PROCENT, DELAY_US, GYRO_STYRKE)
        try:
            for omgang in range(omgange):
                bil.ligeud(LANGSIDE_CM)
                bil.drej_hoejre(DIAMETER_CM)
                bil.ligeud(LANGSIDE_CM)
                bil.drej_hoejre(DIAMETER_CM)
        finally:
            bil.stop()
    finally:
        gyro.stop()
