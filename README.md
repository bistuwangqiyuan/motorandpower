# RS-485 Motor Control & Tension Acquisition Schematic

KiCad schematic generator for a PC-controlled RS-485 motor system with tension data acquisition.

## System Overview

```
PC (USB) --> USB-to-RS485 Converter --> RS-485 Bus --> Servo Driver --> Motor
                                           |
                                           +--> MCU Node (STM32F103)
                                                  |
                                                  +--> HX711 ADC --> Load Cell (Tension)
```

### Three Modules

1. **USB-to-RS485 Converter** -- CH340G + MAX485, connects PC to RS-485 bus
2. **MCU Data Acquisition Node** -- STM32F103 + HX711 + MAX485, reads load cell and reports via RS-485
3. **Servo Motor Interface** -- RS-485 connectors for commercial servo driver

## Prerequisites

- **Python 3.6+** (standard library only, no external packages required)
- **KiCad 9.0+** installed (needed to open and edit the generated schematic)

## Generate the Schematic

```bash
python generate_schematic.py
```

This produces `motor_rs485_control.kicad_sch` in the current directory.

## Open in KiCad

1. Launch KiCad 9
2. Open the generated `.kicad_sch` file directly, or create a new project and replace the schematic file
3. Run ERC (Electrical Rules Check) to verify connectivity

## Component List

| Ref  | Value           | Description                     |
|------|-----------------|---------------------------------|
| U1   | CH340G          | USB to UART converter           |
| U2   | MAX485          | RS-485 transceiver (PC side)    |
| U3   | STM32F103C8T6   | Main MCU                        |
| U4   | MAX485          | RS-485 transceiver (MCU side)   |
| U5   | HX711           | 24-bit ADC for load cell        |
| U6   | AMS1117-3.3     | 3.3V LDO voltage regulator      |
| Y1   | 12MHz           | Crystal for CH340G              |
| Y2   | 8MHz            | Crystal for STM32               |
| J1   | USB_B           | USB Type-B connector            |
| J2   | RS485_BUS       | RS-485 bus connector (PC side)  |
| J3   | LOAD_CELL       | Load cell connector (4-wire)    |
| J4   | RS485_BUS       | RS-485 bus connector (MCU side) |
| J5   | PWR_IN          | DC 5V power input               |
| J6   | SWD             | SWD debug header                |
| J7   | RS485_SERVO     | RS-485 connector (servo side)   |
| J8   | MOTOR           | Motor connector                 |
