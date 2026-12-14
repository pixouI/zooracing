from machine import Pin, ADC
from time import sleep_us

WAITING_TIME = 1000  # 1 ms; 50 ms/kanal overser en kort startmarkering

class Multiplexer:
    def __init__(self, pins=(9, 10, 11), adc_pin=26):  # Virkede med (self, pins=(8, 9, 10), adc_pin="GP26")
        self.adc = ADC(Pin(adc_pin))
        self.select_pins = []

        for i in pins:
            output = Pin(i, Pin.OUT)
            self.select_pins.append(output)

    def select_channel(self, channel):
        if channel < 0 or channel > 7:
            raise ValueError("Invalid channel")

        for i in range(len(self.select_pins)):
            bit = (channel >> i) & 1
            self.select_pins[i].value(bit)

    def read_channel(self, channel):
        self.select_channel(channel)
        sleep_us(WAITING_TIME)

        self.adc.read_u16()
        sleep_us(1000)

        return self.adc.read_u16()

    def read_all(self):
        sensor_values = []
#        for i in range(5):
#            sensor_values.append(self.read_channel(i))

        sensor_values.append(self.read_channel(1))
        sensor_values.append(self.read_channel(4))
        sensor_values.append(self.read_channel(5))
        sensor_values.append(self.read_channel(2))
        sensor_values.append(self.read_channel(0))

        return sensor_values
