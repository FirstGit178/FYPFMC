from dataclasses import dataclass
import time

# The Hypot 3870 uses single ASCII control bytes instead of words for replies:
# 0x06 (6 in decimal) = command accepted (ACK)
# 0x15 (21 in decimal) = command rejected or error (NAK)
ACK = b"\x06"
NAK = b"\x15"

# Test states that mean a test step is still running
IN_PROGRESS_STATUSES = {"DWELL", "RAMP", "DELAY", "CHARGE"}
PASS_STATUSES = {"PASS"}
FAIL_STATUSES = {"HI-LMT", "LO-LMT", "OTP", "CONT-F", "ARC-F", "RAMP-HI", "CHG-LO"}
ABORT_STATUSES = {"ABORT", "OUT-ERROR"}


@dataclass
class HypotReading:
    """Stores one parsed reading from the Hypot 3870 in consistent units."""

    step: int               # Step number in the test sequence
    test_type: str          # "ACW", "DCW", or "IR"
    status: str             # e.g. "Dwell", "PASS", "HI-LMT", or "Abort"
    voltage_v: float        # Voltage in Volts (V)
    current_ma: float       # Leakage current in milliamps (mA)
    resistance_mohm: float  # Insulation resistance in mega-ohms (MOhm), for IR tests
    elapsed_s: float        # Time elapsed in seconds
    raw: str                # Original text string returned by the tester


class SerialAckClient:
    """Handles a USB virtual COM port (38400 8N1) and ACK/NAK replies."""

    def __init__(self, port, baudrate=38400, timeout=1.0, expect_ack=True):
        self.port = port              # COM port name, e.g. "COM3" or "/dev/ttyUSB0"
        self.baudrate = baudrate      # Communication speed in bits per second
        self.timeout = timeout        # Seconds to wait before a read times out
        self.expect_ack = expect_ack  # Set False if a device does not send 0x06 ACK
        self.ser = None               # Holds the open serial connection

    def connect(self):
        """Open the serial port if it is not already open."""
        if self.ser is None or not self.ser.is_open:
            try:
                import serial
            except ImportError as exc:
                raise RuntimeError(
                    "Real serial hardware requires the 'pyserial' package. "
                    "Install it with 'python -m pip install pyserial'."
                ) from exc

            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.timeout,
            )

    def close(self):
        """Close the serial port cleanly if it is open."""
        if self.ser is not None and self.ser.is_open:
            self.ser.close()

    def _read_until_newline_or_ack(self):
        """
        Read bytes back from the device.
        Standalone ACK (0x06) or NAK (0x15) bytes do not always end with a newline,
        so returning right away avoids waiting for the full timeout.
        """
        buf = bytearray()
        while True:
            ch = self.ser.read(1)
            if not ch:
                # Timed out with no more bytes
                break
            if ch in (ACK, NAK) and len(buf) == 0:
                # Got a single-byte ACK or NAK right at the start
                return bytes(ch)
            if ch == b"\n":
                # Reached end of a newline-terminated message
                break
            if ch != b"\r":
                # Ignore '\r' and keep normal characters
                buf.extend(ch)
        return bytes(buf).strip()

    def send_command(self, command):
        """Send a '\\n'-terminated command; require 0x06 ACK when expect_ack is True."""
        self.connect()
        self.ser.reset_input_buffer()  # Clear any leftover bytes before sending
        self.ser.write(f"{command}\n".encode("ascii"))

        if not self.expect_ack:
            return True

        reply = self._read_until_newline_or_ack()
        if reply == ACK:
            return True
        if reply == NAK or reply == b"":
            raise RuntimeError(f"Command '{command}' failed with reply: {reply!r}")
        raise RuntimeError(f"Unexpected reply to '{command}': {reply!r}")

    def send_expect_ack(self, command):
        """Send a '\\n'-terminated command and require an ASCII ACK (0x06) reply."""
        self.connect()
        self.ser.reset_input_buffer()
        self.ser.write(f"{command}\n".encode("ascii"))

        reply = self._read_until_newline_or_ack()
        if reply == ACK:
            return True
        if reply == NAK or reply == b"":
            raise RuntimeError(f"Command '{command}' failed with reply: {reply!r}")
        raise RuntimeError(f"Unexpected reply to '{command}': {reply!r}")

    def query_value(self, command):
        """Send a '?' query command, reject NAK/empty replies, and return text."""
        self.connect()
        self.ser.reset_input_buffer()
        self.ser.write(f"{command}\n".encode("ascii"))

        reply = self._read_until_newline_or_ack()
        if reply == b"" or reply == NAK:
            raise RuntimeError(f"Query '{command}' failed with reply: {reply!r}")
        return reply.decode("ascii", errors="replace").strip()


