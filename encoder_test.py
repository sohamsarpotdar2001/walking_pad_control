from gpiozero import RotaryEncoder, LED
from time import sleep, perf_counter
import sys

# Pin definitions
LED_PIN = 4
ENC_A_PIN = 27
ENC_B_PIN = 22

# Sampling interval in seconds (20 Hz)
SAMPLE_DT = 0.05


def main():
    led = LED(LED_PIN)
    encoder = RotaryEncoder(ENC_A_PIN, ENC_B_PIN, max_steps=0)

    total_steps = 0
    last_time = perf_counter()

    print(f"Testing RotaryEncoder on GPIO {ENC_A_PIN} (A) & GPIO {ENC_B_PIN} (B)")
    print(f"LED indicator active on GPIO {LED_PIN}")
    print("Rotate the encoder shaft. Press Ctrl+C to exit.\n")

    try:
        while True:
            sleep(SAMPLE_DT)
            now = perf_counter()
            dt = now - last_time
            last_time = now

            delta_steps = encoder.steps
            encoder.steps = 0

            if delta_steps != 0:
                total_steps += delta_steps
                steps_per_sec = delta_steps / dt
                direction = "CW (+)" if delta_steps > 0 else "CCW (-)"

                # Blink LED briefly on movement
                led.on()
                print(
                    f"Direction: {direction:<7} | "
                    f"Delta: {delta_steps:+4d} | "
                    f"Total: {total_steps:6d} | "
                    f"Speed: {steps_per_sec:7.1f} steps/s"
                )
            else:
                led.off()

    except KeyboardInterrupt:
        print("\nExiting test...")
    finally:
        led.off()
        led.close()
        encoder.close()
        print("GPIO pins cleaned up.")


if __name__ == "__main__":
    main()
