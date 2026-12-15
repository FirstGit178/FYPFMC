import time
import serial

ACK = b"\x06"
NAK = b"\x15"

class SerialAckClient:
    """Serial client for 38400 8N1 newline-terminated commands with ACK/NAK replies."""

    def __init__(self, port, baudrate=38400, timeout=1.0):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None

    def connect(self):
        if self.ser is None or not self.ser.is_open:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.timeout,
            )

    def close(self):
        if self.ser is not None and self.ser.is_open:
            self.ser.close()

    def _read_line(self):
        return self.ser.readline().decode("ascii", errors="replace").strip()

    def send_expect_ack(self, command):
        """Send a newline-terminated command and require an ACK response."""
        self.connect()
        self.ser.reset_input_buffer()
        self.ser.write(f"{command}\n".encode("ascii"))
        reply = self._read_line()

        if reply == "ACK":
            return reply
        if reply == "NAK" or reply == "":
            raise RuntimeError(f"Command '{command}' failed with reply: {reply!r}")
        raise RuntimeError(f"Unexpected reply to '{command}': {reply!r}")

    def query_value(self, command):
        """Send a newline-terminated query, reject NAK, and return the value line."""
        self.connect()
        self.ser.reset_input_buffer()
        self.ser.write(f"{command}\n".encode("ascii"))
        reply = self._read_line()

        if reply == "" or reply == "NAK":
            raise RuntimeError(f"Query '{command}' failed with reply: {reply!r}")
        return reply


class ActualHipotTester:
    """Real hipot tester adapter over USB virtual COM port (38400 8N1, \\n, ACK/NAK)."""

    def __init__(self, port="COM3", baudrate=38400, timeout=1.0):
        self.client = SerialAckClient(port=port, baudrate=baudrate, timeout=timeout)

    def set_voltage(self, voltage):
        # TODO: Replace with your manufacturer's voltage command(s), e.g.:
        # self.client.send_expect_ack(f"SET_VOLT {voltage}")
        # self.client.send_expect_ack("HV_ON")
        raise NotImplementedError("Replace set_voltage() with manufacturer voltage command.")

    def read_leakage(self, voltage, target_voltage):
        # TODO: Replace with your manufacturer's leakage query and parse to float in mA.
        # Example if the instrument returns a number in mA (e.g. "0.25"):
        # raw = self.client.query_value("READ_LEAK")
        # return float(raw)
        # If it returns microamps (µA), divide by 1000.0:
        # return float(raw) / 1000.0
        raise NotImplementedError("Replace read_leakage() with manufacturer leakage query.")

    def safe_output(self):
        # TODO: Replace with your manufacturer's safe-off / output-disable command, e.g.:
        # self.client.send_expect_ack("HV_OFF")
        # self.client.send_expect_ack("SET_VOLT 0")
        try:
            raise NotImplementedError("Replace safe_output() with manufacturer safe-off command.")
        finally:
            time.sleep(0.05)

    def close(self):
        self.client.close()


class ActualESP32:
    """Real ESP32 status adapter over USB virtual COM port (38400 8N1, \\n, ACK/NAK)."""

    def __init__(self, port="COM4", baudrate=38400, timeout=1.0):
        self.client = SerialAckClient(port=port, baudrate=baudrate, timeout=timeout)

    def set_status(self, status):
        # status is one of: "IDLE", "PASS", "FAIL", "ERROR"
        # TODO: Replace with your ESP32 status command, e.g.:
        # self.client.send_expect_ack(f"STATUS {status}")
        raise NotImplementedError("Replace set_status() with ESP32 status command.")

    def close(self):
        self.client.close()