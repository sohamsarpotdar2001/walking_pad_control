from gpiozero import DigitalOutputDevice
from time import sleep, perf_counter
import threading
import sys


class TreadmillControl:
    # Protocol timing constants (in seconds)
    SHORT_LOW = 0.0032
    SHORT_HIGH = 0.0016
    LONG_LOW = 0.0016
    LONG_HIGH = 0.0032
    PAUSE_TIME = 0.0368

    MIN_LEVEL = 0.0
    MAX_LEVEL = 8.0

    def __init__(self, pin: int = 14):
        self.ser = DigitalOutputDevice(pin)
        self._lock = threading.Lock()
        self._target_level = 1.0
        self._current_speed = 0.0
        self._signal_cache = {}

        # Pre-compile the constant signal into a list of direct method calls
        const_bin = '1001100000000'
        self._const_pulses = self._compile_pulses(const_bin)

    @staticmethod
    def _precise_sleep(duration: float):
        """Hybrid sleep to minimize OS scheduler jitter on millisecond pulses."""
        end_time = perf_counter() + duration
        # Sleep normally if duration is > 2ms, leaving 1.5ms for high-precision spin
        if duration > 0.002:
            sleep(duration - 0.0015)
        while perf_counter() < end_time:
            pass

    def short_pulse(self):
        self.ser.off()
        self._precise_sleep(self.SHORT_LOW)
        self.ser.on()
        self._precise_sleep(self.SHORT_HIGH)

    def long_pulse(self):
        self.ser.off()
        self._precise_sleep(self.LONG_LOW)
        self.ser.on()
        self._precise_sleep(self.LONG_HIGH)

    def pause(self):
        self.ser.off()
        self._precise_sleep(self.PAUSE_TIME)

    def _compile_pulses(self, binary_str: str) -> list:
        """Converts a binary string into a list of bound pulse methods."""
        logic_map = {'0': self.long_pulse, '1': self.short_pulse}
        return [logic_map[bit] for bit in binary_str]

    def _get_var_pulses(self, level: float) -> list:
        """Builds and caches the pulse list for a given speed level."""
        level_int = int(round(level * 10))
        if level_int not in self._signal_cache:
            # Format as 7-bit zero-padded binary string (e.g., 15 -> '0001111')
            binary_str = f"101010{level_int:07b}"
            self._signal_cache[level_int] = self._compile_pulses(binary_str)
        return self._signal_cache[level_int]

    def _transmit_frame(self, level: float):
        """Sends one complete protocol frame (2x variable signal, 2x constant signal)."""
        var_pulses = self._get_var_pulses(level)

        for _ in range(2):
            for pulse in var_pulses:
                pulse()
            self.pause()

        for _ in range(2):
            for pulse in self._const_pulses:
                pulse()
            self.pause()

    def _input_worker(self):
        """Background thread to read and validate user speed inputs."""
        while True:
            try:
                val = float(input())
                if self.MIN_LEVEL <= val <= self.MAX_LEVEL:
                    with self._lock:
                        self._target_level = val
                else:
                    print(f"Invalid level: Max is {self.MAX_LEVEL}, Min is {self.MIN_LEVEL}")
            except ValueError:
                print("Not a valid number")
            except EOFError:
                break

    def start_input_thread(self):
        t = threading.Thread(target=self._input_worker, daemon=True)
        t.start()

    def run(self):
        self.ser.off()
        sleep(1)

        # Startup ramp sequence
        for x in range(0, 100, 50):
            base_level = x / 100.0
            self._transmit_frame(base_level)
            print(f"Current level is {base_level}")

        last_printed_speed = None

        # Main control loop
        while True:
            with self._lock:
                self._current_speed = self._target_level

            self._transmit_frame(self._current_speed)

            # Only print to console when speed changes to avoid I/O blocking in the loop
            if self._current_speed != last_printed_speed:
                print(f"Current level is {self._current_speed}")
                last_printed_speed = self._current_speed

    def stop(self):
        print("\nStopping the Treadmill...")
        with self._lock:
            speed = self._current_speed

        # Gradually step down speed in 1.0 increments
        steps = int(speed)
        for step in range(1, steps + 1):
            next_speed = max(0.0, speed - step)
            self._transmit_frame(next_speed)
            print(f"Current level is {next_speed:.1f}")

        # Ensure final zero command is sent
        if speed > 0:
            self._transmit_frame(0.0)

        self.ser.off()
        self.ser.close()
        print("Treadmill has stopped")


if __name__ == "__main__":
    drive = TreadmillControl(pin=14)
    try:
        drive.start_input_thread()
        drive.run()
    except KeyboardInterrupt:
        drive.stop()
        sys.exit(0)
