
from stepper_motor import StepperMotor
from diff_drive import DiffDrive
from p_controller import PID
from time import sleep_us


"""tuner"""
pwm = 0.10 # Set duty cycle of pins
delay = 10000 # Set delay between steps
Kp = 1
Kd = 0
pidDelay = 800


THRESHOLD = 15000   # Sensorværdi der tæller som "jeg ser en markering"
TURN_STEPS = 135    # Antal steps for et 90 graders sving (justér ved test)
TURN_DELAY = 15000    # Pause mellem steps under sving (us)
CLEAR_STEPS = 100
FORWARDSTEPS = 200
SEEN_LOOPS = 2

# The main function that users control the motor from by importing the StepperMotor class. 
motor1 = StepperMotor([0, 1, 2, 3], pwm_pct=pwm, frequency=25_000) # Set duty cycle and frequency of pins.     
motor2 = StepperMotor([4, 5, 6, 7], pwm_pct=pwm, frequency=25_000) 
pid = PID(Kp = Kp, Kd = Kd)
robot = DiffDrive(motor1, motor2, pid, pidDelay = pidDelay) # Create a differential drive object with the two motors
robot.driveInit() # Initialize the differential drive

Straight = 0
Right = 1
Left = 2
Back = 3
Stop = 4


commands1 = [Straight, Right, Straight, Left, Right, Stop, Back]


commands= list(commands1)

def rotate(steps, direction):
    """Drejer på stedet: motorerne kører modsat hinanden.
    direction = 1 eller -1 (byt om hvis den drejer den forkerte vej)."""
    motor1.step_index = robot.phase1
    motor2.step_index = robot.phase2
    for _ in range(steps):
        motor1.step(direction)
        motor2.step(-direction)
        sleep_us(TURN_DELAY)
    # Synkroniser DiffDrive med motorernes nye position,
    # så den ikke hopper tilbage i en gammel fase bagefter
    robot.phase1 = motor1.step_index
    robot.phase2 = motor2.step_index
    robot.motor1_accumulator = 0
    robot.motor2_accumulator = 0

def forward(n):
    for _ in range(n):
        robot.driverdriver()
        sleep_us(delay)


def run_cmd(cmd):
    robot.usePid = False    

    if cmd == Straight:
        pass                       # Loopet kører allerede ligeud
    elif cmd == Right:
        forward(FORWARDSTEPS)
        rotate(TURN_STEPS, 1)
    elif cmd == Left:
        forward(FORWARDSTEPS)
        rotate(TURN_STEPS, -1)
    elif cmd == Back:
        rotate(TURN_STEPS,-TURN_STEPS)
    elif cmd == Stop:
        print("STOPPING")
        robot.stop()
        while True: pass # Infinite loop

    forward(CLEAR_STEPS)
    robot.usePid = True


# ---------------- Hovedloop ----------------

count = 0

try:
    while True:
        robot.driverdriver()       # Kør ligeud (PID retter løbende til)
        sleep_us(delay)

        s = pid.sensorData         # Nyeste værdier fra PID-tråden

        if (s[0] > THRESHOLD or s[4] > THRESHOLD):
            count += 1

        # Udfør kun kommandoen første gang markeringen opdages
        if count > SEEN_LOOPS:
            cmd = commands.pop(0)
            print(f"Running cmd: {cmd}")
            run_cmd(cmd)
            count = 0

finally:
    robot.pidRunning = False       # Stop PID-tråden
    motor1.stop()
    motor2.stop()