class ActualHipotTester:
    """Controls the Associated Research Hypot 3870 over a USB virtual COM port."""

    def __init__(self, port="COM3", baudrate=38400, timeout=1.0):
        self.client = SerialAckClient(
            port=port,
            baudrate=baudrate,
            timeout=timeout,
            expect_ack=True,
        )

    # --- Connection & Safety Checks ---

    def connect(self):
        """Open the connection to the Hypot 3870."""
        self.client.connect()

    def close(self):
        """Close the connection to the Hypot 3870."""
        self.client.close()

    def identify(self):
        """Read instrument model, serial number, and firmware via *IDN?."""
        return self.client.query_value("*IDN?")

    def disable_result_flash_writes(self):
        """
        Disable saving results to internal flash memory (STR 0).
        Helps prevent wearing out non-volatile memory during frequent testing.
        """
        self.client.send_expect_ack("STR 0")

    def is_interlock_closed(self):
        """
        Check the hardware interlock status (RI?).
        Returns True when closed/safe to test, False when open/tripped.
        """
        return self.client.query_value("RI?") == "1"

    # --- Selecting, Starting, and Stopping Tests ---

    def select_test_file(self, memory_number):
        """Load a saved test file/memory slot (1 to 2000) into RAM via FL."""
        mem_num = int(memory_number)
        mem_str = f"{mem_num:03d}" if mem_num < 1000 else str(mem_num)
        self.client.send_expect_ack(f"FL {mem_str}")

    def start_test(self):
        """Start the loaded test after confirming the interlock is closed."""
        if not self.is_interlock_closed():
            raise RuntimeError("Cannot start test: Hypot 3870 interlock is OPEN (RI? == 0).")
        self.client.send_expect_ack("TEST")

    def abort_test(self):
        """Stop an active test or clear a latched fail/alarm using RESET."""
        try:
            self.client.send_expect_ack("RESET")
        finally:
            # Short pause so output has time to drop safely
            time.sleep(0.05)

    def safe_output(self):
        """Safety hook called by TestController on stop, error, or interlock open."""
        self.abort_test()

    # --- Reading & Normalizing Measurements ---

    @staticmethod
    def _parse_float(token):
        """Convert a text number to float, treating dashes ('-.--') as 0.0."""
        cleaned = token.strip()
        if not cleaned or cleaned in ("-.--", "---", "----"):
            return 0.0
        return float(cleaned)

    def parse_td_response(self, raw):
        """
        Parse a TD? or RD <step>? line into a HypotReading.
        Expected fields: step, test_type, status, meter_1, meter_2, meter_3
        Units vary by test type on the Hypot 3870:
          - ACW: voltage is in kV, current is already in mA
          - DCW: voltage is in kV, current is in uA (divide by 1000 to get mA)
          - IR:  voltage is in V, resistance is in MOhm
        """
        parts = [p.strip() for p in raw.split(",")]
        if len(parts) < 6:
            raise ValueError(f"Malformed TD?/RD? response: {raw!r}")

        step = int(parts[0])
        test_type = parts[1].upper()
        status = parts[2]
        m1 = self._parse_float(parts[3])
        m2 = self._parse_float(parts[4])
        m3 = self._parse_float(parts[5])

        if test_type == "ACW":
            voltage_v = m1 * 1000.0      # kV -> V
            current_ma = m2              # already in mA
            resistance_mohm = 0.0
        elif test_type == "DCW":
            voltage_v = m1 * 1000.0      # kV -> V
            current_ma = m2 / 1000.0     # uA -> mA
            resistance_mohm = 0.0
        elif test_type == "IR":
            voltage_v = m1               # already in V
            current_ma = 0.0
            resistance_mohm = m2         # already in MOhm
        else:
            raise ValueError(f"Unknown test type {test_type!r} in response: {raw!r}")

        return HypotReading(
            step=step,
            test_type=test_type,
            status=status,
            voltage_v=voltage_v,
            current_ma=current_ma,
            resistance_mohm=resistance_mohm,
            elapsed_s=m3,
            raw=raw,
        )

    def read_measurement(self):
        """Read current or most recent test data via TD?."""
        return self.parse_td_response(self.client.query_value("TD?"))

    def read_step_result(self, step_number):
        """Read saved result for a specific step via RD <step>?."""
        return self.parse_td_response(self.client.query_value(f"RD {int(step_number)}?"))

    # --- Temporary Compatibility Methods for Existing TestController ---

    def set_voltage(self, voltage):
        """Temporary bridge for older voltage-stepping code until controller uses FL/TEST."""
        self.client.send_expect_ack(f"EV {int(voltage)}")

    def read_leakage(self, voltage, target_voltage):
        """Temporary bridge returning leakage current in mA for older controller code."""
        return self.read_measurement().current_ma


