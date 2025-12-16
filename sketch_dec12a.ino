/*
 * FINAL & CORRECTED Arduino C++ Code - Input Simulation Mode
 * - Highly robust serial command handling.
 * - Sends clear feedback for every successful command received.
 */

// --- Pin Definitions ---
const int LED_PIN = 13;       

// --- Perceptron Parameters (OR Gate Default) ---
float w1 = 0.5;   
float w2 = 0.5;   
float bias = -0.3; 

// --- Timing Variables (for non-blocking status updates) ---
unsigned long previousMillis = 0;
const long interval = 100; 

// --- Input Variables (Set by Python) ---
int switch1State = 0;
int switch2State = 0;
int currentPrediction = 0; 

void setup() {
  Serial.begin(9600);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  while (!Serial) {;}
  
  Serial.println("--- Arduino Ready ---");
}

int predict(int input1, int input2) {
  float activation = (w1 * input1) + (w2 * input2) + bias;
  return activation > 0 ? 1 : 0;
}

void checkSerialCommand() {
  if (Serial.available()) {
    String command = Serial.readStringUntil('\n');
    
    // --- 1. Weight Update (W,w1,w2,bias) ---
    if (command.startsWith("W,")) {
        command = command.substring(2); 
        int firstComma = command.indexOf(',');
        int secondComma = command.indexOf(',', firstComma + 1);
        
        if (firstComma > 0 && secondComma > 0) {
            w1 = command.substring(0, firstComma).toFloat();
            w2 = command.substring(firstComma + 1, secondComma).toFloat();
            bias = command.substring(secondComma + 1).toFloat();
            
            // Confirmation feedback
            Serial.print("SUCCESS: Weights updated. w1="); Serial.print(w1, 2); 
            Serial.print(", w2="); Serial.print(w2, 2);
            Serial.print(", bias="); Serial.println(bias, 2);
        } else {
            Serial.println("ERROR: Invalid weight format.");
        }
    }
    // --- 2. Input Simulation (I,s1,s2) ---
    else if (command.startsWith("I,")) {
      command = command.substring(2); 
      int firstComma = command.indexOf(',');
      
      if (firstComma > 0) {
        switch1State = command.substring(0, firstComma).toInt();
        switch2State = command.substring(firstComma + 1).toInt();
        
        // Confirmation feedback
        Serial.print("SUCCESS: Inputs received: [");
        Serial.print(switch1State);
        Serial.print(",");
        Serial.print(switch2State);
        Serial.println("].");
      } else {
        Serial.println("ERROR: Invalid input format.");
      }
    }
  }
}

void runClassification() {
  currentPrediction = predict(switch1State, switch2State);
  digitalWrite(LED_PIN, currentPrediction == 1 ? HIGH : LOW);
}

void sendStatusUpdate() {
  unsigned long currentMillis = millis();
  if (currentMillis - previousMillis >= interval) {
    previousMillis = currentMillis; 
    
    // S_Inputs: status prefix used by Python GUI for clear logging
    Serial.print("S_Inputs: ["); 
    Serial.print(switch1State);
    Serial.print(",");
    Serial.print(switch2State);
    Serial.print("] -> Prediction: ");
    Serial.println(currentPrediction);
  }
}

void loop() {
  checkSerialCommand();
  runClassification();
  sendStatusUpdate();
}
