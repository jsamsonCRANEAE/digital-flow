// Links the packed artwork straight into the plugin binary (GCC/Clang, incl. MinGW).
#ifdef _WIN32
__asm__(".section .rdata,\"dr\"\n");
#else
__asm__(".section .rodata\n");
#endif
__asm__(".balign 16\n"
        ".globl lofi_assets\n"
        "lofi_assets:\n"
        ".incbin \"" LOFI_ASSET_PACK "\"\n"
        ".globl lofi_assets_end\n"
        "lofi_assets_end:\n"
        ".byte 0\n"
        ".text\n");
