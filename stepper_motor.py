# Name: Jeppe Nielsen
# Email: jepni26@student.sdu.dk

from machine import Pin, PWM
import time

class StepperMotor:
    def __init__(self, pins, pwm_pct, frequency):
        self.step_index = 0
        self.total_steps = 0
        self.pwm_pct = pwm_pct # assign parameters to object via .self
        self.pins = pins
        self.outputs = [] # Instantiate self.outputs (the list of output pins and their frequencies)

        for pin in self.pins: # For every pin:
            output = PWM(Pin(pin)) # Make output pin PWM
            output.freq(frequency) # Set frequency of pin to given value
            output.duty_u16(0) # Set duty cycle of pin to 0
            self.outputs.append(output) # Add pin to final list

        # Store each step sequence under a separate mode name.
        p = self.pwm_pct # assign pwm_pct to p to make sequence tables more readable

        self.step_sequences = {
            "full": [
                [p, p, 0, 0],
                [0, p, p, 0],
                [0, 0, p, p],
                [p, 0, 0, p],
            ]
        }

        for sequence in self.step_sequences:
            self.step_sequences[sequence] = [
                [int(p * 65535) for p in step] for step in self.step_sequences[sequence]
            ]

        self.step_sequence = self.step_sequences["full"] # make default mode full-step

    def stop(self): # Function to stop all outputs
        for pin in self.outputs:
            pin.duty_u16(0) # Set duty cycle of every pin to 0         

    def set_step(self, step): # Function to set the step sequence directly
            for pin, duty in zip(self.outputs, step): # for every pin:
                pin.duty_u16(duty) # apply pwm value to pin

    def step(self, direction): # Function to step the motor a single step in a given direction
        self.step_index = (self.step_index + direction) % len(self.step_sequence)
        self.set_step(self.step_sequence[self.step_index])
        self.total_steps += 1
