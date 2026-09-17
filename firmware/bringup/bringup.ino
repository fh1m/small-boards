/*
 * bringup.ino — BNO085 I2C sanity probe (design-time verification aid)
 *
 * Board:  Seeed Studio XIAO ESP32-S3
 * Target: BNO085 IMU on the bno085-xiao-esp32cam carrier board
 *
 * This is a SANITY PROBE ONLY. It is NOT application firmware:
 * no fusion, no vision, no WiFi/BLE, no camera, no SD, no OTA.
 *
 * Every protocol constant below is cited from the CEVA BNO08X Datasheet
 * (1000-3927 v1.17). See README.md for the section-by-section citations.
 */

#include <Wire.h>

// ---- Board wiring (netlist-verified; see README.md) ----
// XIAO D4 = GPIO5 = I2C SDA  (net /H_SDA)
// XIAO D5 = GPIO6 = I2C SCL  (net /H_SCL)
static const int PIN_SDA = 5;
static const int PIN_SCL = 6;

// ---- BNO08X I2C interface (datasheet §1.2.2) ----
// 7-bit address 0x4A or 0x4B; SA0 selects the low bit (Figure 1-12).
// This board ties SA0 (pin 17) to GND -> 0x4A.
static const uint8_t  BNO_ADDR_SA0_LOW  = 0x4A;
static const uint8_t  BNO_ADDR_SA0_HIGH = 0x4B;
static const uint32_t I2C_CLOCK_HZ = 400000UL;  // Fast mode, §1.2.2 / §6.5.1

// ---- SHTP (datasheet §1.3.1) ----
// 4-byte header: [0]=Length LSB, [1]=Length MSB, [2]=Channel, [3]=SeqNum
// (Figure 1-26). Length bits 14:0 = total bytes (header + cargo);
// bit 15 = continuation flag.
static const uint8_t  SHTP_HEADER_LEN = 4;
static const uint16_t SHTP_LEN_MASK   = 0x7FFF;
static const uint8_t  SHTP_CHANNEL_SENSOR_HUB_CONTROL = 2;  // §1.3.1 channel list

// ---- SH-2 reports (datasheet §1.3.2) ----
// Product ID Request:  Report ID 0xF9, byte 1 reserved (Figure 1-28)
// Product ID Response: Report ID 0xF8 (Figure 1-29)
static const uint8_t REPORT_PRODUCT_ID_REQUEST  = 0xF9;
static const uint8_t REPORT_PRODUCT_ID_RESPONSE = 0xF8;
static const uint8_t PRODUCT_ID_REQUEST_CARGO_LEN = 2;  // report ID + reserved

// Product ID Response field offsets, relative to cargo start (Figure 1-29)
static const uint8_t RESP_OFFSET_REPORT_ID    = 0;
static const uint8_t RESP_OFFSET_RESET_CAUSE  = 1;
static const uint8_t RESP_OFFSET_SW_VER_MAJOR = 2;
static const uint8_t RESP_OFFSET_SW_VER_MINOR = 3;
static const uint8_t RESP_OFFSET_SW_PART_NUM  = 4;   // 4 bytes, LSB first
static const uint8_t RESP_OFFSET_SW_BUILD_NUM = 8;   // 4 bytes, LSB first
static const uint8_t RESP_OFFSET_SW_VER_PATCH = 12;  // 2 bytes, LSB first
static const uint8_t PRODUCT_ID_RESPONSE_CARGO_LEN = 16;

// ---- Probe behavior ----
static const uint8_t  MAX_RESPONSE_ATTEMPTS = 5;
static const uint32_t RESPONSE_POLL_DELAY_MS = 50;
// Larger than any probe-relevant packet (advertisement ~40 B, Product ID
// response = 4 + 16 = 20 B). If a packet ever exceeds this, the probe caps
// the read and prints a warning (should not happen for probe traffic).
static const uint8_t  RX_BUF_SIZE = 256;

