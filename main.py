# Name: Jeppe Nielsen
# Email: jepni26@student.sdu.dk

from stepper_motor import StepperMotor
from diff_drive import DiffDrive
from p_controller import PID
from time import sleep_us
from machine import ADC
from navigation import Navigation, STOPPED

"""tuner"""
pwm = 0.50 # Set duty cycle of pins
delay = 700 # Set delay between steps
Kp = 1.08
Kd = 0.01
pidDelay = 1000

# The main function that users control the motor from by importing the StepperMotor class. 
motor1 = StepperMotor([0, 1, 2, 3], pwm_pct=pwm, frequency=25_000) # Set duty cycle and frequency of pins.     
motor2 = StepperMotor([4, 5, 6, 7], pwm_pct=pwm, frequency=25_000) 
pid = PID(Kp = Kp, Kd = Kd, sensor1 = ADC(26)) # Create a PID object with the given parameters
robot = DiffDrive(motor1, motor2, pid, pidDelay = pidDelay) # Create a differential drive object with the two motors
navigation = Navigation()

try:
    robot.driveInit()  # Starter PID-traaden (den ejer multiplexeren).
    last_sensor_frame = None
    while True:
        # Genbrug PID-traadens seneste sensorsaet. Laes IKKE multiplexeren to steder.
        sensor_frame = getattr(pid, "sensorData", None)
        new_reading = sensor_frame if sensor_frame is not last_sensor_frame else None
        last_sensor_frame = sensor_frame

        mode = navigation.update(motor1.total_steps, motor2.total_steps, new_reading)
        if mode == STOPPED:
            break
        robot.driverdriver(mode)
        sleep_us(delay)
finally:
    robot.pidRunning = False
    motor1.stop()
    motor2.stop()
