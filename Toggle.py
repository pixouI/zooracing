from machine import Pin, PWM
import time

MAGNET_PIN = 16
FULD_KRAFT = 65535
HOLDE_KRAFT = 40000
GRIBE_TID_MS = 500

magnet = PWM(Pin(MAGNET_PIN))
magnet.freq(1000)
magnet.duty_u16(0)

magnet = None
magnet_tændt = False          # husker tilstanden

def toggle_magnet():
    global magnet_tændt, magnet

    if not magnet_tændt:
        # TÆND: fuld kraft, derefter holdekraft
        magnet = PWM(Pin(MAGNET_PIN))
        magnet.freq(1000)
        
        magnet.duty_u16(FULD_KRAFT)
        time.sleep_ms(GRIBE_TID_MS)
        magnet.duty_u16(HOLDE_KRAFT)
        magnet_tændt = True
    else:
        # SLUK: stop PWM og træk pinnen aktivt lav
        magnet.deinit()
        Pin(MAGNET_PIN, Pin.OUT).value(0)
        magnet_tændt = False

def nulstil_magnet():
    # Sikker slukning, hvis programmet afbrydes
    global magnet_tændt
    try:
        magnet.deinit()
    except:
        pass
    Pin(MAGNET_PIN, Pin.OUT).value(0)
    magnet_tændt = False