// Read one SHTP packet (header + cargo) from the BNO08X.
// Two-phase read per datasheet §1.3.1 (partial reads are supported; the
// length field lets the host schedule the correct number of clocks).
// Returns true on success; packet bytes land in buf (header first).
static bool readShtpPacket(uint8_t addr, uint8_t* buf, uint8_t bufSize,
                           uint8_t* packetLen) {
  // Phase 1: read the 4-byte SHTP header.
  Wire.requestFrom(addr, SHTP_HEADER_LEN);
  if (Wire.available() < SHTP_HEADER_LEN) return false;
  for (uint8_t i = 0; i < SHTP_HEADER_LEN; i++) buf[i] = Wire.read();

  uint16_t totalLen = (uint16_t)(buf[0] | (buf[1] << 8)) & SHTP_LEN_MASK;
  if (totalLen < SHTP_HEADER_LEN) return false;  // zero-length packet
  uint16_t cargoLen = totalLen - SHTP_HEADER_LEN;
  if (cargoLen > bufSize - SHTP_HEADER_LEN) {
    Serial.printf("  WARN: packet length %u exceeds buffer; truncating\n",
                  (unsigned)totalLen);
    cargoLen = bufSize - SHTP_HEADER_LEN;
  }

  // Phase 2: read the cargo (continues from where the header read stopped).
  Wire.requestFrom(addr, cargoLen);
  uint8_t got = 0;
  while (Wire.available() && got < cargoLen) {
    buf[SHTP_HEADER_LEN + got++] = Wire.read();
  }

  *packetLen = SHTP_HEADER_LEN + got;
  return true;
}

// Send the SHTP Product ID request (datasheet §1.3.2, Figure 1-28).
// Header length = 4 (header) + 2 (cargo) = 6; channel 2; seq 0.
static bool sendProductIdRequest(uint8_t addr) {
  uint8_t req[SHTP_HEADER_LEN + PRODUCT_ID_REQUEST_CARGO_LEN];
  uint16_t totalLen = SHTP_HEADER_LEN + PRODUCT_ID_REQUEST_CARGO_LEN;  // = 6
  req[0] = totalLen & 0xFF;         // Length LSB
  req[1] = (totalLen >> 8) & 0xFF;  // Length MSB
  req[2] = SHTP_CHANNEL_SENSOR_HUB_CONTROL;  // channel 2 (SH-2 control)
  req[3] = 0;                       // SeqNum (first cargo, host->BNO, ch 2)
  req[4] = REPORT_PRODUCT_ID_REQUEST;  // 0xF9
  req[5] = 0x00;                    // reserved (Figure 1-28)

  Wire.beginTransmission(addr);
  Wire.write(req, sizeof(req));
  return Wire.endTransmission() == 0;
}

