from gpiozero import DigitalOutputDevice, RotaryEncoder
from time import sleep, perf_counter
import threading
import sys

class PIDController:
    def __init__(self, kp: float, ki: float, kd: float, out_min: float, out_max: float):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.out_min = out_min
        self.out_max = out_max

        self._integral = 0.0
        self._prev_measurement = None

    def reset(self):
        self._integral = 0.0
        self._prev_measurement = None

    def update(self, setpoint: float, measurement: float, dt: float) -> float:
        if dt <= 0.0:
            return setpoint

        error = setpoint - measurement
        p_term = self.kp * error

        self._integral += error * dt
        max_integral = (self.out_max - self.out_min) / self.ki if self.ki > 0 else 0.0
        self._integral = max(-max_integral, min(max_integral, self._integral))
        i_term = self.ki * self._integral

        if self._prev_measurement is None:
            d_term = 0.0
        else:
            d_measurement = (measurement - self._prev_measurement) / dt
            d_term = -self.kd * d_measurement

        self._prev_measurement = measurement

        output = p_term + i_term + d_term
        return max(self.out_min, min(self.out_max, output))


class TreadmillControl:
    # Protocol timing constants (in seconds)
    SHORT_LOW = 0.0032
    SHORT_HIGH = 0.0016
    LONG_LOW = 0.0016
    LONG_HIGH = 0.0032
    PAUSE_TIME = 0.0368

    MIN_LEVEL = 0.0
    MAX_LEVEL = 8.0

    ENCODER_SAMPLE_DT = 0.05
    STEPS_PER_LEVEL_UNIT = 25.0
    VELOCITY_ALPHA = 0.35 # Low-pass filter smoothing factor

    KP = 0.65
    KI = 0.40
    KD = 0.02

    def __init__(self, signal_pin: int = 17, enc_a_pin: int = 27, enc_b_pin: int = 22):
        self.ser = DigitalOutputDevice(signal_pin)
        self.encoder = RotaryEncoder(enc_a_pin, enc_b_pin, max_steps=0)

        self._lock = threading.Lock()
        self._running = True

        self._target_level = 1.0
        self._measured_speed = 0.0 
        self._command_level = 1.0
        self._signal_cache = {}

        self.pid = PIDController(
            kp=self.KP,
            ki=self.KI,
            kd=self.KD,
            out_min=self.MIN_LEVEL,
            out_max=self.MAX_LEVEL
        )

        # Pre-compile the constant signal into a list of direct method calls
        const_bin = '1001100000000'
        self._const_pulses = self._compile_pulses(const_bin)

    @staticmethod
    def _precise_sleep(duration: float):
        """Hybrid sleep to minimize OS scheduler jitter on millisecond pulses."""
        end_time = perf_counter() + duration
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
        level_int = int(round(level * 10))
        level_int = max(0, min(80, level_int))
        if level_int not in self._signal_cache:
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

    def _encoder_worker(self):
        last_time = perf_counter()
        filtered_speed = 0.0

        while self._running:
            sleep(self.ENCODER_SAMPLE_DT)
            now = perf_counter()
            dt = now - last_time
            last_time = now

            steps = self.encoder.steps
            self.encoder.steps = 0

            raw_speed = (steps / dt) / self.STEPS_PER_LEVEL_UNIT
            filtered_speed = (
                self.VELOCITY_ALPHA * raw_speed
                + (1.0 - self.VELOCITY_ALPHA) * filtered_speed
            )

            with self._lock:
                target = self._target_level
                self._measured_speed = filtered_speed

                if target <= self.MIN_LEVEL:
                    self.pid.reset()
                    self._command_level = 0.0
                else:
                    pid_trim = self.pid.update(target, filtered_speed, dt)
                    self._command_level = round(pid_trim, 1)

    def _input_worker(self):
        while self._running:
            try:
                val = float(input())
                if self.MIN_LEVEL <= val <= self.MAX_LEVEL:
                    with self._lock:
                        self._target_level = round(val, 1)
                    print(f"Target setpoint updated to {val:.1f}")
                else:
                    print(f"Invalid level: Max is {self.MAX_LEVEL}, Min is {self.MIN_LEVEL}")
            except ValueError:
                print("Not a valid number")
            except EOFError:
                break

    def start_threads(self):
        enc_thread = threading.Thread(target=self._encoder_worker, name="EncoderPIDThread", daemon=True)
        inp_thread = threading.Thread(target=self._input_worker, name="InputThread", daemon=True)
        enc_thread.start()
        inp_thread.start()

    def run(self):
        self.ser.off()
        sleep(1)

        # Open-loop startup ramp sequence
        for x in range(0, 100, 50):
            base_level = x / 100.0
            self._transmit_frame(base_level)
            print(f"Startup ramp level: {base_level:.1f}")

        self.pid.reset()
        last_log_time = perf_counter()

        # Main closed-loop transmission loop
        while self._running:
            with self._lock:
                cmd = self._command_level
                meas = self._measured_speed
                target = self._target_level

            self._transmit_frame(cmd)

            now = perf_counter()
            if now - last_log_time >= 0.5:
                print(f"Target: {target:.1f} | Measured: {meas:.2f} | PID Cmd: {cmd:.1f}")
                last_log_time = now

    def stop(self):
        print("\nStopping the Treadmill...")
        self._running = False

        with self._lock:
            speed = self._command_level

        steps = int(speed)
        for step in range(1, steps + 1):
            next_speed = max(0.0, speed - step)
            self._transmit_frame(next_speed)
            print(f"Ramp down level: {next_speed:.1f}")

        if speed > 0:
            self._transmit_frame(0.0)

        self.ser.off()
        self.ser.close()
        self.encoder.close()
        print("Treadmill has stopped")


if __name__ == "__main__":
    drive = TreadmillControl(signal_pin=17, enc_a_pin=27, enc_b_pin=22)
    try:
        drive.start_threads()
        drive.run()
    except KeyboardInterrupt:
        drive.stop()
        sys.exit(0)
