# Reverse Engineering Treadmill Control

A Raspberry Pi based project for closed-loop feedback control of a Reach walking pad by replacing its original display board with a programmable interface to the treadmill’s motor controller.

> **Safety notice:** A treadmill contains hazardous mains voltage and a powerful moving belt. This project is for qualified users working with the exact compatible hardware. Disconnect AC power before opening the treadmill, keep all mains circuitry enclosed, and do not bypass the treadmill’s emergency-stop or other safety systems. Confirm the electrical interface and signal levels against the actual controller before connecting a Raspberry Pi. Do not use the setup with a person on the belt until it has been professionally reviewed and tested.

## Project overview

The Reach walking pad uses a 2 HP permanent-magnet DC motor and an MC2 v3.1 motor controller. Its original display board communicates speed and mode commands to the controller, while receiving feedback. This project explores replacing that display board with a Raspberry Pi to enable programmable, terminal-based control.

The Raspberry Pi sends a pulse-width-encoded signal to the motor controller on the GPIO 17 as the signal and GPIO 4 receives the feedback from encoder. The display board shows the speed on the LED screen and transmits a PWM signal to the motor driver via the SEND pin. Additionally, it receives a feedback signal from the motor driver through the REV pin when the motor is operational. This feedback is crucial for maintaining consistent motor performance and preventing overheating or other potential issues.

<img width="850" height="500" alt="Treadmill-control-architecture" src="https://github.com/user-attachments/assets/8ce09adf-15bf-4b8a-9d8e-cc9e49ed036f" />


## Hardware Specifications

- Reach Walkez walking pad with MC2 v3.1 motor driver and LED display board
- RPi 5
- RPi OS on a microSD card
- 5V-5A power supply for RPi
- Pro-Range 400PPR Rotary Encoder
- Computer with SSH access for remote operation

## Hardware Setup

1. **Initial Setup** - Ensure the wall adapter is not connected to an AC source. Remove the treadmill cover as well as the display board using a screwdriver. Remove the black wire connector between the motor driver and display board.

2. **Raspberry Pi setup** - Install RPi imager on your pc, insert the microSD card and Flash the latest raspbian OS for your board. While flashing the OS, edit the default settings to add a hostname, user login credentials, wireless LAN details to auto-connect on boot and Enable SSH for remote connections. Connect the RPi power supply and the flashed microSD card and power on.

3. **Pin Connections** - Connect the RPi GPIO 17 to SEND pin on the motor driver, GPIO 4 to the REV pin and GND to GND. Connect GPIO 27 and GPIO 22 to the encoder signal wires A and B respectively. The Encoder can be powered separately or even through the RPi power and GND pins.

4. **Run the controller** - Connect your pc to the same network and run `ping <hostname>.local` with your RPi hostname to get the ip address of your RPi. Establish a remote connection with SSH by running
   ```
   ssh <hostname>@ip-address>
   ```
   Once the remote connection is established, Connect the AC power supply to the treadmill and run the control code. Review the control code and hardware assumptions before connecting the Pi to the controller.
   ```
   python3 treadmill_control.py
   ```

## Reverse Engineering Signal Protocol

| Oscilloscope signal | Decoded signal|
| --- | --- |
| <img width="500" height="200" alt="Treadmill-control-oscilloscope1" src="https://github.com/user-attachments/assets/30b182d5-3917-43a7-bfa5-d52547d0b3f0" /> | <img width="570" height="169" alt="image" src="https://github.com/user-attachments/assets/f7794261-6132-4ccf-9ddd-5d71e1eff099" /> |

* The above pictures depict a PWM signal recorded on an oscilloscope for the speed level of 2. The signal recorded is an inverted copy of the actual signal that is being sent to the motor driver module. The smallest high or low is 1.6ms wide and the slightly bigger one is 3.2ms wide.
* Each pulse width is 4.8ms but the duty cycle is not constant. Shorter pulse has a duty cycle of 33.33% while the longer pulse has a duty cycle of 66.66%. Let’s consider that each rising edge starts a pulse. If the pulse is the shorter one, it represents a logical 0. If it is longer pulse, it represents a logical 1. In the diagram, we are also considering that the first pulse is starting 3.2ms from the idle high state before the actual signal starts such that the first pulse can be logical 1.
* Using this logic, we can deduce the binary number from the PWM diagram as **`1010100010100`**. As we keep changing the speed, it is observed on the oscilloscope that only the last 7 pulses change while the first 6 pulses remain constant. From the above signal, the last 7 pulses combine to give a logical sequence of 1 and 0 as **`0010100`** which when converted its decimal value gives 20. This directly relates to the treadmill speed level of 2.0 at which the above signal is recorded. Similarly, other speed levels can also be decoded and then appropriate PWM signals can be generated using RPI to run our motor at a particular speed.
* The treadmill also has a slow start and requires a steady start signal, so to run it we have to send the varying pulses at zero speed level followed by the constant pulses. With an increment of 0.2, the speed is increased in a loop where varying signal is sent first and then the constant signal for each iteration. As it reaches speed level 1, the treadmill can be run at any desired speed.

## Verify before reproducing

- Confirming the exact motor-controller model and connector pinouts
- Verifying GPIO electrical levels and signal timing with suitable test equipment
- Testing the control program without a person on the belt
- Confirming reliable stop behavior and preserving all original safety features

## References

- [Decoding unknown serial data from a treadmill display board](https://forum.allaboutcircuits.com/threads/decoding-unknown-serial-data-from-treadmill-display-board.201499/)
- [Reading serial data from an oscilloscope](https://electronics.stackexchange.com/questions/17562/how-to-read-serial-data-from-oscilloscope)
