# Reverse Engineering Treadmill Control

A Raspberry Pi based project for closed-loop feedback control of a Reach walking pad by replacing its original display board with a programmable interface to the treadmill’s motor controller.

> **Safety notice:** A treadmill contains hazardous mains voltage and a powerful moving belt. This project is for qualified users working with the exact compatible hardware. Disconnect AC power before opening the treadmill, keep all mains circuitry enclosed, and do not bypass the treadmill’s emergency-stop or other safety systems. Confirm the electrical interface and signal levels against the actual controller before connecting a Raspberry Pi. Do not use the setup with a person on the belt until it has been professionally reviewed and tested.

## Project overview

The Reach walking pad described in the report uses a 2 HP permanent-magnet DC motor and an MC2 v3.1 motor controller. Its original display board communicates speed and mode commands to the controller, while receiving feedback. This project explores replacing that display board with a Raspberry Pi to enable programmable, terminal-based control.

The Raspberry Pi sends a pulse-width-encoded signal to the motor controller on the GPIO 14 as the signal and GPIO 15 is the feedback. The display board shows the speed on the LED screen and transmits a PWM signal to the motor driver via the SEND pin. Additionally, it receives a feedback signal from the motor driver through the REV pin when the motor is operational. This feedback is crucial for maintaining consistent motor performance and preventing overheating or other potential issues.

<img width="850" height="500" alt="Treadmill-control-architecture" src="https://github.com/user-attachments/assets/8ce09adf-15bf-4b8a-9d8e-cc9e49ed036f" />


## Hardware Specifications

- Reach walking pad with MC2 v3.1 motor driver and LED display board
- RPi 5
- RPi OS on a microSD card
- 5V-5A power supply for RPi
- Pro-Range 400PPR Rotary Encoder
- Computer with SSH access for remote operation

## Hardware Setup

## Software setup

The report’s software setup uses Raspberry Pi OS and SSH:

1. Flash Raspberry Pi OS to a microSD card using Raspberry Pi Imager.
2. Configure a hostname, user account, Wi-Fi, locale, and SSH access.
3. Boot the Pi and connect remotely over SSH.
4. Install and configure the GPIO library required by the control program.
5. Review the control code and hardware assumptions before connecting the Pi to the controller.

The report refers to a `treadmill_control.py` script, but the source code and dependency list are not included here. Add the project’s actual files, installation instructions, and tested library versions to this repository before treating these steps as complete.

## Running the controller

The report describes running the control script from the Pi’s home directory:

```bash
python treadmill_control.py
```

This command is illustrative; use the interpreter and setup instructions appropriate to the actual code. Test first with the motor controller disconnected or with a suitable non-powered test setup. Do not run unreviewed control code on an occupied treadmill.

## Reverse Engineering Signal Protocol

| Oscilloscope signal | Decoded signal|
| --- | --- |
| <img width="500" height="200" alt="Treadmill-control-oscilloscope1" src="https://github.com/user-attachments/assets/30b182d5-3917-43a7-bfa5-d52547d0b3f0" /> | <img width="570" height="169" alt="image" src="https://github.com/user-attachments/assets/f7794261-6132-4ccf-9ddd-5d71e1eff099" /> |

## Known limitations and verification needed

The report contains differing descriptions of speed increments and startup behavior. It mentions both 0.1 and 0.2 increments, and its pseudocode does not fully specify user input, feedback handling, safe stopping, or maximum-speed enforcement. Confirm these details against the source code and the specific treadmill before use.

Further validation should include:

- Confirming the exact motor-controller model and connector pinout
- Verifying GPIO electrical levels and signal timing with suitable test equipment
- Testing the control program without a person on the belt
- Confirming reliable stop behavior and preserving all original safety features
- Documenting tested operating limits and failure handling

## References

- [Decoding unknown serial data from a treadmill display board](https://forum.allaboutcircuits.com/threads/decoding-unknown-serial-data-from-treadmill-display-board.201499/)
- [Reading serial data from an oscilloscope](https://electronics.stackexchange.com/questions/17562/how-to-read-serial-data-from-oscilloscope)
