from stepper_motor import StepperMotor
from difff_drive import DiffDrive
from p_controller import PID
from time import sleep_us,sleep_ms
from machine import Pin, PWM
import time 


"""tuner"""
pwm = 0.25 # Set duty cycle of pins
delay = 6500 # Set delay between steps
Kp = 1
Kd = 0
pidDelay = 800


THRESHOLD = 15000   # Sensorværdi der tæller som "jeg ser en markering"
TURN_STEPS = 135    # Antal steps for et 90 graders sving (justér ved test)
TURN_DELAY = 8000    # Pause mellem steps under sving (us)
CLEAR_STEPS = 75
FORWARDSTEPS = 200
HALFTURN = 80
HHALFTURN = 40
BACKWARDSTEPS = 150
SEEN_LOOPS = 30
SMALLFORWARDSTEPS = 75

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
EkstraBack = 9
Stop = 4
Halfleft = 5
HHalfleft = 7
Halfright = 6
HHalfright = 8
EkstraStop = 10
Stoppush = 11

commands1 = [Straight,Straight,Straight,Right,Straight,Straight,Stop,Right,Straight,Straight,Straight,Right,Right,Stoppush,Left,Straight,Straight,Left,Stop,Right,Straight,Straight,Straight,Straight,Right,Stoppush,EkstraStop,Left,Straight,Straight,Straight,Left,Stop,Straight,Straight,Right,Left,Straight,Stoppush,Straight,Right,Left,Straight,Straight,Stop,Straight,Straight,Right,Left,Right,Right,Stoppush,Right,Halfright,Left,Halfleft,Stop,Right,Halfright,Halfleft,Straight,Straight,Stoppush,Straight,Straight,Halfright,Left,Halfleft,Stop,Right,Right,Halfright,Stoppush,Halfleft,Left,Left,Stop,Left,Left,HHalfleft,Stoppush,Halfright,Right,Right,Stop,Left,Left,Halfright,Halfright,Right,Stoppush,Left,Halfleft,Halfleft,Right,Right,Stop,Right,Halfleft,Right,Left,Right,Left,Stoppush]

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


MAGNET_PIN = 14
FULD_KRAFT = 65535 # 100% (6V) til at gribe pakken
HOLDE_KRAFT = 48000 # Ca. 73%
GRIBE_TID_MS = 1000 # Hvor mange ms den giver fuld kraft (500 ms = 0,5 sek.)
FREKVENS = 1000 # Nød-sluk efter 25 sek., hvis robotten sidder fast
# ---------------------

magnet = None
magnet_taendt = False


def toggle_magnet():
    global magnet_taendt, magnet

    if not magnet_taendt:
        # TÆND MAGNET
        magnet = PWM(Pin(MAGNET_PIN))
        magnet.freq(FREKVENS)

        magnet.duty_u16(FULD_KRAFT)
        time.sleep_ms(GRIBE_TID_MS)

        magnet.duty_u16(HOLDE_KRAFT)
        magnet_taendt = True

        print("Magnet tændt - pakke grebet")

    else:
        # SLUK MAGNET
        magnet.deinit()
        magnet = None

        Pin(MAGNET_PIN, Pin.OUT).value(0)
        magnet_taendt = False

        print("Magnet slukket - pakke afleveret")


def nulstil_magnet():
    global magnet_taendt, magnet

    if magnet is not None:
        magnet.deinit()
        magnet = None

    Pin(MAGNET_PIN, Pin.OUT).value(0)
    magnet_taendt = False

    print("Magnet nulstillet")

def kør_til_linje(maks_steps=100):
    """Kør langsomt frem, indtil en yderste sensor ser linjen."""
    for _ in range(maks_steps):
        s = pid.sensorData
        print(s) 
        if s[0] > THRESHOLD or s[4] > THRESHOLD:
            return True
        motor1.step(1)
        motor2.step(1)
        sleep_us(delay * 2)       # langsommere = mere præcist
    return False

def stop_præcist():
    kør_til_linje()
    forward(OPSAMLING_STEPS)      # fast, kort afstand fra kanten til pakken
    
def forward(n):
    for _ in range(n):
        robot.driverdriver()
        sleep_us(delay)


def backward(n):
    for _ in range(n):
        motor1.step(-1)
        motor2.step(-1)
        sleep_us(delay)


def run_cmd(cmd):
    robot.usePid = False    

    if cmd == Straight:
        pass       
        forward(CLEAR_STEPS)                # Loopet kører allerede ligeud
    elif cmd == Left:
        forward(FORWARDSTEPS)
        rotate(TURN_STEPS, 1)
        backward(BACKWARDSTEPS)
        forward(CLEAR_STEPS)
    elif cmd == Halfleft:
            forward(FORWARDSTEPS)
            rotate(HALFTURN, 1)
            backward(BACKWARDSTEPS)
            forward(CLEAR_STEPS)
    elif cmd == HHalfleft:
            forward(FORWARDSTEPS)
            rotate(HHALFTURN, 1)
            backward(BACKWARDSTEPS)
            forward(CLEAR_STEPS)
    elif cmd == Right:
        forward(FORWARDSTEPS)
        rotate(TURN_STEPS, -1)
        backward(BACKWARDSTEPS)
        forward(CLEAR_STEPS)
    elif cmd == Halfright:
            forward(FORWARDSTEPS)
            rotate(HALFTURN, -1)
            backward(BACKWARDSTEPS)
            forward(CLEAR_STEPS)
    elif cmd == HHalfright:
            forward(FORWARDSTEPS)
            rotate(HHALFTURN, -1)
            backward(BACKWARDSTEPS)
            forward(CLEAR_STEPS)
    elif cmd == Back:
        rotate(TURN_STEPS*2.1,1)
        backward(BACKWARDSTEPS)
    elif cmd == EkstraBack:
        rotate(TURN_STEPS*2.1,1)
        backward(BACKWARDSTEPS+160)
    elif cmd == Stop:
        print("STOPPING")
        sleep_ms(2000)
        toggle_magnet()
        rotate(TURN_STEPS*2.1,1)
        backward(BACKWARDSTEPS)
    elif cmd == Stoppush:
        print("STOPPING")
        sleep_ms(2000)
        toggle_magnet()
        sleep_ms(1000)
        forward(SMALLFORWARDSTEPS)
        rotate(TURN_STEPS*2.1,1)
        backward(BACKWARDSTEPS)
    elif cmd == EkstraStop:
        print("STOPPING")
        sleep_ms(2000)
        toggle_magnet()
        rotate(TURN_STEPS*2.1,1)
        backward(BACKWARDSTEPS+180)

    robot.usePid = True


# ---------------- Hovedloop ----------------

count = 0

try:
    while True:
        robot.driverdriver()       # Kør ligeud (PID retter løbende til)
        sleep_us(delay)

        s = pid.sensorData         # Nyeste værdier fra PID-tråden

        if (s[0] > THRESHOLD or s[4] > THRESHOLD):
            count  += 1
            print(s[0])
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