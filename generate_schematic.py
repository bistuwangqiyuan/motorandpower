#!/usr/bin/env python3
"""
RS-485 Motor Control & Tension Acquisition Schematic Generator

Generates a KiCad 9 schematic (.kicad_sch) for:
  Module 1: USB-to-RS485 converter (CH340G + MAX485)
  Module 2: MCU data acquisition node (STM32F103C8T6 + HX711 + MAX485)
  Module 3: Servo motor interface connectors

Output: motor_rs485_control.kicad_sch
"""

import uuid as _uuid
import os
import sys

GRID = 1.27  # KiCad grid unit in mm


def uid():
    return str(_uuid.uuid4())


def pin_schematic_pos(sx, sy, s_angle, px, py):
    """Transform symbol-space pin (px,py) to schematic-space given placement (sx,sy,angle)."""
    if s_angle == 0:
        return (sx + px, sy - py)
    elif s_angle == 90:
        return (sx + py, sy + px)
    elif s_angle == 180:
        return (sx - px, sy + py)
    elif s_angle == 270:
        return (sx - py, sy - px)
    return (sx + px, sy - py)


# ---------------------------------------------------------------------------
#  S-expression helpers
# ---------------------------------------------------------------------------

def s_wire(x1, y1, x2, y2):
    return (
        f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))\n'
        f'    (stroke (width 0) (type default))\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )


