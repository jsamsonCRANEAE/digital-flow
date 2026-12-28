CORE = $(wildcard core/*.c)
CF = -std=gnu11 -Wall -Wextra -Wshadow -Wno-misleading-indentation -Icore
OUT ?= build
test: $(CORE) test/fake.c test/test.c
	@mkdir -p $(OUT) && gcc $(CF) -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=undefined $^ -o $(OUT)/test && $(OUT)/test
.PHONY: test
sim: $(CORE) test/fake.c test/sim.c
	@mkdir -p $(OUT) && gcc $(CF) -O2 $^ -o $(OUT)/sim && (for i in 0 1 2 3; do $(OUT)/sim $$i > $(OUT)/sim$$i.json & done; wait) && cat $(OUT)/sim?.json
.PHONY: sim
# the same tests on an emulated ARM core, to catch anything that only works on a PC
arm-test: $(CORE) test/fake.c test/test.c
	@mkdir -p $(OUT) && arm-none-eabi-gcc $(CF) -mcpu=cortex-m3 -mthumb -Os -DSTEPS=20000 -DGARBAGE=2000 --specs=rdimon.specs -T test/qemu.ld $^ test/qemu_start.c -o $(OUT)/test.elf
	@timeout 100 qemu-system-arm -M mps2-an385 -nographic -semihosting-config enable=on,target=native -kernel $(OUT)/test.elf
size: $(CORE)
	@mkdir -p $(OUT)/m0 && cd $(OUT)/m0 && for f in $(CORE); do arm-none-eabi-gcc -std=c11 -mcpu=cortex-m0plus -mthumb -Os -ffunction-sections -fdata-sections -fstack-usage -I../../core -c ../../$$f || exit 1; done; arm-none-eabi-size -t *.o | tail -1; sort -t'	' -k2 -n *.su | tail -1
.PHONY: arm-test size
web: $(CORE) web/port.c
	@mkdir -p $(OUT) && clang --target=wasm32 -std=gnu11 -Os -ffreestanding -nostdlib -Icore -Iweb/inc -Wall -Wno-misleading-indentation -Wl,--no-entry -Wl,--strip-all -Wl,-z,stack-size=8192 $^ -o web/watch.wasm && ls -la web/watch.wasm | cut -d' ' -f5
.PHONY: web
light: $(CORE) test/fake.c test/light.c
	@mkdir -p $(OUT) && (for h in 20 25 34 40 50 67; do (gcc $(CF) -O2 -DLIGHT_HALF=$$h $^ -lm -o $(OUT)/light$$h && $(OUT)/light$$h 200 > $(OUT)/light$$h.json) & done; wait) && cat $(OUT)/light??.json
.PHONY: light

# ---- the real chip (port/README.md). Clone ST's and Arm's headers beside this repository, or say where they are ----
# make fw = the watch's own board. make fw BENCH=1 = a NUCLEO-U083RC with breakout boards. make release = both, ready to load, in release/
ST ?= /home/user/stmicroelectronics/cmsis-device-u0
CMSIS ?= /home/user/ARM-software/CMSIS_6/CMSIS/Core/Include
PORT = $(wildcard port/*.c)
M0 = -mcpu=cortex-m0plus -mthumb
KIND = $(if $(BENCH),bench,board)
CHIP = $(if $(BENCH),u083,u073)
FW = $(OUT)/fw-$(KIND)
FWSRC = $(CORE) $(PORT) $(ST)/Source/Templates/system_stm32u0xx.c $(ST)/Source/Templates/gcc/startup_stm32$(CHIP)xx.s
FWOBJ = $(addprefix $(FW)/,$(addsuffix .o,$(notdir $(FWSRC))))
SOURCE := $(shell LC_ALL=C; cat core/*.[ch] port/*.[ch] port/flash.ld | sha256sum | cut -c1-12)
FWF = -std=gnu11 -Os -g $(M0) $(if $(BENCH),-DSTM32U083xx -DBENCH,-DSTM32U073xx) -DBUILD='"$(KIND) image $(SOURCE)"' -ffunction-sections -fdata-sections -fno-common -fstack-usage -fcallgraph-info=su -Wall -Wextra -Wshadow -Wno-misleading-indentation -Icore -Iport -isystem $(CMSIS) -isystem $(ST)/Include
fw:
	@test -f $(ST)/Include/stm32$(CHIP)xx.h -a -f $(CMSIS)/core_cm0plus.h || { echo "set ST= and CMSIS=, see port/README.md"; exit 1; }
	@mkdir -p $(FW) && for f in $(FWSRC); do arm-none-eabi-gcc $(FWF) -c $$f -o $(FW)/$$(basename $$f).o & p="$$p $$!"; done; for i in $$p; do wait $$i || exit 1; done
	@arm-none-eabi-gcc $(M0) --specs=nano.specs -nostartfiles -Wl,--gc-sections -Wl,-Map=$(FW)/watch.map -T port/flash.ld $(FWOBJ) -o $(FW)/watch.elf
	@arm-none-eabi-objcopy -O binary $(FW)/watch.elf $(FW)/watch.bin && arm-none-eabi-objcopy -O ihex $(FW)/watch.elf $(FW)/watch.hex && arm-none-eabi-nm $(FW)/watch.elf > $(FW)/watch.sym
	@python3 port/size.py $(FW)
.PHONY: fw
# the drivers, the loop and the self-test on a PC, with pretend parts
port-test: $(CORE) $(filter-out port/chip.c,$(PORT)) test/port_sim.c test/port_test.c
	@mkdir -p $(OUT) && gcc $(CF) -Iport -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=undefined -Wl,--wrap=app_event,--wrap=hal_wake_at $^ -lm -o $(OUT)/port-test && $(OUT)/port-test $(ONLY)
.PHONY: port-test
# both images, on a pretend chip that counts cycles
fw-test:
	@$(MAKE) --no-print-directory fw && $(MAKE) --no-print-directory fw BENCH=1
	@gcc $(CF) -O2 -fsanitize=undefined -fshort-enums $(CORE) test/port_sim.c test/port_emu.c -lm -o $(OUT)/port-emu && $(OUT)/port-emu
.PHONY: fw-test
# what people load. release-check says whether the files in release/ still match the sources
R = release
release:
	@mkdir -p $(R) && $(MAKE) --no-print-directory fw && $(MAKE) --no-print-directory fw BENCH=1
	@for k in bench board; do cp $(OUT)/fw-$$k/watch.bin $(R)/watch_$$k.bin && cp $(OUT)/fw-$$k/watch.hex $(R)/watch_$$k.hex || exit 1; done; chmod 644 $(R)/*.bin $(R)/*.hex
	@cd $(R) && sha256sum watch_bench.bin watch_bench.hex watch_board.bin watch_board.hex > SHA256SUMS
	@python3 port/release.py $(SOURCE) $(ST) $(CMSIS) > $(R)/BUILD.txt && cat $(R)/BUILD.txt
release-check:
	@$(MAKE) --no-print-directory fw >/dev/null && $(MAKE) --no-print-directory fw BENCH=1 >/dev/null
	@cmp $(OUT)/fw-board/watch.bin $(R)/watch_board.bin && cmp $(OUT)/fw-bench/watch.bin $(R)/watch_bench.bin && cd $(R) && sha256sum -c --quiet SHA256SUMS && echo "release/ matches source $(SOURCE)"
.PHONY: release release-check
