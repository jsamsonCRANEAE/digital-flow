#include <stdint.h>
#include <string.h>
extern uint32_t _sidata, _sdata, _edata, __bss_start__, __bss_end__, __stack; int main(int, char **); void initialise_monitor_handles(void); void exit(int); void __libc_init_array(void);
void Reset_Handler(void) { memcpy(&_sdata, &_sidata, (size_t)((char *)&_edata - (char *)&_sdata)); memset(&__bss_start__, 0, (size_t)((char *)&__bss_end__ - (char *)&__bss_start__)); initialise_monitor_handles(); __libc_init_array(); exit(main(0, 0)); }
static void Fault(void) { static const char m[] = "FAULT\n"; (void)m; exit(99); }
__attribute__((section(".vectors"), used)) static void *const V[] = {&__stack, Reset_Handler, Fault, Fault, Fault, Fault, Fault};
