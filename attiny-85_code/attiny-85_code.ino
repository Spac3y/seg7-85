// DIGISPARK
#define DATA_PIN 0   // PB0 - SER   (DS)
#define CLOCK_PIN 2  // PB1 - SRCLK (SHCP)
#define RESET_PIN 4  // PB2 - SRCLR (MR)
#define LATCH_PIN 3  // PB3 - RCLK  (STCP)

// PCB Version
// #define DATA_PIN 0   // PB0 - SER   (DS)
// #define CLOCK_PIN 1  // PB1 - SRCLK (SHCP)
// #define RESET_PIN 2  // PB2 - SRCLR (MR)
// #define LATCH_PIN 3  // PB3 - RCLK  (STCP)
// #define MODE_PIN 4   // PB4 - CHANGE MODE

#define PAUSE 4

// ATtiny85 Timer1: 8-bit, prescaler /16384
// 8MHz / 16384 / 244 ≈ 2 Hz scroll rate
#define TIMER1_TOP 244

const size_t segLen = 7;
const size_t digitsLen = 4;

/* Segments:
    A B C D E F G
    MSB       LSB
*/

/* Letters:
 I : 0b0000110
 L : 0b0001110
 O : 0b1111110
 V : 0b0111110
 E : 0b1001111
 Y : 0b0110011
 U : 0b0111110
 N : 0b1110110
 C : 0b1001110
 T : 0b1000110
 B : 0b1111111
 S : 0b1011011
   : 0b0000000
 - : 0b0000001
*/

const char keys[] = { 'I', 'L', 'O', 'V', 'E', 'Y', 'U', 'N', 'C', 'T', 'B', 'S', ' ', '-' };
const uint8_t values[] = { 0b0000110, 0b0001110, 0b1111110, 0b0111110, 0b1001111, 0b0110011, 0b0111110, 0b1110110, 0b1001110, 0b1000110, 0b1111111, 0b1011011, 0b0000000, 0b0000001 };
const uint8_t MAP_SIZE = 14;

const char message1[] = "I LOVE YOU NICOL ";
const uint16_t length1 = sizeof(message1) / sizeof(message1[0]);

const char message2[] = "TE IUBESC NICOL ";
const uint16_t length2 = sizeof(message2) / sizeof(message2[0]);

volatile unsigned ind = 0;
volatile char buffer[4] = { ' ', ' ', ' ', ' ' };
/* 3    2    1    0*/

volatile bool doShift = false;
volatile bool mode = false;
volatile unsigned long lastToggle = 0;
volatile uint8_t pauseTicksRemaining = 0;

uint8_t getMapValue(char key) {
  for (uint8_t i = 0; i < MAP_SIZE; i++)
    if (keys[i] == key)
      return values[i];
  return 0;
}

void latchOutput() {
  digitalWrite(LATCH_PIN, HIGH);
  delayMicroseconds(1);
  digitalWrite(LATCH_PIN, LOW);
}

void resetShiftRegister() {
  digitalWrite(RESET_PIN, LOW);
  delayMicroseconds(1);
  digitalWrite(RESET_PIN, HIGH);

  latchOutput();
}

uint16_t combineData(uint8_t data, uint8_t poz) {
  poz = ~(1 << poz);
  uint16_t rez = ((uint16_t)(data & 0x7F) << 4) | (poz & 0x0F);
  return rez;
}

void writeShiftRegister(uint8_t data, uint8_t poz) {
  // 1. Clear shift register before writing
  resetShiftRegister();

  uint16_t value = combineData(data, poz);

  // 2. Clock out 11 bits, MSB first
  for (int8_t bit = 0; bit < 11; bit++) {
    digitalWrite(DATA_PIN, (value >> bit) & 0x01);
    digitalWrite(CLOCK_PIN, HIGH);
    delayMicroseconds(1);
    digitalWrite(CLOCK_PIN, LOW);
  }

  // 3. Transfer shift register → output latches
  latchOutput();
}

void displayBuffer() {
  for (unsigned i = 0; i < 4; i++) {
    writeShiftRegister(getMapValue(buffer[i]), 3 - i);
    delay(2);
  }
}

void shiftLetter(char letter) {
  for (unsigned i = 1; i < 4; i++) {
    buffer[i - 1] = buffer[i];
  }
  buffer[3] = letter;
}

ISR(TIMER1_COMPA_vect) {
  if (pauseTicksRemaining > 0) {
    pauseTicksRemaining--;
  } else {
    doShift = true;
  }
}

// ISR(PCINT0_vect) {
//   if (PINB & (1 << MODE_PIN)) {
//     unsigned long now = millis();
//     if (now - lastToggle > 50) {
//       mode = !mode;
//       ind = 0;
//       for (uint8_t i = 0; i < 4; i++) buffer[i] = ' ';
//       for (uint8_t i = 0; i < 4; i++) buffer[i] = '----';
//       for (uint8_t i = 0; i < 4; i++) buffer[i] = ' ';
//       pauseTicksRemaining = PAUSE;
//     }
//     lastToggle = now;
//   }
// }

void transition() {
  const unsigned refreshDelay = 60;   // ms each rotation step stays visible
  uint8_t data = 0x6C & 0x7F;

  for (uint8_t r = 0; r < 3; r++) {          // 3 full rotations
    for (uint8_t i = 0; i < 7; i++) {        // 7 steps per rotation
      data = ((data << 1) | (data >> 6)) & 0x7F;
      for (uint8_t j = 0; j < 4; j++) {
        writeShiftRegister(data, j);
        delay(1);
      }
      writeShiftRegister(0x00, 3);   // blank digit 3 so it doesn't stay lit during the wait
      delay(refreshDelay);
    }
  }
}

void setup() {

  pinMode(DATA_PIN, OUTPUT);
  pinMode(CLOCK_PIN, OUTPUT);
  pinMode(LATCH_PIN, OUTPUT);
  pinMode(RESET_PIN, OUTPUT);
  // pinMode(MODE_PIN, INPUT);

  resetShiftRegister();

  transition();

  cli();
  TCCR1 = 0;
  GTCCR = 0;
  TCNT1 = 0;
  OCR1C = TIMER1_TOP;      // TOP for CTC mode
  OCR1A = TIMER1_TOP;      // compare match A = fire ISR at TOP
  TCCR1 |= (1 << CTC1);    // CTC mode (clear on OCR1C match)
  TCCR1 |= 0x0F;           // prescaler /16384 (CS13:CS10 = 1111)
  TIMSK |= (1 << OCIE1A);  // enable compare match A interrupt

  PCMSK |= (1 << PCINT4);
  GIMSK |= (1 << PCIE);

  sei();
}

void loop() {
  if (doShift) {
    doShift = false;
    if (mode) {
      shiftLetter(message1[ind]);
      ind = (ind + 1) % length1;
    } else {
      shiftLetter(message2[ind]);
      ind = (ind + 1) % length2;
    }
    // if(ind == 0) {
    //   pauseTicksRemaining = PAUSE;
    // }
  }
  displayBuffer();
}
