"""BNO085 på GP20–22. Kun opstart og håndtest må vente på målinger."""
from machine import Pin, disable_irq, enable_irq
from math import atan2
from struct import pack
from time import ticks_ms, ticks_diff, ticks_add, sleep_ms

REPORT_MS = 20


def vinkelfejl(maal, maalt):
    # Fra 359° til 1° er der kun 2° mod højre.
    return (maal - maalt + 180) % 360 - 180


class Gyro:
    """Startretningen er 0°. Et højresving giver en positiv vinkel."""
    def __init__(self):
        print("Hold bilen stille i 3 sekunder")
        self.sensor = open_imu()
        try:
            self.nul = self.sensor.yaw_deg
            start = ticks_ms()
            antal = 0
            total = 0
            while ticks_diff(ticks_ms(), start) < 3000:
                ny = self.sensor.poll()
                self.tjek()
                if ny:
                    forskel = vinkelfejl(self.sensor.yaw_deg, self.nul)
                    if abs(forskel) > 2:
                        raise ValueError("Hold bilen stille under opstart")
                    total += forskel
                    antal += 1
                sleep_ms(1)
            if antal < 75:
                raise RuntimeError("For få gyromålinger")
            self.nul += total / antal
        except BaseException:
            self.stop()
            raise

    def tjek(self):
        if not self.sensor.fresh(55):
            raise RuntimeError(self.sensor.error or "Gyromåling for gammel eller ugyldig")

    def vinkel(self):
        self.sensor.poll()
        self.tjek()
        return (self.nul - self.sensor.yaw_deg) % 360

    def stop(self):
        self.sensor.close()


def test():
    """Vis vinklen i 10 sekunder uden at starte motorerne."""
    gyro = Gyro()
    try:
        for i in range(500):
            vinkel = gyro.vinkel()
            if i % 10 == 0:
                print(round(vinkel, 1))
            sleep_ms(20)
    finally:
        gyro.stop()


# Herunder er den eksisterende BNO085-driver, som læser sensorens datapakker.
class _AmbiguousIMU(RuntimeError):
    pass


def _s16(b, p):
    n = b[p] | (b[p + 1] << 8)
    return n - 65536 if n & 32768 else n


def _s32(b, p):
    top = b[p + 3]
    if top & 128:
        top -= 256
    return b[p] | (b[p + 1] << 8) | (b[p + 2] << 16) | (top << 24)


def _address(a, b):
    if a and b:
        raise _AmbiguousIMU("Flere IMU-adresser")
    if a:
        return 0x4A
    return 0x4B if b else None


