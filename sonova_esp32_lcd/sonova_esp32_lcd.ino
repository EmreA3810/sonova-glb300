#include <LiquidCrystal.h>

// Safe ESP32 GPIOs for 4-bit parallel 1602A LCD
const int PIN_RS = 14;
const int PIN_E  = 27;
const int PIN_D4 = 26;
const int PIN_D5 = 25;
const int PIN_D6 = 33;
const int PIN_D7 = 32;

LiquidCrystal lcd(PIN_RS, PIN_E, PIN_D4, PIN_D5, PIN_D6, PIN_D7);

String inputBuffer = "";

void showLines(const String& line1, const String& line2) {
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(line1.substring(0, 16));
  lcd.setCursor(0, 1);
  lcd.print(line2.substring(0, 16));
}

void setup() {
  Serial.begin(115200);
  lcd.begin(16, 2);
  showLines("Sonova Ready", "Waiting PC...");
}

void loop() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n') {
      inputBuffer.trim();
      if (inputBuffer.startsWith("L:")) {
        String payload = inputBuffer.substring(2);
        int sep = payload.indexOf('|');
        if (sep != -1) {
          String line1 = payload.substring(0, sep);
          String line2 = payload.substring(sep + 1);
          showLines(line1, line2);
          Serial.println("OK");
        }
      }
      inputBuffer = "";
    } else if (c != '\r') {
      if (inputBuffer.length() < 64) {
        inputBuffer += c;
      }
    }
  }
}
