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
