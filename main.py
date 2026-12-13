# Name: Jeppe Nielsen
# Email: jepni26@student.sdu.dk

from stepper_motor import StepperMotor
from diff_drive import DiffDrive
from p_controller import PID
from time import sleep_us
from machine import ADC
from enum import Enum

"""tuner"""
pwm = 0.40 # Set duty cycle of pins
delay = 800 # Set delay between steps
Kp = 1
pidDelay = 800

# The main function that users control the motor from by importing the StepperMotor class. 
motor1 = StepperMotor([0, 1, 2, 3], pwm_pct=pwm, frequency=25_000) # Set duty cycle and frequency of pins.     
motor2 = StepperMotor([4, 5, 6, 7], pwm_pct=pwm, frequency=25_000) 
pid = PID(Kp = Kp, sensor1 = ADC(26), sensor2 = ADC(27), sensor3 = ADC(28), sensor4 = ADC(29),sensor5 = ADC(30))
robot = DiffDrive(motor1, motor2, pid, pidDelay = pidDelay) # Create a differential drive object with the two motors
robot.driveInit() # Initialize the differential drive

class Cmd(Enum):
    Straight = 0,
    Right = 1,
    Left = 2,
    Back = 3


commands1 = [Cmd.Straight, Cmd.Right, Cmd.Straight,Cmd.Back ]

commands2 = [Cmd.Straight, Cmd.Right, Cmd.Right, Cmd.Back, Cmd.Left]

commands3 = [Cmd.Left, Cmd.Straight, Cmd.Straight, Cmd.Right, Cmd.Back]

commands=commands1

def run_cmd(cmd: Cmd):
    match cmd:
        case Cmd.Straight: 
            # Kør 10 cm frem
            robot.driverdriver()
            pass
        case Cmd.Right:
            # Drej til venstre
            robot.rightrotate(100)
            pass
        case Cmd.Left:
            robot.leftrotate(100)
            # Drej til Højre
            pass
        case Cmd.Back:
            # Drej til venstre
            robot.backrotate(100)

sensorData = pid.getSensorVals()

try:
    while (True): # Loop to keep motors running
        robot.driverdriver()
        
        if(sensorData[0] > 25000 or sensorData[4] > 25000 ):
            cmd = commands1.pop(0)
            run_cmd(cmd)
        
finally:
    motor1.stop() # Stop motors when program is interrupted
    motor2.stop()