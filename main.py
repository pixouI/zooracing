# Name: Jeppe Nielsen
# Email: jepni26@student.sdu.dk

from stepper_motor import StepperMotor
from diff_drive import DiffDrive
from p_controller import PID
from time import sleep_us
from machine import ADC

"""tuner"""
pwm = 0.40 # Set duty cycle of pins
delay = 800 # Set delay between steps
Kp = 1
pidDelay = 800

# The main function that users control the motor from by importing the StepperMotor class. 
motor1 = StepperMotor([0, 1, 2, 3], pwm_pct=pwm, frequency=25_000) # Set duty cycle and frequency of pins.     
motor2 = StepperMotor([4, 5, 6, 7], pwm_pct=pwm, frequency=25_000) 
pid = PID(Kp = Kp, sensor1 = ADC(26), sensor2 = ADC(27), sensor3 = ADC(28))
robot = DiffDrive(motor1, motor2, pid, pidDelay = pidDelay) # Create a differential drive object with the two motors
robot.driveInit() # Initialize the differential drive

try:
    while (True): # Loop to keep motors running
        robot.driverdriver() # Set speeds for both motors
        sleep_us(delay)
finally:
    motor1.stop() # Stop motors when program is interrupted
    motor2.stop()