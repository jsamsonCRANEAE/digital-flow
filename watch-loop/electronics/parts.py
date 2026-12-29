"""The one source of truth: every part, its exact number, its footprint, and what each pin connects to.
The schematic, the board, the parts list and the checks are all made from this file. Positions are in placement.csv.
Lengths are millimetres. STOCK below holds the LCSC number, price and stock of each; stock.py looks them all up again. Pin-out sources: KICAD = KiCad 7 library, ST = STM32_open_pin_data, WATCHY = the Watchy board files
(github.com/sqfmi/watchy-hardware), SPARKFUN = SparkFun's own board files (github.com/sparkfun: SparkFun_Qwiic_Hall_Effect_Sensor_TMAG5273
and SparkFun_Qwiic_Accelerometer_BMA400), DIGIKEY = github.com/Digi-Key/digikey-kicad-library, ONE = a two-pin or one-pin part."""
CHECK = 'check pin-out against the datasheet'          # seen only in a search extract

# Pins of the processor, from ST's STM32U073KCUx.xml. Pad 33 is the metal pad underneath.
MCU = {1: ('VDD', 'VBAT'), 2: ('PC14', 'LSE_IN'), 3: ('PC15', 'LSE_OUT'), 4: ('PF2-NRST', 'NRST'), 5: ('VDDA', 'VBAT'), 6: ('PA0', 'LIGHT'), 7: ('PA1', 'LIGHT_ON'), 8: ('PA2', 'TX'),
       9: ('PA3', 'RX'), 10: ('PA4', 'EPD_CS'), 11: ('PA5', 'EPD_SCK'), 12: ('PA6', 'EPD_DC'), 13: ('PA7', 'EPD_MOSI'), 14: ('PB0', 'EPD_RST'), 15: ('PB1', 'EPD_BUSY'), 16: ('VSS', 'GND'),
       17: ('VDD', 'VBAT'), 18: ('PA8', 'EPD_ON'), 19: ('PA9', 'PIEZO'), 20: ('PA10', 'SPARE1'), 21: ('PA11', 'RADIO_ON'), 22: ('PA12', 'RADIO_IRQ'), 23: ('PA13', 'SWDIO'), 24: ('PA14', 'SWCLK'),
       25: ('PA15', 'BUZZ_ON'), 26: ('PB3', 'MOTION_INT2'), 27: ('PB4', 'KNOB_INT'), 28: ('PB5', 'MOTION_INT1'), 29: ('PB6', 'SCL'), 30: ('PB7', 'SDA'), 31: ('PF3-BOOT0', 'BOOT0'), 32: ('VSS', 'GND'), 33: ('EP', 'GND')}
# Pins of the display ribbon, from the working Watchy board, which uses the same panel family folded the same way.
EPD = {1: ('NC', None), 2: ('GDR', 'GDR'), 3: ('RESE', 'RESE'), 4: ('NC', None), 5: ('VSH2', 'VSH2'), 6: ('TSCL', None), 7: ('TSDA', None), 8: ('BS1', 'GND'), 9: ('BUSY', 'EPD_BUSY'), 10: ('RES#', 'EPD_RST'),
       11: ('D/C#', 'EPD_DC'), 12: ('CS#', 'EPD_CS'), 13: ('SCL', 'EPD_SCK'), 14: ('SDA', 'EPD_MOSI'), 15: ('VDDIO', 'VEPD'), 16: ('VCI', 'VEPD'), 17: ('VSS', 'GND'), 18: ('VDD', 'VCORE'), 19: ('VPP', None),
       20: ('VSH1', 'VSH1'), 21: ('VGH', 'VGH'), 22: ('VSL', 'VSL'), 23: ('VGL', 'VGL'), 24: ('VCOM', 'VCOM')}
WHY_OPEN = {('J1', 1): 'not connected inside the display', ('J1', 4): 'not connected inside the display', ('J1', 6): 'only for an outside temperature sensor', ('J1', 7): 'only for an outside temperature sensor',
            ('J1', 19): 'factory test pin, keep open', ('U3', 4): 'maker says do not connect', ('U3', 11): 'maker says do not connect', ('U7', 3): 'no connection inside', ('U5', 5): 'left open so the big capacitors keep their charge between redraws'}

P = {}


