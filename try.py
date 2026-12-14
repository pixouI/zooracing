from machine import Pin, PWM
import time

# --- INDSTILLINGER ---
FULD_KRAFT = 65535      # 100% (5,0 V) til at gribe pakken
HOLDE_KRAFT = 40000    # Ca. 61% (ca. 3,0 V) til at holde pakken
GRIBE_TID_MS = 500      # 0,5 sekund på fuld kraft
TEST_HOLDE_TID = 5      # Antal sekunder testen holder pakken
# ---------------------

def sluk_magnet(pwm_obj):
    pwm_obj.deinit()                 # Sluk PWM
    Pin(16, Pin.IN, Pin.PULL_DOWN)   # Afbryd pinnen (som Stop-knappen) OG træk den ned til GND

magnet = PWM(Pin(16))
magnet.freq(18000)

try:
    print("Gør pakken klar under magneten...")
    time.sleep(2)

    print("1. GRIBER PAKKE")
    magnet.duty_u16(FULD_KRAFT)
    time.sleep_ms(GRIBE_TID_MS)

    print("2. HOLDER PAKKE")
    magnet.duty_u16(HOLDE_KRAFT)
    time.sleep(TEST_HOLDE_TID)

    print("3. SLIPPER PAKKE")
    sluk_magnet(magnet)
    print("Test færdig!")

except KeyboardInterrupt:
    sluk_magnet(magnet)
    print("Test afbrudt.")