// Probe one address: ACK check + SHTP Product ID read.
static void probeAddress(uint8_t addr) {
  // --- ACK probe ---
  Wire.beginTransmission(addr);
  uint8_t ackErr = Wire.endTransmission();
  bool acked = (ackErr == 0);
  Serial.printf("I2C probe 0x%02X: %s\n", addr, acked ? "ACK" : "no ACK");

  if (!acked) {
    Serial.printf("  -> skipping SHTP (no device at 0x%02X)\n", addr);
    return;
  }

  // --- SHTP Product ID request + poll for the response ---
  // After reset the BNO08X first emits the SHTP advertisement packet and the
  // SH-2 init message (§5.2.1); discard non-0xF8 packets and retry. The
  // request is re-sent each attempt so a request dropped during device boot
  // is harmless.
  uint8_t buf[RX_BUF_SIZE];
  for (uint8_t attempt = 0; attempt < MAX_RESPONSE_ATTEMPTS; attempt++) {
    if (!sendProductIdRequest(addr)) {
      Serial.printf("  -> attempt %u: SHTP request write failed\n", attempt + 1);
      continue;
    }
    delay(RESPONSE_POLL_DELAY_MS);

    uint8_t packetLen = 0;
    if (!readShtpPacket(addr, buf, sizeof(buf), &packetLen)) {
      Serial.printf("  -> attempt %u: no packet (I2C timeout?)\n", attempt + 1);
      continue;
    }
    uint8_t channel = buf[2];
    uint8_t reportId = buf[SHTP_HEADER_LEN + RESP_OFFSET_REPORT_ID];
    Serial.printf("  -> attempt %u: ch=%u len=%u report=0x%02X\n",
                  attempt + 1, channel, packetLen, reportId);

    if (channel == SHTP_CHANNEL_SENSOR_HUB_CONTROL &&
        reportId == REPORT_PRODUCT_ID_RESPONSE) {
      // --- Parse + print the Product ID response (Figure 1-29) ---
      uint8_t* c = &buf[SHTP_HEADER_LEN];
      uint32_t partNum = (uint32_t)c[RESP_OFFSET_SW_PART_NUM + 0]
                       | ((uint32_t)c[RESP_OFFSET_SW_PART_NUM + 1] << 8)
                       | ((uint32_t)c[RESP_OFFSET_SW_PART_NUM + 2] << 16)
                       | ((uint32_t)c[RESP_OFFSET_SW_PART_NUM + 3] << 24);
      uint32_t buildNum = (uint32_t)c[RESP_OFFSET_SW_BUILD_NUM + 0]
                        | ((uint32_t)c[RESP_OFFSET_SW_BUILD_NUM + 1] << 8)
                        | ((uint32_t)c[RESP_OFFSET_SW_BUILD_NUM + 2] << 16)
                        | ((uint32_t)c[RESP_OFFSET_SW_BUILD_NUM + 3] << 24);
      uint16_t patch = (uint16_t)(c[RESP_OFFSET_SW_VER_PATCH + 0]
                       | (c[RESP_OFFSET_SW_VER_PATCH + 1] << 8));

      Serial.printf("  Product ID response (raw %u bytes):\n", packetLen);
      Serial.print("  ");
      for (uint8_t i = 0; i < packetLen; i++) {
        Serial.printf("%02X ", buf[i]);
        if ((i & 15) == 15) Serial.print("\n  ");
      }
      Serial.println();
      Serial.printf("  Reset cause:      %u\n", c[RESP_OFFSET_RESET_CAUSE]);
      Serial.printf("  SW version:       %u.%u (patch %u)\n",
                    c[RESP_OFFSET_SW_VER_MAJOR],
                    c[RESP_OFFSET_SW_VER_MINOR], patch);
      Serial.printf("  SW part number:   0x%08lX (%lu)\n",
                    (unsigned long)partNum, (unsigned long)partNum);
      Serial.printf("  SW build number:  0x%08lX (%lu)\n",
                    (unsigned long)buildNum, (unsigned long)buildNum);
      Serial.printf("  PASS: 0x%02X ACK + valid SHTP Product ID response "
                    "(report 0xF8)\n", addr);
      return;
    }
  }
  Serial.printf("  -> FAIL: no Product ID response (report 0xF8) after %u "
                "attempts\n", MAX_RESPONSE_ATTEMPTS);
}

void setup() {
  Serial.begin(115200);
  delay(500);  // let the USB CDC enumerate

  Serial.println("=== BNO085 I2C bring-up probe ===");
  Serial.println("Board: XIAO ESP32-S3 (D4=GPIO5 SDA, D5=GPIO6 SCL)");
  Serial.println("Datasheet: CEVA BNO08X 1000-3927 v1.17 (see README)");

  // Hardware I2C, Fast mode (400 kHz), with a 50 ms transaction timeout so a
  // clock-stretching BNO085 (datasheet §1.2.2.2) cannot hang the bus forever.
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(I2C_CLOCK_HZ);
  Wire.setTimeOut(50);

  Serial.printf("I2C clock: %lu Hz (Fast mode)\n", (unsigned long)I2C_CLOCK_HZ);

  // Probe 0x4A first (SA0=GND on this board), then 0x4B.
  probeAddress(BNO_ADDR_SA0_LOW);
  probeAddress(BNO_ADDR_SA0_HIGH);

  Serial.println("=== probe complete ===");
}

void loop() {
  delay(10000);  // idle; the probe runs once at startup
}