def part(ref, value, maker, mpn, fp, sym, pins, size, height, src, note='', near=None):
    """size = body x, y before turning. near = (part, pin) a capacitor belongs to."""
    P[ref] = dict(ref=ref, value=value, maker=maker, mpn=mpn, fp=fp, sym=sym, pins={str(k): v for k, v in pins.items()}, size=size, height=height, src=src, note=note, near=near)


R402, C402, C603, C805, C1206 = 'Resistor_SMD:R_0402_1005Metric', 'Capacitor_SMD:C_0402_1005Metric', 'Capacitor_SMD:C_0603_1608Metric', 'Capacitor_SMD:C_0805_2012Metric', 'Capacitor_SMD:C_1206_3216Metric'
RES = {'10k': '0402WGF1002TCE', '4.7k': '0402WGF4701TCE', '1M': '0402WGF1004TCE', '2.2 1%': '0603WAF220KT5E'}      # Uniroyal


def res(ref, value, a, b, note='', fp=R402): part(ref, value, 'Uniroyal', RES[value], fp, 'Device:R', {1: a, 2: b}, (1.0, .5) if fp == R402 else (1.6, .8), .4 if fp == R402 else .5, 'ONE', note)
def cap(ref, value, a, b, kind, near=None, note=''):
    fp, mpn, maker, size, h = {'100n': (C402, 'CL05B104KO5NNNC', 'Samsung', (1.0, .5), .55), '1u': (C402, 'CL05A105KA5NQNC', 'Samsung', (1.0, .5), .55), '1u50': (C603, 'CL10A105KB8NNNC', 'Samsung', (1.6, .8), .9),
        '4u7': (C805, 'CL21A475KAQNNNE', 'Samsung', (2.0, 1.25), 1.45), '4u7lv': (C402, 'CL05A475MP5NRNC', 'Samsung', (1.0, .5), .65), '100u': (C1206, 'CL31A107MQHNNNE', 'Samsung', (3.2, 1.6), 1.8), '10p': (C402, 'CL05C100JB5NNNC', 'Samsung', (1.0, .5), .55),
        '470n': (C402, 'CL05A474KP5NNNC', 'Samsung', (1.0, .5), .55), '33n': (C402, 'CC0402KRX7R7BB333', 'Yageo', (1.0, .5), .55), '1n': (C402, '0402B102K500NT', 'Fenghua', (1.0, .5), .55)}[kind]
    part(ref, value, maker, mpn, fp, 'Device:C', {1: a, 2: b}, size, h, 'ONE', note, near)


