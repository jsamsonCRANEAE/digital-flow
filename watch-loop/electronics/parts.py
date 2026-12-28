"""The one source of truth: every part, its exact number, its footprint, and what each pin connects to.
The schematic, the board, the parts list and the checks are all made from this file. Positions are in placement.csv.
Lengths are millimetres. Pin-out sources: KICAD = KiCad 7 library, ST = STM32_open_pin_data, WATCHY = the Watchy board files
(github.com/sqfmi/watchy-hardware), SPARKFUN = SparkFun's own board files (github.com/sparkfun: SparkFun_Qwiic_Hall_Effect_Sensor_TMAG5273
and SparkFun_Qwiic_Accelerometer_BMA400), DIGIKEY = github.com/Digi-Key/digikey-kicad-library, ONE = a two-pin or one-pin part."""
CHECK = 'check pin-out against the datasheet'          # seen only in a search extract
LAND = 'check land pattern against the maker drawing'  # pads drawn from a second-hand source or oversized on purpose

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


def part(ref, value, maker, mpn, fp, sym, pins, size, height, src, note='', price=None, near=None):
    """size = body x, y before turning. price = (at 1, at 100, where). near = (part, pin) a capacitor belongs to."""
    P[ref] = dict(ref=ref, value=value, maker=maker, mpn=mpn, fp=fp, sym=sym, pins={str(k): v for k, v in pins.items()}, size=size, height=height, src=src, note=note, price=price, near=near)


R402, C402, C603, C1206 = 'Resistor_SMD:R_0402_1005Metric', 'Capacitor_SMD:C_0402_1005Metric', 'Capacitor_SMD:C_0603_1608Metric', 'Capacitor_SMD:C_1206_3216Metric'
GUESS = 'guess'


def res(ref, value, a, b, mpn, note=''): part(ref, value, 'Yageo', mpn, R402, 'Device:R', {1: a, 2: b}, (1.0, .5), .4, 'ONE', note, (.10, .02, GUESS))
def cap(ref, value, a, b, kind, near=None, note=''):
    fp, mpn, maker, size, h, price = {'100n': (C402, 'GRM155R71C104KA88D', 'Murata', (1.0, .5), .55, (.10, .02, GUESS)), '1u': (C402, 'GRM155R61A105KE15D', 'Murata', (1.0, .5), .55, (.10, .02, GUESS)),
        '1u50': (C603, 'GRM188R61H105KAALD', 'Murata', (1.6, .8), .9, (.10, .0189, 'lcsc.com C77386, 50+ price')), '10u': (C603, 'GRM188R61A106KAALD', 'Murata', (1.6, .8), .9, (.10, .05, GUESS)),
        '100u': (C1206, 'GRM31CR60J107ME39L', 'Murata', (3.2, 1.6), 1.8, (.97, .67, 'snapeda.com and digikey.com 1033298. Was out of stock at DigiKey')), '10p': (C402, 'GRM1555C1H100JA01D', 'Murata', (1.0, .5), .55, (.10, .02, GUESS)),
        '470n': (C402, 'GRM155R61A474KE15D', 'Murata', (1.0, .5), .55, (.10, .03, GUESS)),
        '33n': (C402, 'GRM155R71C333KA01D', 'Murata', (1.0, .5), .55, (.10, .02, GUESS)), '1n': (C402, 'GRM155R71H102KA01D', 'Murata', (1.0, .5), .55, (.10, .02, GUESS))}[kind]
    part(ref, value, maker, mpn, fp, 'Device:C', {1: a, 2: b}, size, h, 'ONE', note, price, near)