def s_junction(x, y):
    return (
        f'  (junction (at {x:.2f} {y:.2f}) (diameter 0) (color 0 0 0 0)\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )


def s_label(name, x, y, angle=0):
    return (
        f'  (label "{name}" (at {x:.2f} {y:.2f} {angle})\n'
        f'    (effects (font (size 1.27 1.27)))\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )


def s_global_label(name, x, y, shape="bidirectional", angle=0):
    return (
        f'  (global_label "{name}" (shape {shape}) (at {x:.2f} {y:.2f} {angle})\n'
        f'    (effects (font (size 1.27 1.27)))\n'
        f'    (uuid "{uid()}")\n'
        f'    (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0)\n'
        f'      (effects (font (size 1.27 1.27))) (hide yes)\n'
        f'    )\n'
        f'  )'
    )


def s_no_connect(x, y):
    return (
        f'  (no_connect (at {x:.2f} {y:.2f}) (uuid "{uid()}"))'
    )


def s_text(text, x, y, angle=0, size=2.54):
    escaped = text.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')
    return (
        f'  (text "{escaped}" (at {x:.2f} {y:.2f} {angle})\n'
        f'    (effects (font (size {size:.2f} {size:.2f}) bold))\n'
        f'    (uuid "{uid()}")\n'
        f'  )'
    )


def s_property(name, value, pid, x, y, angle=0, size=1.27, hide=False):
    hide_str = " (hide yes)" if hide else ""
    return (
        f'    (property "{name}" "{value}" (at {x:.2f} {y:.2f} {angle})\n'
        f'      (effects (font (size {size:.2f} {size:.2f}))){hide_str}\n'
        f'    )'
    )


# ---------------------------------------------------------------------------
#  Symbol instance builder
# ---------------------------------------------------------------------------

def s_component(lib_id, ref, value, x, y, angle=0, unit=1,
                footprint="", pin_numbers=None, mirror_x=False, is_power=False,
                body_half_height=None):
    """Build a symbol instance S-expression."""
    mirror = ""
    if mirror_x:
        mirror = " (mirror x)"

    ref_prefix = "#PWR" if is_power else ref.rstrip("0123456789")
    if body_half_height is not None:
        ref_y_off = -(body_half_height + 2.54)
        val_y_off = body_half_height + 2.54
    elif is_power:
        ref_y_off = -1.27
        val_y_off = 1.27
    else:
        ref_y_off = -3.81
        val_y_off = 3.81

    ref_x = x
    ref_y = y + ref_y_off
    val_x = x
    val_y = y + val_y_off

    pin_strs = ""
    if pin_numbers:
        for pn in pin_numbers:
            pin_strs += f'    (pin "{pn}" (uuid "{uid()}"))\n'

    return (
        f'  (symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} {angle}){mirror}\n'
        f'    (unit {unit})\n'
        f'    (exclude_from_sim no)\n'
        f'    (in_bom {"no" if is_power else "yes"})\n'
        f'    (on_board {"no" if is_power else "yes"})\n'
        f'    (dnp no)\n'
        f'    (uuid "{uid()}")\n'
        f'{s_property("Reference", ref, 0, ref_x, ref_y, angle, hide=is_power)}\n'
        f'{s_property("Value", value, 1, val_x, val_y, angle)}\n'
        f'{s_property("Footprint", footprint, 2, x, y, 0, hide=True)}\n'
        f'{s_property("Datasheet", "~", 3, x, y, 0, hide=True)}\n'
        f'{pin_strs}'
        f'    (instances\n'
        f'      (project "motor_rs485_control"\n'
        f'        (path "/" (reference "{ref}") (unit {unit}))\n'
        f'      )\n'
        f'    )\n'
        f'  )'
    )


# ---------------------------------------------------------------------------
#  Library symbol definitions
# ---------------------------------------------------------------------------

def lib_sym_resistor():
    return '''    (symbol "Device:R"
      (pin_numbers (hide yes))
      (pin_names (offset 0))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "R" (at -1.27 0 90) (effects (font (size 1.27 1.27))))
      (property "Value" "R" (at 1.27 0 90) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at -1.778 0 90) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (symbol "R_0_1"
        (polyline (pts (xy 0 -2.286) (xy 0 -2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 2.286) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (rectangle (start -1.016 -2.286) (end 1.016 2.286) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "R_1_1"
        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )'''

R_PINS = {"1": (0, 3.81), "2": (0, -3.81)}


def lib_sym_capacitor():
    return '''    (symbol "Device:C"
      (pin_numbers (hide yes))
      (pin_names (offset 0.254))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "C" (at 0.635 2.54 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" "C" (at 0.635 -2.54 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Footprint" "" (at 0.9652 -3.81 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (symbol "C_0_1"
        (polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.508) (type default)) (fill (type none)))
        (polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.508) (type default)) (fill (type none)))
      )
      (symbol "C_1_1"
        (pin passive line (at 0 3.81 270) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 0 -3.81 90) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )'''

C_PINS = {"1": (0, 3.81), "2": (0, -3.81)}


def lib_sym_crystal():
    return '''    (symbol "Device:Crystal"
      (pin_numbers (hide yes))
      (pin_names (offset 1.016) (hide yes))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "Y" (at 0 3.81 0) (effects (font (size 1.27 1.27))))
      (property "Value" "Crystal" (at 0 -3.81 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (symbol "Crystal_0_1"
        (rectangle (start -2.032 -1.524) (end 2.032 1.524) (stroke (width 0.3048) (type default)) (fill (type none)))
        (polyline (pts (xy -2.54 -1.778) (xy -2.54 1.778)) (stroke (width 0.3048) (type default)) (fill (type none)))
        (polyline (pts (xy 2.54 -1.778) (xy 2.54 1.778)) (stroke (width 0.3048) (type default)) (fill (type none)))
      )
      (symbol "Crystal_1_1"
        (pin passive line (at -5.08 0 0) (length 2.54) (name "1" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 5.08 0 180) (length 2.54) (name "2" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )'''

CRYSTAL_PINS = {"1": (-5.08, 0), "2": (5.08, 0)}


def _make_ic_lib_symbol(name, left_pins, right_pins, width=10.16):
    """Generate an IC box symbol with pins on left and right sides."""
    n = max(len(left_pins), len(right_pins))
    height = (n + 1) * 2.54
    hh = height / 2
    hw = width / 2
    pin_len = 2.54

    body_lines = (
        f'        (rectangle (start {-hw:.2f} {-hh:.2f}) (end {hw:.2f} {hh:.2f})\n'
        f'          (stroke (width 0.254) (type default)) (fill (type background)))'
    )

    pin_lines = []
    for i, (num, pname, ptype) in enumerate(left_pins):
        y = hh - (i + 1) * 2.54 + 1.27
        x = -hw - pin_len
        pin_lines.append(
            f'        (pin {ptype} line (at {x:.2f} {y:.2f} 0) (length {pin_len:.2f})'
            f' (name "{pname}" (effects (font (size 1.016 1.016))))'
            f' (number "{num}" (effects (font (size 1.016 1.016)))))'
        )
    for i, (num, pname, ptype) in enumerate(right_pins):
        y = hh - (i + 1) * 2.54 + 1.27
        x = hw + pin_len
        pin_lines.append(
            f'        (pin {ptype} line (at {x:.2f} {y:.2f} 180) (length {pin_len:.2f})'
            f' (name "{pname}" (effects (font (size 1.016 1.016))))'
            f' (number "{num}" (effects (font (size 1.016 1.016)))))'
        )

    ref_prefix = name.split(":")[-1][0] if ":" in name else "U"
    if name.startswith("Connector"):
        ref_prefix = "J"

    return (
        f'    (symbol "{name}"\n'
        f'      (pin_names (offset 1.016))\n'
        f'      (exclude_from_sim no)\n'
        f'      (in_bom yes)\n'
        f'      (on_board yes)\n'
        f'      (property "Reference" "{ref_prefix}" (at 0 {hh + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))\n'
        f'      (property "Value" "{name.split(":")[-1]}" (at 0 {-hh - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))\n'
        f'      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
        f'      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))\n'
        f'      (symbol "{name.split(":")[-1]}_0_1"\n'
        f'{body_lines}\n'
        f'      )\n'
        f'      (symbol "{name.split(":")[-1]}_1_1"\n'
        + "\n".join(pin_lines) + "\n"
        f'      )\n'
        f'    )'
    )


def _ic_pin_map(left_pins, right_pins, width=10.16):
    """Build pin-number -> (sym_x, sym_y) map matching _make_ic_lib_symbol layout."""
    n = max(len(left_pins), len(right_pins))
    height = (n + 1) * 2.54
    hh = height / 2
    hw = width / 2
    pin_len = 2.54
    m = {}
    for i, (num, _, _) in enumerate(left_pins):
        y = hh - (i + 1) * 2.54 + 1.27
        x = -hw - pin_len
        m[str(num)] = (x, y)
    for i, (num, _, _) in enumerate(right_pins):
        y = hh - (i + 1) * 2.54 + 1.27
        x = hw + pin_len
        m[str(num)] = (x, y)
    return m


# --- MAX485 ---

MAX485_LEFT = [
    ("1", "RO", "output"),
    ("2", "~{RE}", "input"),
    ("3", "DE", "input"),
    ("4", "DI", "input"),
]
MAX485_RIGHT = [
    ("8", "VCC", "power_in"),
    ("7", "B", "passive"),
    ("6", "A", "passive"),
    ("5", "GND", "power_in"),
]

def lib_sym_max485():
    return _make_ic_lib_symbol("Interface_UART:MAX485", MAX485_LEFT, MAX485_RIGHT)

MAX485_PINS = _ic_pin_map(MAX485_LEFT, MAX485_RIGHT)


# --- CH340G ---

CH340G_LEFT = [
    ("1", "GND", "power_in"),
    ("2", "TXD", "output"),
    ("3", "RXD", "input"),
    ("4", "V3", "power_out"),
    ("5", "UD+", "bidirectional"),
    ("6", "UD-", "bidirectional"),
    ("7", "XI", "input"),
    ("8", "XO", "output"),
]
CH340G_RIGHT = [
    ("16", "VCC", "power_in"),
    ("15", "R232", "input"),
    ("14", "~{RTS}", "output"),
    ("13", "~{DTR}", "output"),
    ("12", "~{DCD}", "input"),
    ("11", "~{RI}", "input"),
    ("10", "~{DSR}", "input"),
    ("9", "~{CTS}", "input"),
]

def lib_sym_ch340g():
    return _make_ic_lib_symbol("Interface_USB:CH340G", CH340G_LEFT, CH340G_RIGHT)

CH340G_PINS = _ic_pin_map(CH340G_LEFT, CH340G_RIGHT)


# --- STM32F103C8T6 (simplified) ---

STM32_LEFT = [
    ("24", "VDD", "power_in"),
    ("9", "VDDA", "power_in"),
    ("7", "NRST", "input"),
    ("5", "OSC_IN", "input"),
    ("6", "OSC_OUT", "output"),
    ("29", "PA8", "bidirectional"),
    ("30", "PA9", "bidirectional"),
    ("31", "PA10", "bidirectional"),
]
STM32_RIGHT = [
    ("23", "VSS", "power_in"),
    ("8", "VSSA", "power_in"),
    ("44", "BOOT0", "input"),
    ("34", "PA13", "bidirectional"),
    ("37", "PA14", "bidirectional"),
    ("42", "PB6", "bidirectional"),
    ("43", "PB7", "bidirectional"),
    ("1", "VBAT", "power_in"),
]

def lib_sym_stm32():
    return _make_ic_lib_symbol("MCU_ST:STM32F103C8T6", STM32_LEFT, STM32_RIGHT, width=12.70)

STM32_PINS = _ic_pin_map(STM32_LEFT, STM32_RIGHT, width=12.70)


# --- HX711 ---

HX711_LEFT = [
    ("16", "DVDD", "power_in"),
    ("3", "AVDD", "power_in"),
    ("1", "VSUP", "power_out"),
    ("8", "INA+", "input"),
    ("7", "INA-", "input"),
    ("5", "AGND", "power_in"),
]
HX711_RIGHT = [
    ("12", "DOUT", "output"),
    ("11", "PD_SCK", "input"),
    ("15", "RATE", "input"),
    ("14", "XI", "input"),
    ("13", "XO", "output"),
    ("2", "BASE", "passive"),
]

def lib_sym_hx711():
    return _make_ic_lib_symbol("Analog_ADC:HX711", HX711_LEFT, HX711_RIGHT)

HX711_PINS = _ic_pin_map(HX711_LEFT, HX711_RIGHT)


# --- AMS1117-3.3 ---

AMS1117_LEFT = [
    ("3", "VIN", "power_in"),
    ("1", "GND", "power_in"),
]
AMS1117_RIGHT = [
    ("2", "VOUT", "power_out"),
]

def lib_sym_ams1117():
    return _make_ic_lib_symbol("Regulator_Linear:AMS1117-3.3", AMS1117_LEFT, AMS1117_RIGHT, width=7.62)

AMS1117_PINS = _ic_pin_map(AMS1117_LEFT, AMS1117_RIGHT, width=7.62)


# --- USB Type-B connector ---

USB_B_LEFT = [
    ("1", "VBUS", "power_out"),
    ("2", "D-", "passive"),
    ("3", "D+", "passive"),
    ("4", "GND", "power_in"),
    ("5", "Shield", "passive"),
]
USB_B_RIGHT = []

def lib_sym_usb_b():
    return _make_ic_lib_symbol("Connector:USB_B", USB_B_LEFT, USB_B_RIGHT, width=5.08)

USB_B_PINS = _ic_pin_map(USB_B_LEFT, USB_B_RIGHT, width=5.08)


# --- Generic connectors ---

def _conn_pins(n):
    return [(str(i+1), f"Pin_{i+1}", "passive") for i in range(n)]


def lib_sym_conn(n):
    left = _conn_pins(n)
    return _make_ic_lib_symbol(f"Connector_Generic:Conn_01x{n:02d}", left, [], width=5.08)


def conn_pin_map(n):
    return _ic_pin_map(_conn_pins(n), [], width=5.08)

CONN2_PINS = conn_pin_map(2)
CONN3_PINS = conn_pin_map(3)
CONN4_PINS = conn_pin_map(4)


# --- Power symbols ---

def lib_sym_power_5v():
    return '''    (symbol "power:+5V"
      (power)
      (pin_numbers (hide yes))
      (pin_names (offset 0) (hide yes))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Value" "+5V" (at 0 3.556 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (symbol "+5V_0_1"
        (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 0) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "+5V_1_1"
        (pin power_in line (at 0 0 90) (length 0) (name "+5V" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
      )
    )'''


def lib_sym_power_3v3():
    return '''    (symbol "power:+3V3"
      (power)
      (pin_numbers (hide yes))
      (pin_names (offset 0) (hide yes))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Value" "+3V3" (at 0 3.556 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (symbol "+3V3_0_1"
        (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 0) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "+3V3_1_1"
        (pin power_in line (at 0 0 90) (length 0) (name "+3V3" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
      )
    )'''


def lib_sym_gnd():
    return '''    (symbol "power:GND"
      (power)
      (pin_numbers (hide yes))
      (pin_names (offset 0) (hide yes))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Value" "GND" (at 0 -3.556 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27))) (hide yes))
      (symbol "GND_0_1"
        (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27))
          (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "GND_1_1"
        (pin power_in line (at 0 0 270) (length 0) (name "GND" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
      )
    )'''


# ---------------------------------------------------------------------------
#  Schematic builder
# ---------------------------------------------------------------------------

class SchematicBuilder:
    def __init__(self):
        self.elements = []
        self._pwr_idx = 0

    def add(self, *items):
        self.elements.extend(items)

    def pwr_ref(self):
        self._pwr_idx += 1
        return f"#PWR{self._pwr_idx:03d}"

    def place_power(self, kind, x, y):
        """Place a +5V, +3V3, or GND symbol and return the connection point."""
        lib_id = f"power:{kind}"
        ref = self.pwr_ref()
        self.add(s_component(lib_id, ref, kind, x, y, pin_numbers=["1"], is_power=True))
        return (x, y)

    def wire_to_label(self, pin_pos, label_name, direction="left", length=5.08):
        """Draw a short wire from a pin and place a label at the end."""
        px, py = pin_pos
        if direction == "left":
            ex = px - length
            self.add(s_wire(px, py, ex, py))
            self.add(s_label(label_name, ex, py, 180))
        elif direction == "right":
            ex = px + length
            self.add(s_wire(px, py, ex, py))
            self.add(s_label(label_name, ex, py, 0))
        elif direction == "up":
            ey = py - length
            self.add(s_wire(px, py, px, ey))
            self.add(s_label(label_name, px, ey, 90))
        elif direction == "down":
            ey = py + length
            self.add(s_wire(px, py, px, ey))
            self.add(s_label(label_name, px, ey, 270))

    def wire_to_power(self, pin_pos, kind, direction="up", length=5.08):
        """Wire from a pin to a power symbol."""
        px, py = pin_pos
        if direction == "up":
            ey = py - length
            self.add(s_wire(px, py, px, ey))
            self.place_power(kind, px, ey)
        elif direction == "down":
            ey = py + length
            self.add(s_wire(px, py, px, ey))
            self.place_power(kind, px, ey)
        elif direction == "left":
            ex = px - length
            self.add(s_wire(px, py, ex, py))
            self.place_power(kind, ex, py)
        elif direction == "right":
            ex = px + length
            self.add(s_wire(px, py, ex, py))
            self.place_power(kind, ex, py)

    def wire_between(self, p1, p2):
        """Draw a wire between two points. Uses L-shaped routing if needed."""
        x1, y1 = p1
        x2, y2 = p2
        if abs(x1 - x2) < 0.01 or abs(y1 - y2) < 0.01:
            self.add(s_wire(x1, y1, x2, y2))
        else:
            self.add(s_wire(x1, y1, x2, y1))
            self.add(s_wire(x2, y1, x2, y2))


def get_pin(comp_x, comp_y, comp_angle, pin_map, pin_num):
    """Get schematic position of a pin."""
    sx, sy = pin_map[str(pin_num)]
    return pin_schematic_pos(comp_x, comp_y, comp_angle, sx, sy)


# ---------------------------------------------------------------------------
#  Module 1: USB-to-RS485 Converter
# ---------------------------------------------------------------------------

def build_module1(sb: SchematicBuilder):
    sb.add(s_text("Module 1: USB-to-RS485 Converter", 25.40, 20.32))

    # --- J1: USB Type-B connector ---
    j1_x, j1_y = 38.10, 45.72
    sb.add(s_component("Connector:USB_B", "J1", "USB_B", j1_x, j1_y,
                        pin_numbers=["1","2","3","4","5"],
                        body_half_height=7.62))

    j1p = lambda n: get_pin(j1_x, j1_y, 0, USB_B_PINS, n)

    # USB VBUS -> +5V
    sb.wire_to_power(j1p(1), "+5V", "left", 5.08)
    # USB GND -> GND
    sb.wire_to_power(j1p(4), "GND", "left", 5.08)
    # USB Shield -> GND
    sb.wire_to_power(j1p(5), "GND", "left", 5.08)
    # USB D- and D+ -> labels to CH340G
    sb.wire_to_label(j1p(2), "USB_DM", "right", 5.08)
    sb.wire_to_label(j1p(3), "USB_DP", "right", 5.08)

    # --- U1: CH340G ---
    u1_x, u1_y = 73.66, 45.72
    sb.add(s_component("Interface_USB:CH340G", "U1", "CH340G", u1_x, u1_y,
                        pin_numbers=[str(i) for i in range(1, 17)],
                        body_half_height=11.43))

    u1p = lambda n: get_pin(u1_x, u1_y, 0, CH340G_PINS, n)

    # CH340G GND (pin 1) -> GND
    sb.wire_to_power(u1p(1), "GND", "left", 3.81)
    # CH340G VCC (pin 16) -> +5V
    sb.wire_to_power(u1p(16), "+5V", "right", 3.81)
    # CH340G TXD (pin 2) -> label
    sb.wire_to_label(u1p(2), "UART1_TX", "left", 5.08)
    # CH340G RXD (pin 3) -> label
    sb.wire_to_label(u1p(3), "UART1_RX", "left", 5.08)
    # CH340G V3 (pin 4) -> decoupling cap (label)
    sb.wire_to_label(u1p(4), "CH340_V3", "left", 5.08)
    # CH340G UD+ (pin 5) -> USB_DP
    sb.wire_to_label(u1p(5), "USB_DP", "left", 5.08)
    # CH340G UD- (pin 6) -> USB_DM
    sb.wire_to_label(u1p(6), "USB_DM", "left", 5.08)
    # CH340G XI (pin 7) -> label
    sb.wire_to_label(u1p(7), "XI_1", "left", 5.08)
    # CH340G XO (pin 8) -> label
    sb.wire_to_label(u1p(8), "XO_1", "left", 5.08)
    # CH340G RTS (pin 14) -> DE control
    sb.wire_to_label(u1p(14), "DE_1", "right", 5.08)

    # No-connects for unused CH340G pins
    for pin_n in [15, 13, 12, 11, 10, 9]:
        sb.add(s_no_connect(*u1p(pin_n)))

    # --- Y1: 12MHz Crystal (below CH340G with clearance) ---
    y1_x, y1_y = 60.96, 76.20
    sb.add(s_component("Device:Crystal", "Y1", "12MHz", y1_x, y1_y,
                        pin_numbers=["1","2"]))
    y1p = lambda n: get_pin(y1_x, y1_y, 0, CRYSTAL_PINS, n)
    sb.wire_to_label(y1p(1), "XI_1", "left", 3.81)
    sb.wire_to_label(y1p(2), "XO_1", "right", 3.81)

    # --- C1, C2: Crystal load capacitors ---
    c1_x, c1_y = 53.34, 88.90
    sb.add(s_component("Device:C", "C1", "22pF", c1_x, c1_y, pin_numbers=["1","2"]))
    c1p = lambda n: get_pin(c1_x, c1_y, 0, C_PINS, n)
    sb.wire_to_label(c1p(1), "XI_1", "up", 3.81)
    sb.wire_to_power(c1p(2), "GND", "down", 3.81)

    c2_x, c2_y = 68.58, 88.90
    sb.add(s_component("Device:C", "C2", "22pF", c2_x, c2_y, pin_numbers=["1","2"]))
    c2p = lambda n: get_pin(c2_x, c2_y, 0, C_PINS, n)
    sb.wire_to_label(c2p(1), "XO_1", "up", 3.81)
    sb.wire_to_power(c2p(2), "GND", "down", 3.81)

    # --- C3: Decoupling for CH340G V3 ---
    c3_x, c3_y = 58.42, 30.48
    sb.add(s_component("Device:C", "C3", "100nF", c3_x, c3_y, pin_numbers=["1","2"]))
    c3p = lambda n: get_pin(c3_x, c3_y, 0, C_PINS, n)
    sb.wire_to_label(c3p(1), "CH340_V3", "up", 3.81)
    sb.wire_to_power(c3p(2), "GND", "down", 3.81)

    # --- C4: Bulk decoupling for CH340G VCC ---
    c4_x, c4_y = 88.90, 30.48
    sb.add(s_component("Device:C", "C4", "10uF", c4_x, c4_y, pin_numbers=["1","2"]))
    c4p = lambda n: get_pin(c4_x, c4_y, 0, C_PINS, n)
    sb.wire_to_power(c4p(1), "+5V", "up", 3.81)
    sb.wire_to_power(c4p(2), "GND", "down", 3.81)

    # --- U2: MAX485 (PC side) ---
    u2_x, u2_y = 114.30, 45.72
    sb.add(s_component("Interface_UART:MAX485", "U2", "MAX485", u2_x, u2_y,
                        pin_numbers=["1","2","3","4","5","6","7","8"],
                        body_half_height=6.35))

    u2p = lambda n: get_pin(u2_x, u2_y, 0, MAX485_PINS, n)

    # RO -> UART1_RX (received data goes to CH340G RXD)
    sb.wire_to_label(u2p(1), "UART1_RX", "left", 5.08)
    # ~RE -> DE_1 (tied with DE)
    sb.wire_to_label(u2p(2), "DE_1", "left", 5.08)
    # DE -> DE_1
    sb.wire_to_label(u2p(3), "DE_1", "left", 5.08)
    # DI -> UART1_TX (data to transmit comes from CH340G TXD)
    sb.wire_to_label(u2p(4), "UART1_TX", "left", 5.08)
    # VCC -> +5V
    sb.wire_to_power(u2p(8), "+5V", "right", 3.81)
    # GND -> GND
    sb.wire_to_power(u2p(5), "GND", "right", 3.81)
    # A -> RS485_A
    sb.wire_to_label(u2p(6), "RS485_A", "right", 5.08)
    # B -> RS485_B
    sb.wire_to_label(u2p(7), "RS485_B", "right", 5.08)

    # --- R1: 120 ohm termination between A and B ---
    r1_x, r1_y = 137.16, 45.72
    sb.add(s_component("Device:R", "R1", "120", r1_x, r1_y, angle=90,
                        pin_numbers=["1","2"]))
    r1p = lambda n: get_pin(r1_x, r1_y, 90, R_PINS, n)
    sb.wire_to_label(r1p(1), "RS485_A", "right", 3.81)
    sb.wire_to_label(r1p(2), "RS485_B", "left", 3.81)

    # --- J2: RS-485 bus connector (3-pin: A, B, GND) ---
    j2_x, j2_y = 149.86, 45.72
    sb.add(s_component("Connector_Generic:Conn_01x03", "J2", "RS485_BUS", j2_x, j2_y,
                        pin_numbers=["1","2","3"], body_half_height=5.08))
    j2p = lambda n: get_pin(j2_x, j2_y, 0, CONN3_PINS, n)
    sb.wire_to_label(j2p(1), "RS485_A", "left", 5.08)
    sb.wire_to_label(j2p(2), "RS485_B", "left", 5.08)
    sb.wire_to_power(j2p(3), "GND", "left", 5.08)

    # --- C5: Decoupling for MAX485 ---
    c5_x, c5_y = 119.38, 30.48
    sb.add(s_component("Device:C", "C5", "100nF", c5_x, c5_y, pin_numbers=["1","2"]))
    c5p = lambda n: get_pin(c5_x, c5_y, 0, C_PINS, n)
    sb.wire_to_power(c5p(1), "+5V", "up", 3.81)
    sb.wire_to_power(c5p(2), "GND", "down", 3.81)


# ---------------------------------------------------------------------------
#  Module 2: MCU Data Acquisition Node
# ---------------------------------------------------------------------------

def build_module2(sb: SchematicBuilder):
    sb.add(s_text("Module 2: MCU Data Acquisition Node", 25.40, 96.52))

    # ---- Power supply sub-section ----

    j5_x, j5_y = 33.02, 114.30
    sb.add(s_component("Connector_Generic:Conn_01x02", "J5", "PWR_IN", j5_x, j5_y,
                        pin_numbers=["1","2"], body_half_height=3.81))
    j5p = lambda n: get_pin(j5_x, j5_y, 0, CONN2_PINS, n)
    sb.wire_to_label(j5p(1), "VIN_5V", "left", 3.81)
    sb.wire_to_power(j5p(2), "GND", "left", 3.81)

    u6_x, u6_y = 58.42, 114.30
    sb.add(s_component("Regulator_Linear:AMS1117-3.3", "U6", "AMS1117-3.3", u6_x, u6_y,
                        pin_numbers=["1","2","3"], body_half_height=3.81))
    u6p = lambda n: get_pin(u6_x, u6_y, 0, AMS1117_PINS, n)
    sb.wire_to_label(u6p(3), "VIN_5V", "left", 5.08)
    sb.wire_to_power(u6p(1), "GND", "down", 5.08)
    sb.wire_to_power(u6p(2), "+3V3", "right", 5.08)

    c6_x, c6_y = 40.64, 129.54
    sb.add(s_component("Device:C", "C6", "10uF", c6_x, c6_y, pin_numbers=["1","2"]))
    c6p = lambda n: get_pin(c6_x, c6_y, 0, C_PINS, n)
    sb.wire_to_label(c6p(1), "VIN_5V", "up", 3.81)
    sb.wire_to_power(c6p(2), "GND", "down", 3.81)

    c7_x, c7_y = 71.12, 129.54
    sb.add(s_component("Device:C", "C7", "10uF", c7_x, c7_y, pin_numbers=["1","2"]))
    c7p = lambda n: get_pin(c7_x, c7_y, 0, C_PINS, n)
    sb.wire_to_power(c7p(1), "+3V3", "up", 3.81)
    sb.wire_to_power(c7p(2), "GND", "down", 3.81)

    sb.add(s_label("VIN_5V", 33.02, 106.68, 0))

    # ---- STM32 MCU (moved right for clearance) ----

    u3_x, u3_y = 124.46, 160.02
    sb.add(s_component("MCU_ST:STM32F103C8T6", "U3", "STM32F103C8T6", u3_x, u3_y,
                        pin_numbers=["24","9","7","5","6","29","30","31",
                                     "23","8","44","34","37","42","43","1"],
                        body_half_height=11.43))
    u3p = lambda n: get_pin(u3_x, u3_y, 0, STM32_PINS, n)

    sb.wire_to_power(u3p(24), "+3V3", "left", 10.16)
    sb.wire_to_power(u3p(9), "+3V3", "left", 10.16)
    sb.wire_to_power(u3p(1), "+3V3", "right", 10.16)
    sb.wire_to_power(u3p(23), "GND", "right", 10.16)
    sb.wire_to_power(u3p(8), "GND", "right", 10.16)

    sb.wire_to_label(u3p(7), "MCU_NRST", "left", 10.16)
    sb.wire_to_label(u3p(5), "XI_2", "left", 10.16)
    sb.wire_to_label(u3p(6), "XO_2", "left", 10.16)
    sb.wire_to_label(u3p(29), "DE_2", "left", 10.16)
    sb.wire_to_label(u3p(30), "MCU_TX", "left", 10.16)
    sb.wire_to_label(u3p(31), "MCU_RX", "left", 10.16)

    sb.wire_to_power(u3p(44), "GND", "right", 10.16)
    sb.wire_to_label(u3p(34), "SWDIO", "right", 10.16)
    sb.wire_to_label(u3p(37), "SWCLK", "right", 10.16)
    sb.wire_to_label(u3p(42), "HX711_SCK", "right", 10.16)
    sb.wire_to_label(u3p(43), "HX711_DOUT", "right", 10.16)

    # R3: NRST pull-up (well left of STM32)
    r3_x, r3_y = 88.90, 137.16
    sb.add(s_component("Device:R", "R3", "10K", r3_x, r3_y, pin_numbers=["1","2"]))
    r3p = lambda n: get_pin(r3_x, r3_y, 0, R_PINS, n)
    sb.wire_to_power(r3p(1), "+3V3", "up", 3.81)
    sb.wire_to_label(r3p(2), "MCU_NRST", "down", 3.81)

    # Y2: 8MHz crystal (left of STM32 with clearance)
    y2_x, y2_y = 88.90, 160.02
    sb.add(s_component("Device:Crystal", "Y2", "8MHz", y2_x, y2_y,
                        pin_numbers=["1","2"]))
    y2p = lambda n: get_pin(y2_x, y2_y, 0, CRYSTAL_PINS, n)
    sb.wire_to_label(y2p(1), "XI_2", "left", 3.81)
    sb.wire_to_label(y2p(2), "XO_2", "right", 3.81)

    # C8, C9: crystal load caps (below crystal with spacing)
    c8_x, c8_y = 83.82, 175.26
    sb.add(s_component("Device:C", "C8", "20pF", c8_x, c8_y, pin_numbers=["1","2"]))
    c8p = lambda n: get_pin(c8_x, c8_y, 0, C_PINS, n)
    sb.wire_to_label(c8p(1), "XI_2", "up", 3.81)
    sb.wire_to_power(c8p(2), "GND", "down", 3.81)

    c9_x, c9_y = 93.98, 175.26
    sb.add(s_component("Device:C", "C9", "20pF", c9_x, c9_y, pin_numbers=["1","2"]))
    c9p = lambda n: get_pin(c9_x, c9_y, 0, C_PINS, n)
    sb.wire_to_label(c9p(1), "XO_2", "up", 3.81)
    sb.wire_to_power(c9p(2), "GND", "down", 3.81)

    # C10, C11: MCU decoupling (above STM32 with clearance)
    c10_x, c10_y = 109.22, 132.08
    sb.add(s_component("Device:C", "C10", "100nF", c10_x, c10_y, pin_numbers=["1","2"]))
    c10p = lambda n: get_pin(c10_x, c10_y, 0, C_PINS, n)
    sb.wire_to_power(c10p(1), "+3V3", "up", 3.81)
    sb.wire_to_power(c10p(2), "GND", "down", 3.81)

    c11_x, c11_y = 119.38, 132.08
    sb.add(s_component("Device:C", "C11", "100nF", c11_x, c11_y, pin_numbers=["1","2"]))
    c11p = lambda n: get_pin(c11_x, c11_y, 0, C_PINS, n)
    sb.wire_to_power(c11p(1), "+3V3", "up", 3.81)
    sb.wire_to_power(c11p(2), "GND", "down", 3.81)

    # ---- U4: MAX485 (MCU side, moved right for clearance) ----

    u4_x, u4_y = 175.26, 160.02
    sb.add(s_component("Interface_UART:MAX485", "U4", "MAX485", u4_x, u4_y,
                        pin_numbers=["1","2","3","4","5","6","7","8"],
                        body_half_height=6.35))
    u4p = lambda n: get_pin(u4_x, u4_y, 0, MAX485_PINS, n)

    sb.wire_to_label(u4p(1), "MCU_RX", "left", 7.62)
    sb.wire_to_label(u4p(2), "DE_2", "left", 7.62)
    sb.wire_to_label(u4p(3), "DE_2", "left", 7.62)
    sb.wire_to_label(u4p(4), "MCU_TX", "left", 7.62)
    sb.wire_to_power(u4p(8), "+5V", "up", 5.08)
    sb.wire_to_power(u4p(5), "GND", "right", 5.08)
    sb.wire_to_label(u4p(6), "RS485_A", "right", 7.62)
    sb.wire_to_label(u4p(7), "RS485_B", "right", 7.62)

    # C12: Decoupling for U4
    c12_x, c12_y = 180.34, 142.24
    sb.add(s_component("Device:C", "C12", "100nF", c12_x, c12_y, pin_numbers=["1","2"]))
    c12p = lambda n: get_pin(c12_x, c12_y, 0, C_PINS, n)
    sb.wire_to_power(c12p(1), "+5V", "up", 3.81)
    sb.wire_to_power(c12p(2), "GND", "down", 3.81)

    # R2: 120 ohm termination
    r2_x, r2_y = 200.66, 160.02
    sb.add(s_component("Device:R", "R2", "120", r2_x, r2_y, angle=90,
                        pin_numbers=["1","2"]))
    r2p = lambda n: get_pin(r2_x, r2_y, 90, R_PINS, n)
    sb.wire_to_label(r2p(1), "RS485_A", "right", 3.81)
    sb.wire_to_label(r2p(2), "RS485_B", "left", 3.81)

    # J4: RS-485 bus connector
    j4_x, j4_y = 218.44, 160.02
    sb.add(s_component("Connector_Generic:Conn_01x03", "J4", "RS485_BUS", j4_x, j4_y,
                        pin_numbers=["1","2","3"], body_half_height=5.08))
    j4p = lambda n: get_pin(j4_x, j4_y, 0, CONN3_PINS, n)
    sb.wire_to_label(j4p(1), "RS485_A", "left", 5.08)
    sb.wire_to_label(j4p(2), "RS485_B", "left", 5.08)
    sb.wire_to_power(j4p(3), "GND", "left", 5.08)

    # ---- U5: HX711 ADC (below STM32 with spacing) ----

    u5_x, u5_y = 124.46, 220.98
    sb.add(s_component("Analog_ADC:HX711", "U5", "HX711", u5_x, u5_y,
                        pin_numbers=["16","3","1","8","7","5","12","11","15","14","13","2"],
                        body_half_height=8.89))
    u5p = lambda n: get_pin(u5_x, u5_y, 0, HX711_PINS, n)

    sb.wire_to_power(u5p(16), "+5V", "left", 10.16)
    sb.wire_to_power(u5p(3), "+5V", "left", 10.16)
    sb.wire_to_power(u5p(5), "GND", "left", 10.16)
    sb.wire_to_label(u5p(1), "LC_E+", "left", 10.16)
    sb.wire_to_label(u5p(8), "LC_S+", "left", 10.16)
    sb.wire_to_label(u5p(7), "LC_S-", "left", 10.16)

    sb.wire_to_label(u5p(12), "HX711_DOUT", "right", 10.16)
    sb.wire_to_label(u5p(11), "HX711_SCK", "right", 10.16)
    sb.wire_to_power(u5p(15), "GND", "right", 10.16)
    sb.add(s_no_connect(*u5p(14)))
    sb.add(s_no_connect(*u5p(13)))
    sb.wire_to_label(u5p(2), "HX_BASE", "right", 7.62)

    # C13: BASE cap for HX711
    c13_x, c13_y = 147.32, 236.22
    sb.add(s_component("Device:C", "C13", "100nF", c13_x, c13_y, pin_numbers=["1","2"]))
    c13p = lambda n: get_pin(c13_x, c13_y, 0, C_PINS, n)
    sb.wire_to_label(c13p(1), "HX_BASE", "up", 3.81)
    sb.wire_to_power(c13p(2), "GND", "down", 3.81)

    # J3: Load cell connector (well left of HX711)
    j3_x, j3_y = 78.74, 220.98
    sb.add(s_component("Connector_Generic:Conn_01x04", "J3", "LOAD_CELL", j3_x, j3_y,
                        pin_numbers=["1","2","3","4"], body_half_height=6.35))
    j3p = lambda n: get_pin(j3_x, j3_y, 0, CONN4_PINS, n)
    sb.wire_to_label(j3p(1), "LC_E+", "left", 5.08)
    sb.wire_to_label(j3p(2), "LC_E-", "left", 5.08)
    sb.wire_to_label(j3p(3), "LC_S+", "left", 5.08)
    sb.wire_to_label(j3p(4), "LC_S-", "left", 5.08)

    # LC_E- → GND
    agnd_pos = u5p(5)
    sb.add(s_label("LC_E-", agnd_pos[0] - 15.24, agnd_pos[1] + 2.54, 0))
    sb.add(s_wire(agnd_pos[0] - 15.24, agnd_pos[1] + 2.54,
                  agnd_pos[0] - 15.24, agnd_pos[1] + 5.08))
    sb.place_power("GND", agnd_pos[0] - 15.24, agnd_pos[1] + 5.08)

    # J6: SWD debug header (far right, above MAX485)
    j6_x, j6_y = 165.10, 114.30
    sb.add(s_component("Connector_Generic:Conn_01x04", "J6", "SWD", j6_x, j6_y,
                        pin_numbers=["1","2","3","4"], body_half_height=6.35))
    j6p = lambda n: get_pin(j6_x, j6_y, 0, CONN4_PINS, n)
    sb.wire_to_power(j6p(1), "+3V3", "left", 5.08)
    sb.wire_to_label(j6p(2), "SWDIO", "left", 5.08)
    sb.wire_to_label(j6p(3), "SWCLK", "left", 5.08)
    sb.wire_to_power(j6p(4), "GND", "left", 5.08)


# ---------------------------------------------------------------------------
#  Module 3: Servo Motor Interface
# ---------------------------------------------------------------------------

def build_module3(sb: SchematicBuilder):
    sb.add(s_text("Module 3: X/Y Dual Servo Motor Interface", 210.82, 20.32))

    # ======== X-Axis Servo Motor ========
    sb.add(s_text("X-Axis Motor", 218.44, 33.02, size=1.778))

    j7_x, j7_y = 241.30, 43.18
    sb.add(s_component("Connector_Generic:Conn_01x03", "J7", "RS485_SERVO_X", j7_x, j7_y,
                        pin_numbers=["1","2","3"], body_half_height=5.08))
    j7p = lambda n: get_pin(j7_x, j7_y, 0, CONN3_PINS, n)
    sb.wire_to_label(j7p(1), "RS485_A", "left", 5.08)
    sb.wire_to_label(j7p(2), "RS485_B", "left", 5.08)
    sb.wire_to_power(j7p(3), "GND", "left", 5.08)

    j8_x, j8_y = 241.30, 63.50
    sb.add(s_component("Connector_Generic:Conn_01x03", "J8", "MOTOR_X", j8_x, j8_y,
                        pin_numbers=["1","2","3"], body_half_height=5.08))
    j8p = lambda n: get_pin(j8_x, j8_y, 0, CONN3_PINS, n)
    sb.wire_to_label(j8p(1), "MTR_X_PWR+", "left", 5.08)
    sb.wire_to_label(j8p(2), "MTR_X_PWR-", "left", 5.08)
    sb.wire_to_label(j8p(3), "MTR_X_SIG", "left", 5.08)

    # ======== Y-Axis Servo Motor ========
    sb.add(s_text("Y-Axis Motor", 218.44, 83.82, size=1.778))

    j9_x, j9_y = 241.30, 93.98
    sb.add(s_component("Connector_Generic:Conn_01x03", "J9", "RS485_SERVO_Y", j9_x, j9_y,
                        pin_numbers=["1","2","3"], body_half_height=5.08))
    j9p = lambda n: get_pin(j9_x, j9_y, 0, CONN3_PINS, n)
    sb.wire_to_label(j9p(1), "RS485_A", "left", 5.08)
    sb.wire_to_label(j9p(2), "RS485_B", "left", 5.08)
    sb.wire_to_power(j9p(3), "GND", "left", 5.08)

    j10_x, j10_y = 241.30, 114.30
    sb.add(s_component("Connector_Generic:Conn_01x03", "J10", "MOTOR_Y", j10_x, j10_y,
                        pin_numbers=["1","2","3"], body_half_height=5.08))
    j10p = lambda n: get_pin(j10_x, j10_y, 0, CONN3_PINS, n)
    sb.wire_to_label(j10p(1), "MTR_Y_PWR+", "left", 5.08)
    sb.wire_to_label(j10p(2), "MTR_Y_PWR-", "left", 5.08)
    sb.wire_to_label(j10p(3), "MTR_Y_SIG", "left", 5.08)

    sb.add(s_text("Connect to X/Y servo drivers\nvia RS-485 bus (multi-drop)", 215.90, 129.54, size=1.524))


# ---------------------------------------------------------------------------
#  Assemble full schematic
# ---------------------------------------------------------------------------

def generate():
    root_uuid = uid()

    sb = SchematicBuilder()
    build_module1(sb)
    build_module2(sb)
    build_module3(sb)

    # Collect all lib_symbol definitions
    lib_syms = "\n".join([
        lib_sym_resistor(),
        lib_sym_capacitor(),
        lib_sym_crystal(),
        lib_sym_max485(),
        lib_sym_ch340g(),
        lib_sym_stm32(),
        lib_sym_hx711(),
        lib_sym_ams1117(),
        lib_sym_usb_b(),
        lib_sym_conn(2),
        lib_sym_conn(3),
        lib_sym_conn(4),
        lib_sym_power_5v(),
        lib_sym_power_3v3(),
        lib_sym_gnd(),
    ])

    elements_str = "\n".join(sb.elements)

    schematic = f'''(kicad_sch
  (version 20250114)
  (generator "motor_rs485_gen")
  (generator_version "9.0")
  (uuid "{root_uuid}")
  (paper "A3")

  (title_block
    (title "RS-485 Motor Control & Tension Acquisition")
    (date "2026-03-20")
    (rev "1.0")
    (comment 1 "USB-to-RS485 + STM32 MCU + HX711 ADC")
    (comment 2 "Motors: X/Y dual servo drivers via RS-485 multi-drop")
    (comment 3 "Tension: Load cell via HX711 24-bit ADC")
  )

  (lib_symbols
{lib_syms}
  )

{elements_str}

  (sheet_instances
    (path "/" (page "1"))
  )
)
'''

    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "motor_rs485_control.kicad_sch")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(schematic)

    print(f"Schematic generated: {output_path}")
    print("Open this file in KiCad 9.0 to view and edit the circuit.")


if __name__ == "__main__":
    generate()
