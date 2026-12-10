class PID:
    def __init__(self, Kp, Kd, sensor1, sensor2, sensor3):
        self.Kp = Kp # constant for proportional control
        self.Kd = Kd # constant for derivative control
        self.sensorPins = [sensor1, sensor2, sensor3]  # Store the sensor pins in a list

    def getSensorVals(self): # Function to read sensor values from a list of sensor pins
        self.sensorData = [] # Initialize sensorData list
        for i in range(len(self.sensorPins)): # Append sensorPin readings to sensorData
            self.sensorData.append(self.sensorPins[i].read_u16()) # evt. bitshift m. >> 6 
        
    def findError(self): # Function to find the error from sensor values and return PID output
        self.getSensorVals() # Read sensor values
        total = sum(self.sensorData) # Calculate the total of the sensor values
        if total > 0: # Multiply sensor readings by weights and take average
            error = (self.sensorData[0] * -1 + self.sensorData[1] * 0 + self.sensorData[2] * 1) / total  # Change if sensorAmount != 3
        else:
            error = 0
        derivative = (error - self.previousError) # Calculate the derivative of the error
        return self.Kp * error + self.Kd * derivative