# --- processor
part('U1', 'STM32U073KCU6', 'ST', 'STM32U073KCU6', 'Package_DFN_QFN:UFQFPN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm', 'watch:STM32U073KC', {k: v[1] for k, v in MCU.items()}, (5, 5), .6, 'ST')
cap('C1', '100n', 'VBAT', 'GND', '100n', ('U1', '1')); cap('C2', '100n', 'VBAT', 'GND', '100n', ('U1', '17')); cap('C3', '100n', 'VBAT', 'GND', '100n', ('U1', '5')); cap('C4', '1u', 'VBAT', 'GND', '1u', ('U1', '5'))
cap('C5', '4.7u', 'VBAT', 'GND', '4u7lv', ('U1', '1'), 'store for the always-on supply'); cap('C6', '100n', 'NRST', 'GND', '100n', ('U1', '4'))
part('Y1', '32.768 kHz 7 pF', 'Epson FC-12M', 'X1A0000610006', 'Crystal:Crystal_SMD_2012-2Pin_2.0x1.2mm', 'Device:Crystal', {1: 'LSE_IN', 2: 'LSE_OUT'}, (2.05, 1.2), .6, 'ONE', '7 pF, 90 kohm at most. Needs drive setting 2 or 3 of the processor')
cap('C7', '10p', 'LSE_IN', 'GND', '10p', ('Y1', '1')); cap('C8', '10p', 'LSE_OUT', 'GND', '10p', ('Y1', '2'))
res('R1', '10k', 'BOOT0', 'GND'); res('R2', '4.7k', 'VBAT', 'SCL', 'bus pull-up on the supply that stays on'); res('R3', '4.7k', 'VBAT', 'SDA', 'bus pull-up on the supply that stays on')
# --- cell contacts
part('BT1', 'Cell +, side spring', 'Keystone', '110', 'watch:Keystone_110', 'watch:Contact_Plus', {1: 'VBAT'}, (3.51, 5.16), 3.17, 'ONE', 'set at an angle, so that its tail fits on the board. Solder by hand')
part('BT2', 'Cell -, flat spring', 'Keystone', '112TR', 'watch:Keystone_112', 'watch:Contact_Minus', {1: 'GND'}, (9.8, 3.96), 1.04, 'ONE')
# --- display
part('U5', 'TPS22917DBVR', 'TI', 'TPS22917DBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'Power_Management:TPS22917DBV', {1: 'VBAT', 2: 'GND', 3: 'EPD_ON', 4: 'EPD_SLOW', 5: None, 6: 'VEPD'}, (1.6, 2.9), 1.45, 'KICAD', 'display supply switch')
cap('C27', '1u', 'VBAT', 'GND', '1u', ('U5', '1')); cap('C28', '1u', 'VBAT', 'GND', '1u', ('U6', '1'))
cap('C9', '33n', 'VBAT', 'EPD_SLOW', '33n', ('U5', '4'), 'slows the switch so filling the big capacitors draws about 12 mA'); res('R4', '1M', 'EPD_ON', 'GND', 'keeps the display off while the processor starts')
cap('C10', '100u', 'VEPD', 'GND', '100u', ('J1', '16')); cap('C11', '100u', 'VEPD', 'GND', '100u', ('L1', '1')); cap('C12', '1u', 'VEPD', 'GND', '1u', ('J1', '15'))
part('J1', 'Display ribbon', 'Hirose', 'FH34SRJ-24S-0.5SH(50)', 'watch:FH34SRJ-24S_ribbon_numbers', 'watch:GDEY0154D67', {**{k: v[1] for k, v in EPD.items()}, 'MP1': 'GND', 'MP2': 'GND'}, (14.0, 3.8), 1.0, 'WATCHY')
part('Q1', 'Si1308EDL', 'Vishay', 'SI1308EDL-T1-GE3', 'Package_TO_SOT_SMD:SOT-323_SC-70', 'Transistor_FET:Si1308EDL', {1: 'GDR', 2: 'RESE', 3: 'SW'}, (1.25, 2.0), 1.1, 'KICAD', 'display booster')
part('L1', '47uH 380mA', 'Murata', 'LQH3NPN470MMEL', 'Inductor_SMD:L_Taiyo-Yuden_NR-30xx', 'Device:L', {1: 'VEPD', 2: 'SW'}, (3, 3), 1.5, 'ONE')
part('D1', 'B5819WS', 'MDD', 'B5819WS', 'Diode_SMD:D_SOD-323', 'Diode:MBR0530', {1: 'VGH', 2: 'SW'}, (2.7, 1.35), 1.15, 'KICAD')
part('D2', 'B5819WS', 'MDD', 'B5819WS', 'Diode_SMD:D_SOD-323', 'Diode:MBR0530', {1: 'GND', 2: 'FLY'}, (2.7, 1.35), 1.15, 'KICAD')
part('D3', 'B5819WS', 'MDD', 'B5819WS', 'Diode_SMD:D_SOD-323', 'Diode:MBR0530', {1: 'FLY', 2: 'VGL'}, (2.7, 1.35), 1.15, 'KICAD')
cap('C13', '4.7u 25V', 'FLY', 'SW', '4u7', ('D2', '2'), 'value from the display maker, GDEY0154D67 sheet page 33'); cap('C14', '1u 50V', 'VGH', 'GND', '1u50', ('J1', '21')); cap('C15', '1u 50V', 'VGL', 'GND', '1u50', ('J1', '23'))
cap('C16', '1u 50V', 'VSH1', 'GND', '1u50', ('J1', '20')); cap('C17', '1u 50V', 'VSL', 'GND', '1u50', ('J1', '22')); cap('C18', '1u', 'VSH2', 'GND', '1u', ('J1', '5')); cap('C19', '1u', 'VCOM', 'GND', '1u', ('J1', '24')); cap('C20', '1u', 'VCORE', 'GND', '1u', ('J1', '18'))
res('R5', '2.2 1%', 'RESE', 'GND', 'booster current sense', 'Resistor_SMD:R_0603_1608Metric'); res('R6', '1M', 'GDR', 'GND', 'keeps the booster off with no display fitted')
# --- sensors
part('U2', 'TMAG5273A1', 'TI', 'TMAG5273A1QDBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'watch:TMAG5273A1', {1: 'SCL', 2: 'GND', 3: 'GND', 4: 'VBAT', 5: 'KNOB_INT', 6: 'SDA'}, (1.6, 2.9), 1.45, 'SPARKFUN', 'interrupt is open drain: use the processor pull-up')
cap('C21', '100n', 'VBAT', 'GND', '100n', ('U2', '4'))
part('U3', 'BMA400', 'Bosch', 'BMA400', 'Package_LGA:Kionix_LGA-12_2x2mm_P0.5mm_LayoutBorder2x4y', 'watch:BMA400', {1: 'GND', 2: 'SDA', 3: 'VBAT', 4: None, 5: 'MOTION_INT1', 6: 'MOTION_INT2', 7: 'VBAT', 8: 'GND', 9: 'GND', 10: 'VBAT', 11: None, 12: 'SCL'}, (2, 2), .95, 'SPARKFUN', 'same pads as the BMA423 on the Watchy board')
cap('C22', '100n', 'VBAT', 'GND', '100n', ('U3', '3')); cap('C23', '100n', 'VBAT', 'GND', '100n', ('U3', '7'))
part('U7', 'TEMT6000X01', 'Vishay', 'TEMT6000X01', 'watch:TEMT6000X01', 'watch:TEMT6000X01', {1: 'LIGHT_ON', 2: 'LIGHT', 3: None}, (4, 2), 1.05, 'DIGIKEY')
res('R7', '10k', 'LIGHT', 'GND', 'turns the light current into a voltage')
cap('C29', '470n', 'LIGHT', 'GND', '470n', ('U7', '2'), 'with R7 smooths over 4.7 ms, so a dimmed phone screen does not confuse the light link')
# --- vibration motor
part('U6', 'TPS22917DBVR', 'TI', 'TPS22917DBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'Power_Management:TPS22917DBV', {1: 'VBAT', 2: 'GND', 3: 'BUZZ_ON', 4: 'BUZZ_SLOW', 5: 'VBUZZ', 6: 'VBUZZ'}, (1.6, 2.9), 1.45, 'KICAD', 'motor supply switch')
cap('C24', '1n', 'VBAT', 'BUZZ_SLOW', '1n', ('U6', '4')); res('R8', '1M', 'BUZZ_ON', 'GND', 'keeps the motor off while the processor starts')
part('U4', 'DRV2605L', 'TI', 'DRV2605LDGSR', 'Package_SO:VSSOP-10_3x3mm_P0.5mm', 'Driver_Haptic:DRV2605LDGS', {1: 'BUZZ_REG', 2: 'SCL_M', 3: 'SDA_M', 4: 'GND', 5: 'VBUZZ', 6: 'VBUZZ', 7: 'MOTOR_P', 8: 'GND', 9: 'MOTOR_N', 10: 'VBUZZ'}, (3, 3), 1.1, 'KICAD')
cap('C25', '1u', 'VBUZZ', 'GND', '1u', ('U4', '10')); cap('C26', '1u', 'BUZZ_REG', 'GND', '1u', ('U4', '1'))
part('Q2', 'Si1308EDL', 'Vishay', 'SI1308EDL-T1-GE3', 'Package_TO_SOT_SMD:SOT-323_SC-70', 'Transistor_FET:Si1308EDL', {1: 'VBUZZ', 2: 'SCL_M', 3: 'SCL'}, (1.25, 2.0), 1.1, 'KICAD', 'cuts the bus off while the motor driver has no power')
part('Q3', 'Si1308EDL', 'Vishay', 'SI1308EDL-T1-GE3', 'Package_TO_SOT_SMD:SOT-323_SC-70', 'Transistor_FET:Si1308EDL', {1: 'VBUZZ', 2: 'SDA_M', 3: 'SDA'}, (1.25, 2.0), 1.1, 'KICAD', 'cuts the bus off while the motor driver has no power')
res('R9', '10k', 'VBUZZ', 'SCL_M'); res('R10', '10k', 'VBUZZ', 'SDA_M')
part('M1', 'Vibration motor', 'Vybronics', 'VG0832013D', 'watch:VG0832013D', 'watch:Motor', {1: 'MOTOR_P', 2: 'MOTOR_N'}, (8, 8), 3.4, 'ONE', '3.25 and 0.15 of tape. Can side on the board, wires over the processor. Solder by hand')
# --- test pads
TP = ['VBAT', 'GND', 'SWDIO', 'SWCLK', 'NRST', 'TX', 'RX', 'PIEZO', 'SPARE1', 'RADIO_ON', 'RADIO_IRQ', 'VEPD', 'SCL', 'SDA']
for i, n in enumerate(TP, 1): part(f'TP{i}', n, '', '', 'watch:TestPad', 'Connector:TestPoint', {1: n}, (1, 1), 0, 'ONE', 'bare pad')

# LCSC number of each part number, and what to use if it runs out. JLCPCB fits parts from LCSC's stock. Prices and stock are in stock.csv: python3 stock.py looks them up again
LCSC = {'STM32U073KCU6': 'C22445363', 'CL05B104KO5NNNC': 'C1525', 'CL05A105KA5NQNC': 'C52923', 'CL05A475MP5NRNC': 'C23733', 'CL21A475KAQNNNE': 'C1779', 'CL10A105KB8NNNC': 'C15849', 'CL31A107MQHNNNE': 'C15008', 'CL05C100JB5NNNC': 'C32949', 'CL05A474KP5NNNC': 'C47339',
        'CC0402KRX7R7BB333': 'C106863', '0402B102K500NT': 'C1523', '0402WGF1002TCE': 'C25744', '0402WGF4701TCE': 'C25900', '0402WGF1004TCE': 'C26083', '0603WAF220KT5E': 'C22939', 'X1A0000610006': 'C99009', '110': 'C238075', '112TR': 'C5297623', 'TPS22917DBVR': 'C2681320',
        'FH34SRJ-24S-0.5SH(50)': 'C324726', 'SI1308EDL-T1-GE3': 'C469327', 'LQH3NPN470MMEL': 'C703776', 'B5819WS': 'C64886', 'TMAG5273A1QDBVR': 'C3716049', 'BMA400': 'C437655', 'TEMT6000X01': 'C94098', 'DRV2605LDGSR': 'C527464', 'VG0832013D': 'C17335304'}
SWAP = {'STM32U073KCU6': ('C22459164', 'STM32U083KCU6. Same pins, same memory, one extra block for encryption'), 'CC0402KRX7R7BB333': ('C380306', 'CCTC 33 nF X7R'), 'X1A0000610006': ('C383843', 'YXC X201232768KJD2SI, 7 pF, 100 kohm'), '112TR': ('C6647603', 'the same spring sold loose'),
        'FH34SRJ-24S-0.5SH(50)': None, 'SI1308EDL-T1-GE3': ('C7603347', 'Tech Public SI1308EDL'), 'LQH3NPN470MMEL': ('C167766', 'cjiang FNR3015S470MT, 430 mA, same pads, 1.6 ohm instead of 0.8'), 'B5819WS': ('C22624', 'the same type from another maker'), 'TMAG5273A1QDBVR': ('C5220660', 'the same chip on a short reel'), 'CL05A474KP5NNNC': ('C471404', 'Murata 470 nF 16 V')}
BY_HAND = {'M1': 'motor with loose wires', 'BT1': 'its place decides the contact with the cell'}      # the factory leaves these off

NETS = {}
for ref, p in P.items():
    for pin, net in p['pins'].items():
        if net: NETS.setdefault(net, []).append((ref, pin))

# --- which way the sensors point. Each axis runs from the first pad to the second, along the board. Z is out of or into the top of the chip.
# U2: TI's figure, copied in SparkFun's guide (TMAG5273_axes.png). A field pointing along an axis reads positive. The sensing spot is .40 from the middle towards pin 3 and .12 towards pins 1 to 3 (TMAG5273_position.png).
# U3: Bosch's BMA400 data sheet, section 8.2, page 115, kept in SparkFun's repository. SparkFun's board file agrees. An axis pointing at the sky reads +1 g.
AXES = {'U2': dict(X=('6', '1'), Y=('3', '1'), Z='towards the display', sign="a field pointing this way reads positive", source="TI's figure, reproduced in SparkFun's TMAG5273 guide"),
        'U3': dict(X=('4', '1'), Y=('10', '1'), Z='towards the clear back', sign='this axis pointing at the sky reads +1 g', source="Bosch's BMA400 data sheet, section 8.2, page 115")}
HALL_SPOT = dict(to_pin3=.40, to_pins123=.12)
# Where a part's body sits against its footprint's own zero, in the footprint's own x and y (y down, seen from the part's side). From the makers' drawings.
BODY_OFF = {'J1': (0, -.20), 'BT1': (0, -.84)}

# --- shape, from cad/watch.py and INTERFACE.md. x right, y towards 12 o'clock, seen from the front
POCKET = dict(w=33.0, l=38.5, r=0.5)
HEIGHT = 6.34                      # board underside to the clear back, with 0.5 foam behind the display
PAD = .61                          # the soft pad between cell and back, squeezed, as cad/watch.py has it
KNOB = (12.6, -17.6)
CELL = dict(x=0.65, y=6.3, r=12.25, thick=5.0, play=.08, least=(24.2, 4.6))      # biggest CR2450; play = room in its plastic ring; least = smallest across and thinnest
SPRING = dict(angle=38, squeeze=.75, reach=1.68)   # the side spring stands this far below 3 o'clock, square to the rim. reach = from its pad's inner edge to its free tip, Keystone drawing 110
SOCKET = dict(y=-8.45, mouth=1.70, stop=1.30, lever=2.10, slot=.35)      # J1: its pads' zero, then from Hirose drawing EDC-159714-50-08: mouth below it, ribbon goes in 1.30, lever reaches 2.10 above it, ribbon sits .35 off the board
LEVER = dict(y=-6.35, x=7.0, clear=.35)             # how far the ribbon socket's lever reaches, and the room it needs
IRON = 9.0                                         # nothing with iron, ferrite or thick nickel layers nearer the knob sensor than this
RIBBON = dict(x0=-7.1, x1=7.1, y0=-17.6, y1=-10.15)   # where the ribbon runs under the board, up to the socket's mouth
# The display's ribbon, GDEY0154D67 sheet, page 7. glass = y of the glass edge, and height of the film there above the board's underside: 0.8 board, 0.5 foam, 0.5 glass, half the film
TAIL = dict(length=14.30, tol=.30, stiff=6.0, stiff_tol=.5, wide=13.9, wide_len=4.9, narrow=12.5, contact=3.7, thick=.30, film=.10, glass=(-18.42, 1.85), wall=-19.25)
# The board: 32 wide, from 18.7 down to -18.95, with a notch at the bottom for the ribbon
BOARD = dict(left=-16.0, right=16.0, top=18.7, bottom=-18.95, r=.8, notch_x=7.7, notch_y=-17.6)
# The panel the factory gets: two boards side by side in a frame with a rail between them, held by tabs with rows of small holes. clear = room for the cutters from those holes to the nearest part the factory fits.
# Sizes from JLCPCB's page of limits, "Mouse bites Panel", read 2026-12-28:
# 1.6 or 2 between boards, tabs 5 or wider, holes 0.5 to 0.8 across and 0.2 to 0.3 apart, 5 mm rails with 2 mm holes, 1 mm marks 3.85 from the panel's edges. Their assembly page: 70 x 70 at least
PANEL = dict(size=(87.0, 72.0), gap=2.0, step=41.0, clear=2.0, bite=.6, pitch=.87, inset=.2, add=200, y_mid=(18.7 - 18.95) / 2, tool=2.0, mark=1.0, mark_at=3.85)
TABS = [('top', .55, 8.4, 1.0), ('left', -15.15, 5.0, .5)]      # side, middle along that side, width at its narrowest, radius of the slot ends. No copper is near these places
# There is none on the 3 o'clock side: no stretch of it is long enough for a tab and 2 mm from every part. D1 is in the way below, L1 and C11 in the middle, U5 above.
# The largest each part may be, legs included, in its footprint's own x and y. From the makers' sheets where they were read (TI, Vishay, Hirose, Murata, Epson, ST, MDD); chip resistors and capacitors at a generous 0.2 over
MOST = {'C_0402': (1.2, .7), 'R_0402': (1.2, .7), 'C_0603': (1.8, 1.0), 'R_0603': (1.8, 1.0), 'C_0805': (2.2, 1.45), 'C_1206': (3.5, 1.9), 'D_SOD-323': (2.8, 1.45), 'SOT-23-6': (3.0, 3.05), 'SOT-323': (2.4, 2.2), 'VSSOP-10': (5.05, 3.1), 'UFQFPN-32': (5.1, 5.1), 'Kionix_LGA-12': (2.1, 2.1), 'Crystal': (2.1, 1.25),
        'L_Taiyo-Yuden': (3.2, 3.2), 'TEMT6000X01': (4.15, 2.15), 'FH34SRJ': (14.15, 3.95), 'Keystone_112': (10.05, 4.2), 'Keystone_110': (3.64, 5.4), 'VG0832013D': (8.1, 8.1)}
PLANE_EDGE = .5                    # copper areas stop this far from the edge
THICK = 0.8
OX, OY = 100.0, 100.0              # KiCad page position of 0, 0
