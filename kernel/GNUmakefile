# Nuke built-in rules.
.SUFFIXES:

# Delete the target of a failed recipe.
.DELETE_ON_ERROR:

# This is the name that our final executable will have.
# Change as needed.
override OUTPUT := kernel
DEPS_DIR := ../kernel_deps
BUILD_DIR := $(DEPS_DIR)/build
BIN_DIR := $(BUILD_DIR)/bin
OBJ_DIR := $(BUILD_DIR)/obj

# Install prefix; /usr/local is a good, standard default pick.
PREFIX := /usr/local

# User controllable toolchain and toolchain prefix.
TOOLCHAIN :=
TOOLCHAIN_PREFIX :=
ifneq ($(TOOLCHAIN),)
    ifeq ($(TOOLCHAIN_PREFIX),)
        TOOLCHAIN_PREFIX := $(TOOLCHAIN)-
    endif
endif

# User controllable C compiler command.
ifneq ($(TOOLCHAIN_PREFIX),)
    CC := $(TOOLCHAIN_PREFIX)gcc
else
    CC := $(or $(shell command -v cc 2>/dev/null),$(shell command -v gcc 2>/dev/null),/usr/bin/cc)
endif

# User controllable linker command.
LD := $(TOOLCHAIN_PREFIX)ld

# Nimble task runner used for the freestanding kernel sources.
NIMBLE := $(HOME)/.local/opt/nim-2.2.12/bin/nimble

# Defaults overrides for variables if using "llvm" as toolchain.
ifeq ($(TOOLCHAIN),llvm)
    CC := clang
    LD := ld.lld
endif

MKDIR := $(or $(shell command -v mkdir 2>/dev/null),/usr/bin/mkdir)

# User controllable C flags.
CFLAGS := -g -O2 -pipe

# User controllable C preprocessor flags. We set none by default.
CPPFLAGS :=

# User controllable nasm flags.
NASMFLAGS := -g

# User controllable linker flags. We set none by default.
LDFLAGS :=

# Ensure the dependencies have been obtained.
ifneq ($(filter-out clean distclean,$(or $(MAKECMDGOALS),default)),)
    ifeq ($(wildcard $(DEPS_DIR)/.deps-obtained),)
        $(error Please run ../kernel/get-deps first)
    endif
endif

# Check if CC is Clang.
override CC_IS_CLANG := $(shell ! $(CC) --version 2>/dev/null | grep -q '^Target: '; echo $$?)

# If the C compiler is Clang, set the target as needed.
ifeq ($(CC_IS_CLANG),1)
    override CC += \
        -target x86_64-unknown-none-elf
endif

# Internal C flags that should not be changed by the user.
override CFLAGS += \
    -Wall \
    -Wextra \
    -std=gnu11 \
    -nostdinc \
    -ffreestanding \
    -fno-stack-protector \
    -fno-stack-check \
    -fno-lto \
    -fno-PIC \
    -ffunction-sections \
    -fdata-sections \
    -m64 \
    -march=x86-64 \
    -mabi=sysv \
    -mno-80387 \
    -mno-mmx \
    -mno-sse \
    -mno-sse2 \
    -mno-red-zone \
    -mcmodel=kernel

# Internal C preprocessor flags that should not be changed by the user.
override CPPFLAGS := \
    -I src \
    -I $(DEPS_DIR)/flanterm/src \
    -I $(DEPS_DIR)/limine-protocol/include \
    -isystem $(DEPS_DIR)/freestanding-c-hdrs/include \
    $(CPPFLAGS) \
    -MMD \
    -MP

# Internal nasm flags that should not be changed by the user.
override NASMFLAGS := \
    -f elf64 \
    $(patsubst -g,-g -F dwarf,$(NASMFLAGS)) \
    -i src/ \
    -Wall

# Internal linker flags that should not be changed by the user.
override LDFLAGS += \
    -m elf_x86_64 \
    -nostdlib \
    -static \
    -z max-page-size=0x1000 \
    -z noexecstack \
    --gc-sections \
    -T linker-scripts/x86_64.lds

# Check if the linker supports -no-pie and enable it if it does.
override LD_HAS_NO_PIE := $(shell ! $(LD) --help 2>/dev/null | grep -qE '(^|[[:space:]])--?no-pie([[:space:]]|$$)'; echo $$?)