class BNO085:
    def __init__(self, i2c, int_pin, address=0x4A):
        self.i2c, self.int_pin, self.address = i2c, int_pin, address
        self._rx, self._cargo = bytearray(24), bytearray(128)
        self.yaw_deg = 0.0
        self._hint = self.error = self._sample_ms = None
        self._enabled = self.ready = False
        self._boot = self._remaining = self.accuracy = 0
        self._report_seq = -1
        self._irq = int_pin.irq(handler=self._interrupt, trigger=Pin.IRQ_FALLING, hard=True)
        if not int_pin.value():
            self._interrupt(int_pin)

    def _interrupt(self, pin):
        # Gem kun første tidsstempel. Ingen I2C eller beregninger i afbrydelsen.
        if self._hint is None:
            self._hint = ticks_ms()

    def close(self):
        self.int_pin.irq(handler=None)
        self._hint = None
        self._enabled = self.ready = False

    def _fail(self, message):
        self.error, self.ready = message, False
        return False

    def _send(self, packet):
        try:
            if self.i2c.writeto(self.address, packet) != len(packet):
                return self._fail("IMU I2C short write")
        except OSError:
            return self._fail("IMU I2C write failed")
        return True

    def _enable(self, period_ms):
        # Én kommando på hver kanal, begge med sekvensnummer 0.
        # Kanal 2, Set Feature, Game Rotation Vector, interval i mikrosekunder.
        self._remaining = 0
        self._enabled = self._send(pack("<HBBBB3xI8x", 21, 2, 0, 0xFD, 8, period_ms * 1000))
        return self._enabled

    def begin(self, report_ms=REPORT_MS, timeout_ms=3000):
        """Tøm gamle pakker, afvent begge resetsvar og den første gyldige kurs."""
        if type(report_ms) is not int or not 10 <= report_ms <= 1000:
            raise ValueError("report_ms must be 10..1000")
        self.ready = self._enabled = False
        self.error = self._sample_ms = None
        self._report_seq, self.accuracy, self._remaining = -1, 0, 0
        start = ticks_ms()
        sent = rescan = checked = False
        while ticks_diff(ticks_ms(), start) < timeout_ms:
            if not sent and ticks_diff(ticks_ms(), start) >= 200:
                self._boot = self._remaining = 0
                if not self._send(b"\x05\x00\x01\x00\x01"):
                    return False
                sent = True
            try:
                if self.poll(starting=True) and self.fresh():
                    if ticks_diff(ticks_ms(), start) < timeout_ms:
                        return True
                    break
            except OSError:
                # Sensoren kan kortvarigt afvise læsning og skifte adresse ved reset.
                sleep_ms(10)
                rescan = sent and not checked
            if rescan and not self._boot:
                devices = self.i2c.scan()
                address = _address(0x4A in devices, 0x4B in devices)
                if address:
                    self.address, checked, rescan = address, True, False
            if self.error:
                return False
            if sent and self._boot == 3 and not self._enabled:
                if not self._enable(report_ms):
                    return False
            sleep_ms(1)
        return self._fail("Ingen gyrokurs" if self._enabled else "Intet IMU-reset. Tjek JP3/GP22")

    def poll(self, starting=False):
        """Læs højst 24 byte. Kun en ny, gyldig kurs giver True."""
        if self._hint is None or self.error or self.int_pin.value():
            return False
        state = disable_irq()
        try:
            stamp = self._hint
            self._hint = None
        finally:
            enable_irq(state)
        b = self._rx
        try:
            self.i2c.readfrom_into(self.address, b)
        except OSError:
            self._remaining = 0
            if starting and not self._enabled:
                if not self.int_pin.value():
                    self._interrupt(self.int_pin)
                raise
            return self._fail("IMU I2C read failed")

        # SHTP har en 4-byte header. Brug læsebufferen direkte for hele pakker.
        length = (b[0] | ((b[1] & 127) << 8)) - 4
        channel = b[2]
        if b[1] & 128:
            if (not self._remaining or length != self._remaining
                    or channel != self._channel or b[3] != self._next_seq):
                self._remaining = 0
                return False
        else:
            self._remaining = 0
            if not 1 <= channel <= 4 or not 0 < length <= len(self._cargo):
                return False
            if length <= 20:
                return self._decode(b, 4, length + 4, channel, stamp)
            self._count, self._channel, self._first_ms = 0, channel, stamp

        # Ved flere læsninger gælder tidspunktet for første fragment.
        count = min(20, length)
        for i in range(count):
            self._cargo[self._count + i] = b[4 + i]
        self._count += count
        self._remaining = length - count
        if self._remaining:
            self._next_seq = (b[3] + 1) & 255
            return False
        return self._decode(self._cargo, 0, self._count, channel, self._first_ms)

    def _decode(self, b, p, end, channel, stamp):
        if channel <= 2:
            # Reset på kanal 1 og initialisering på kanal 2 skal begge være modtaget.
            if channel == 1 and b[p] != 1:
                return False
            if channel == 2 and (end - p < 16 or b[p] != 0xF1 or b[p + 2] != 0x84):
                return False
            if self._enabled:
                return self._fail("IMU reset during use")
            if channel == 2 and b[p + 5]:
                return self._fail("IMU initialization failed")
            self._boot |= channel
            return False
        if not self._enabled:
            return False

        # Gennemgå hele pakken, men beregn kun vinklen for den nyeste måling.
        base = candidate = None
        latest, seq = self._sample_ms, self._report_seq
        now = ticks_ms()
        while p < end:
            kind = b[p]
            if kind in (0xFB, 0xFA) and p + 5 <= end:
                delta = _s32(b, p + 1)
                if kind == 0xFB:
                    base = None if delta == 0x7FFFFFFF else -delta
                elif base is not None:
                    base += delta
                p += 5
            elif kind in (2, 4) and p + 10 <= end:
                p += 10  # Kendt rapport uden kurs.
            elif kind == 8 and p + 12 <= end and base is not None:
                delay = ((b[p + 2] & 252) << 6) | b[p + 3]
                offset = (base + delay) // 10
                if b[p + 1] != seq and -1000 <= offset <= 1000:
                    sample = ticks_add(stamp, offset)
                    if ticks_diff(now, sample) >= 0 and (latest is None or ticks_diff(sample, latest) > 0):
                        candidate, latest, seq = p, sample, b[p + 1]
                p += 12
            else:
                return False
        if candidate is None:
            return False
        p = candidate
        self._report_seq, self.accuracy = seq, b[p + 2] & 3
        x, y = _s16(b, p + 4), _s16(b, p + 6)
        z, w = _s16(b, p + 8), _s16(b, p + 10)
        wx, yz = w*w + x*x, y*y + z*z
        # En enhedskvaternion i Q14 har kvadreret længde 2**28.
        self.ready = self.accuracy > 0 and 201326592 <= wx + yz <= 335544320
        if self.ready:
            self.yaw_deg = atan2(2*(w*z + x*y), wx - yz) * 57.29577951308232
            self._sample_ms = latest
        return self.ready

    def age_ms(self):
        return 1000000000 if self._sample_ms is None else ticks_diff(ticks_ms(), self._sample_ms)

    def fresh(self, max_age_ms=150):
        return self.ready and 0 <= ticks_diff(ticks_ms(), self._sample_ms) <= max_age_ms


def _bus(timeout=10000):
    from machine import I2C
    return I2C(0, sda=Pin(20), scl=Pin(21), freq=400000, timeout=timeout)


def _connect(bus, address):
    return BNO085(bus, Pin(22, Pin.IN, Pin.PULL_UP), address)


def open_imu(report_ms=REPORT_MS):
    bus = _bus()
    sleep_ms(500)
    devices = bus.scan()
    address = _address(0x4A in devices, 0x4B in devices)
    if not address:
        raise RuntimeError("BNO085 ikke fundet")
    imu = _connect(bus, address)
    try:
        if not imu.begin(report_ms):
            raise RuntimeError(imu.error)
        return imu
    except BaseException:
        imu.close()
        raise


