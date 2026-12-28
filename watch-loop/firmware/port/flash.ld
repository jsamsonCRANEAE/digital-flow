/* STM32U073KC: 256 KB flash, less two pages for settings and one for the self-test; 32 KB of the 40 KB RAM (the rest is the backup block, not needed). */
ENTRY(Reset_Handler)
MEMORY { FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 250K   RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 32K }
_estack = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS {
  .text : { KEEP(*(.isr_vector)) *(.text*) *(.rodata*) . = ALIGN(4);
    __preinit_array_start = .; __preinit_array_end = .; __init_array_start = .; __init_array_end = .; __fini_array_start = .; __fini_array_end = .; } > FLASH
  .ARM.exidx : { *(.ARM.exidx*) } > FLASH
  _sidata = LOADADDR(.data);
  .data : ALIGN(4) { _sdata = .; *(.ramfunc*) *(.data*) . = ALIGN(4); _edata = .; } > RAM AT > FLASH
  .bss (NOLOAD) : ALIGN(4) { _sbss = .; *(.bss*) *(COMMON) . = ALIGN(4); _ebss = .; } > RAM
  ASSERT(_estack - _ebss >= 4096, "less than 4 KB left for the stack")
}