ifeq ($(LD_HAS_NO_PIE),1)
    override LDFLAGS += \
        -no-pie
endif

# Older checkouts may retain Flanterm at its former submodule path. The
# pinned dependency copy under kernel_deps is authoritative.
# Use "find" to glob all *.c, *.S, and *.asm files in the tree and obtain the
# object and header dependency file names.
override SRCFILES := $(shell { find -L src -type f ! -path 'src/ext/flanterm/*'; cd $(DEPS_DIR) && find -L cc-runtime/src flanterm/src -type f; } 2>/dev/null | LC_ALL=C sort)
override CFILES := $(filter %.c,$(SRCFILES))
override NIMFILES := $(filter src/main.nim,$(filter %.nim,$(SRCFILES)))
override ASFILES := $(filter %.S,$(SRCFILES))
override NASMFILES := $(filter %.asm,$(SRCFILES))
override OBJ := $(addprefix $(OBJ_DIR)/,$(CFILES:.c=.c.o) $(NIMFILES:.nim=.nim.o) $(ASFILES:.S=.S.o) $(NASMFILES:.asm=.asm.o))
override HEADER_DEPS := $(addprefix $(OBJ_DIR)/,$(CFILES:.c=.c.d) $(ASFILES:.S=.S.d) $(NASMFILES:.asm=.asm.d))
vpath %.c $(DEPS_DIR)

# Default target. This must come first, before header dependencies.
.PHONY: all
all: $(BIN_DIR)/$(OUTPUT)

# Include header dependencies.
-include $(HEADER_DEPS)

# Link rules for the final executable.
$(BIN_DIR)/$(OUTPUT): GNUmakefile linker-scripts/x86_64.lds $(OBJ)
	$(MKDIR) -p "$(dir $@)"
	$(LD) $(LDFLAGS) $(OBJ) -o $@

# Compilation rules for *.c files.
$(OBJ_DIR)/%.c.o: %.c GNUmakefile
	$(MKDIR) -p "$(dir $@)"
	$(CC) $(CFLAGS) $(CPPFLAGS) -c $< -o $@

# Compilation rules for *.nim files.
$(OBJ_DIR)/%.nim.o: %.nim GNUmakefile vol_kernel.nimble VERSION
	$(MKDIR) -p "$(dir $@)"
	PATH="$(HOME)/.local/opt/nim-2.2.12/bin:$${PATH}" NIM="$(HOME)/.local/opt/nim-2.2.12/bin/nim" NIM_SOURCE="$<" NIMCACHE="$(abspath $(OBJ_DIR)/nimcache/$*)" NIM_OUTPUT="$@" $(NIMBLE) --nim:"$(HOME)/.local/opt/nim-2.2.12/bin/nim" buildKernel

# Compilation rules for *.S files.
$(OBJ_DIR)/%.S.o: %.S GNUmakefile
	$(MKDIR) -p "$(dir $@)"
	$(CC) $(CFLAGS) $(CPPFLAGS) -c $< -o $@

# Compilation rules for *.asm (nasm) files.
$(OBJ_DIR)/%.asm.o: %.asm GNUmakefile
	$(MKDIR) -p "$(dir $@)"
	nasm $(NASMFLAGS) -MD $(@:.o=.d) -MP $< -o $@

# Remove object files and the final executable.
.PHONY: clean
clean:
	rm -rf "$(BIN_DIR)" "$(OBJ_DIR)"

# Remove everything built and generated including downloaded dependencies.
.PHONY: distclean
distclean: clean ; rm -rf "$(DEPS_DIR)/.deps-obtained" .cache compile_commands.json "$(DEPS_DIR)/freestanding-c-hdrs" "$(DEPS_DIR)/cc-runtime" "$(DEPS_DIR)/limine-protocol"

# Install the final built executable to its final on-root location.
.PHONY: install
install: all ; install -d "$(DESTDIR)$(PREFIX)/share/$(OUTPUT)" && install -m 644 "$(BIN_DIR)/$(OUTPUT)" "$(DESTDIR)$(PREFIX)/share/$(OUTPUT)/"

# Try to undo whatever the "install" target did.
.PHONY: uninstall
uninstall:
	rm -f "$(DESTDIR)$(PREFIX)/share/$(OUTPUT)/$(OUTPUT)"
	-rmdir "$(DESTDIR)$(PREFIX)/share/$(OUTPUT)"
