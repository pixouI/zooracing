from multiplexer import Multiplexer
from time import sleep_us as delay

class PID:
    def __init__(self, Kp, Kd):
        self.Kp = Kp # constant for proportional control
        self.Kd = Kd # constant for derivative control
        self.m = Multiplexer() # Create a Multiplexer object
        self.previousError = 0  # Initialize previous error to 0
        self.sensorData = [0, 0, 0, 0, 0] 

    def getSensorVals(self): # Function to read sensor values from a list of sensor pins
        self.sensorData = self.m.read_all() # Initialize sensorData list
        return self.sensorData
        #print(self.m.read_all()) # Print sensor values for debugging

    def findError(self): # Function to find the error from sensor values and return PID output
        self.getSensorVals() # Read sensor values
        total = sum(self.sensorData) # Calculate the total of the sensor values
        if total > 0: # Multiply sensor readings by weights and take average
            error = (self.sensorData[0] * -2 + self.sensorData[1] * -1 + self.sensorData[2] * 0 + self.sensorData[3] * 1 + self.sensorData[4] * 2) / total  # Change if sensorAmount != 5
        else:
            error = 0
        derivative = (error - self.previousError) # Calculate the derivative of the error
        self.previousError = error # Update previous error
        return self.Kp * error + self.Kd * derivative