# --- processor
part('U1', 'STM32U073KCU6', 'ST', 'STM32U073KCU6', 'Package_DFN_QFN:UFQFPN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm', 'watch:STM32U073KC', {k: v[1] for k, v in MCU.items()}, (5, 5), .6, 'ST', price=(2.93, 1.88, 'digikey.com 22332782. Price at 1 is a guess from $2.29 at 10'))
cap('C1', '100n', 'VBAT', 'GND', '100n', ('U1', '1')); cap('C2', '100n', 'VBAT', 'GND', '100n', ('U1', '17')); cap('C3', '100n', 'VBAT', 'GND', '100n', ('U1', '5')); cap('C4', '1u', 'VBAT', 'GND', '1u', ('U1', '5'))
cap('C5', '10u', 'VBAT', 'GND', '10u', ('U1', '1'), 'store for the always-on supply'); cap('C6', '100n', 'NRST', 'GND', '100n', ('U1', '4'))
part('Y1', '32.768 kHz 7 pF', 'Epson', 'FC-135 32.7680KA-AG0', 'Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm', 'Device:Crystal', {1: 'LSE_IN', 2: 'LSE_OUT'}, (3.2, 1.5), .9, 'ONE', price=(.55, .30, 'quarktwin.com; price at 100 is a guess'))
cap('C7', '10p', 'LSE_IN', 'GND', '10p', ('Y1', '1')); cap('C8', '10p', 'LSE_OUT', 'GND', '10p', ('Y1', '2'))
res('R1', '10k', 'BOOT0', 'GND', 'RC0402FR-0710KL'); res('R2', '4.7k', 'VBAT', 'SCL', 'RC0402FR-074K7L', 'bus pull-up on the supply that stays on'); res('R3', '4.7k', 'VBAT', 'SDA', 'RC0402FR-074K7L', 'bus pull-up on the supply that stays on')
# --- cell contacts
part('BT1', 'Cell +, side spring', 'Keystone', '110', 'watch:Keystone_110', 'watch:Contact_Plus', {1: 'VBAT'}, (9.1, 2.7), 3.17, 'ONE', LAND, (.27, .27, 'digikey.com 4499205; price at 100 not seen'))
part('BT2', 'Cell -, flat spring', 'Keystone', '112', 'watch:Keystone_112', 'watch:Contact_Minus', {1: 'GND'}, (15.9, 7.6), 1.05, 'ONE', LAND, (.55, .55, 'digikey.com 4499206; price at 100 not seen'))
# --- display
part('U5', 'TPS22917DBVR', 'TI', 'TPS22917DBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'Power_Management:TPS22917DBV', {1: 'VBAT', 2: 'GND', 3: 'EPD_ON', 4: 'EPD_SLOW', 5: None, 6: 'VEPD'}, (1.6, 2.9), 1.45, 'KICAD', 'display supply switch', (.48, .30, 'edinventory.com quoting DigiKey'))
cap('C27', '1u', 'VBAT', 'GND', '1u', ('U5', '1')); cap('C28', '1u', 'VBAT', 'GND', '1u', ('U6', '1'))
cap('C9', '33n', 'VBAT', 'EPD_SLOW', '33n', ('U5', '4'), 'slows the switch so filling the big capacitors draws about 12 mA'); res('R4', '1M', 'EPD_ON', 'GND', 'RC0402FR-071ML', 'keeps the display off while the processor starts')
cap('C10', '100u', 'VEPD', 'GND', '100u', ('J1', '16')); cap('C11', '100u', 'VEPD', 'GND', '100u', ('J1', '16')); cap('C12', '1u', 'VEPD', 'GND', '1u', ('J1', '15'))
part('J1', 'Display ribbon', 'Hirose', 'FH34SRJ-24S-0.5SH(50)', 'watch:FH34SRJ-24S_ribbon_numbers', 'watch:GDEY0154D67', {**{k: v[1] for k, v in EPD.items()}, 'MP1': 'GND', 'MP2': 'GND'}, (14.0, 3.8), 1.0, 'WATCHY', LAND, (.48, .28, 'flux.ai quoting DigiKey; lcsc.com C324726'))
part('Q1', 'Si1308EDL', 'Vishay', 'SI1308EDL-T1-GE3', 'Package_TO_SOT_SMD:SOT-323_SC-70', 'Transistor_FET:Si1308EDL', {1: 'GDR', 2: 'RESE', 3: 'SW'}, (1.25, 2.0), 1.1, 'KICAD', 'display booster', (.48, .20, 'newark.com 05AC7745; price at 100 is a guess'))
part('L1', '47uH 380mA', 'Murata', 'LQH3NPN470MMEL', 'Inductor_SMD:L_Taiyo-Yuden_NR-30xx', 'Device:L', {1: 'VEPD', 2: 'SW'}, (3, 3), 1.5, 'ONE', LAND, (.31, .22, 'oemstrade.com quoting Newark; price at 100 is a guess'))
part('D1', 'MBR0530', 'onsemi', 'MBR0530T1G', 'Diode_SMD:D_SOD-123', 'Diode:MBR0530', {1: 'VGH', 2: 'SW'}, (2.7, 1.6), 1.35, 'KICAD', price=(.14, .091, 'digikey.com 918575'))
part('D2', 'MBR0530', 'onsemi', 'MBR0530T1G', 'Diode_SMD:D_SOD-123', 'Diode:MBR0530', {1: 'GND', 2: 'FLY'}, (2.7, 1.6), 1.35, 'KICAD', price=(.14, .091, 'digikey.com 918575'))
part('D3', 'MBR0530', 'onsemi', 'MBR0530T1G', 'Diode_SMD:D_SOD-123', 'Diode:MBR0530', {1: 'FLY', 2: 'VGL'}, (2.7, 1.6), 1.35, 'KICAD', price=(.14, .091, 'digikey.com 918575'))
cap('C13', '1u 50V', 'FLY', 'SW', '1u50', ('D2', '2')); cap('C14', '1u 50V', 'VGH', 'GND', '1u50', ('J1', '21')); cap('C15', '1u 50V', 'VGL', 'GND', '1u50', ('J1', '23'))
cap('C16', '1u 50V', 'VSH1', 'GND', '1u50', ('J1', '20')); cap('C17', '1u 50V', 'VSL', 'GND', '1u50', ('J1', '22')); cap('C18', '1u 50V', 'VSH2', 'GND', '1u50', ('J1', '5')); cap('C19', '1u 50V', 'VCOM', 'GND', '1u50', ('J1', '24')); cap('C20', '1u', 'VCORE', 'GND', '1u', ('J1', '18'))
res('R5', '2.2 1%', 'RESE', 'GND', 'RC0402FR-072R2L', 'booster current sense'); res('R6', '1M', 'GDR', 'GND', 'RC0402FR-071ML', 'keeps the booster off with no display fitted')
# --- sensors
part('U2', 'TMAG5273A1', 'TI', 'TMAG5273A1QDBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'watch:TMAG5273A1', {1: 'SCL', 2: 'GND', 3: 'GND', 4: 'VBAT', 5: 'KNOB_INT', 6: 'SDA'}, (1.6, 2.9), 1.45, 'SPARKFUN', 'interrupt is open drain: use the processor pull-up', (.95, .68, 'digikey.co.uk 15666785, GBP 0.75 and 0.54 at about 1.27'))
cap('C21', '100n', 'VBAT', 'GND', '100n', ('U2', '4'))
part('U3', 'BMA400', 'Bosch', 'BMA400', 'Package_LGA:Kionix_LGA-12_2x2mm_P0.5mm_LayoutBorder2x4y', 'watch:BMA400', {1: 'GND', 2: 'SDA', 3: 'VBAT', 4: None, 5: 'MOTION_INT1', 6: 'MOTION_INT2', 7: 'VBAT', 8: 'GND', 9: 'GND', 10: 'VBAT', 11: None, 12: 'SCL'}, (2, 2), .95, 'SPARKFUN', 'same pads as the BMA423 on the Watchy board', (2.19, 1.61, 'digikey.com 8634935'))
cap('C22', '100n', 'VBAT', 'GND', '100n', ('U3', '3')); cap('C23', '100n', 'VBAT', 'GND', '100n', ('U3', '7'))
part('U7', 'TEMT6000X01', 'Vishay', 'TEMT6000X01', 'watch:TEMT6000X01', 'watch:TEMT6000X01', {1: 'LIGHT_ON', 2: 'LIGHT', 3: None}, (4, 2), 1.05, 'DIGIKEY', price=(.97, .69, 'digikey.com.br 1681410'))
res('R7', '10k', 'LIGHT', 'GND', 'RC0402FR-0710KL', 'turns the light current into a voltage')
cap('C29', '470n', 'LIGHT', 'GND', '470n', ('U7', '2'), 'with R7 smooths over 4.7 ms, so a dimmed phone screen does not confuse the light link')
# --- vibration motor
part('U6', 'TPS22917DBVR', 'TI', 'TPS22917DBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'Power_Management:TPS22917DBV', {1: 'VBAT', 2: 'GND', 3: 'BUZZ_ON', 4: 'BUZZ_SLOW', 5: 'VBUZZ', 6: 'VBUZZ'}, (1.6, 2.9), 1.45, 'KICAD', 'motor supply switch', (.48, .30, 'edinventory.com quoting DigiKey'))
cap('C24', '1n', 'VBAT', 'BUZZ_SLOW', '1n', ('U6', '4')); res('R8', '1M', 'BUZZ_ON', 'GND', 'RC0402FR-071ML', 'keeps the motor off while the processor starts')
part('U4', 'DRV2605L', 'TI', 'DRV2605LDGSR', 'Package_SO:VSSOP-10_3x3mm_P0.5mm', 'Driver_Haptic:DRV2605LDGS', {1: 'BUZZ_REG', 2: 'SCL_M', 3: 'SDA_M', 4: 'GND', 5: 'VBUZZ', 6: 'VBUZZ', 7: 'MOTOR_P', 8: 'GND', 9: 'MOTOR_N', 10: 'VBUZZ'}, (3, 3), 1.1, 'KICAD', price=(2.28, 1.38, 'digikey.com 5177909'))
cap('C25', '1u', 'VBUZZ', 'GND', '1u', ('U4', '10')); cap('C26', '1u', 'BUZZ_REG', 'GND', '1u', ('U4', '1'))
part('Q2', 'Si1308EDL', 'Vishay', 'SI1308EDL-T1-GE3', 'Package_TO_SOT_SMD:SOT-323_SC-70', 'Transistor_FET:Si1308EDL', {1: 'VBUZZ', 2: 'SCL_M', 3: 'SCL'}, (1.25, 2.0), 1.1, 'KICAD', 'cuts the bus off while the motor driver has no power', (.48, .20, 'newark.com 05AC7745; price at 100 is a guess'))
part('Q3', 'Si1308EDL', 'Vishay', 'SI1308EDL-T1-GE3', 'Package_TO_SOT_SMD:SOT-323_SC-70', 'Transistor_FET:Si1308EDL', {1: 'VBUZZ', 2: 'SDA_M', 3: 'SDA'}, (1.25, 2.0), 1.1, 'KICAD', 'cuts the bus off while the motor driver has no power', (.48, .20, 'newark.com 05AC7745; price at 100 is a guess'))
res('R9', '10k', 'VBUZZ', 'SCL_M', 'RC0402FR-0710KL'); res('R10', '10k', 'VBUZZ', 'SDA_M', 'RC0402FR-0710KL')
part('M1', 'Vibration motor', 'Vybronics', 'VG0832013D', 'watch:VG0832013D', 'watch:Motor', {1: 'MOTOR_P', 2: 'MOTOR_N'}, (8, 8), 3.25, 'ONE', LAND, (3.62, 2.84, 'digikey.com 9974290'))
# --- test pads
TP = ['VBAT', 'GND', 'SWDIO', 'SWCLK', 'NRST', 'TX', 'RX', 'PIEZO', 'SPARE1', 'RADIO_ON', 'RADIO_IRQ', 'VEPD', 'SCL', 'SDA']
for i, n in enumerate(TP, 1): part(f'TP{i}', n, '', '', 'watch:TestPad', 'Connector:TestPoint', {1: n}, (1, 1), 0, 'ONE', 'bare pad')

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
BODY_OFF = {'J1': (0, -.35)}          # the socket's body is not centred on its pads

# --- shape, from cad/watch.py and INTERFACE.md. x right, y towards 12 o'clock, seen from the front
POCKET = dict(w=33.0, l=38.5, r=1.2)
HEIGHT = 6.08                      # board underside to the clear back, with 0.5 foam behind the display
PAD = .35                          # the soft 0.5 pad between cell and back, squeezed, as cad/watch.py has it
KNOB = (12.6, -18.6)
CELL = dict(x=0.5, y=6.3, r=12.25, thick=5.0)      # half a millimetre right, so that its rim squeezes the side spring
LEVER = dict(y=-9.15, x=7.0, clear=.4)             # how far the ribbon socket's lever reaches when open, and the room it needs
IRON = 9.0                                         # nothing with iron, ferrite or thick nickel layers nearer the knob sensor than this
RIBBON = dict(x0=-7.1, x1=7.1, y0=-17.6, y1=-12.9)   # ribbon with its ears, centred on the display. INTERFACE.md says x = 4.2: see README.md
TAB_X, TAB_Y = 10.3, -18.95
THICK = 0.8
OX, OY = 100.0, 100.0              # KiCad page position of 0, 0