class ActualESP32:
    """
    Reads switches/solenoid feedback and drives relays/solenoids on the interface box.
    The ESP32 does not connect directly to the Hypot 3870; Python coordinates both.
    """

    def __init__(self, port="COM4", baudrate=38400, timeout=1.0, expect_ack=True):
        self.client = SerialAckClient(
            port=port,
            baudrate=baudrate,
            timeout=timeout,
            expect_ack=expect_ack,
        )

    def connect(self):
        """Open the serial connection to the ESP32."""
        self.client.connect()

    def close(self):
        """Close the serial connection to the ESP32."""
        self.client.close()

    def read_inputs(self):
        """
        Query switch and solenoid sensor states from the ESP32.
        TODO: Replace 'READ_SW?' and parse into your preferred format (dict, list, etc.).
        """
        return self.client.query_value("READ_SW?")

    def wait_for_switches(self, predicate, timeout=10.0, poll_interval=0.05, stop_flag=None):
        """
        Keep checking switch inputs until predicate(inputs) is True.
        Raises TimeoutError if not met in time, or RuntimeError if stopped early.
        """
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if stop_flag is not None and stop_flag():
                raise RuntimeError("Stopped while waiting for ESP32 switches.")
            inputs = self.read_inputs()
            if predicate(inputs):
                return inputs
            time.sleep(poll_interval)
        raise TimeoutError("Timed out waiting for required ESP32 switch states.")

    def set_relay(self, relay_id, active):
        """
        Turn a relay or solenoid output ON (True) or OFF (False).
        TODO: Replace 'RELAY ...' with the exact command your ESP32 firmware expects.
        """
        state_str = "ON" if active else "OFF"
        self.client.send_command(f"RELAY {relay_id} {state_str}")

    def all_relays_off(self):
        """
        Turn off all relays/solenoids to put the interface box in a safe idle state.
        TODO: Replace 'RELAY_ALL_OFF' if your ESP32 uses a different command.
        """
        try:
            self.client.send_command("RELAY_ALL_OFF")
        finally:
            time.sleep(0.05)

    def set_status(self, status):
        """
        Send a status label ("IDLE", "PASS", "FAIL", "ERROR") if your ESP32 uses one.
        """
        self.client.send_command(f"STATUS {status}")
