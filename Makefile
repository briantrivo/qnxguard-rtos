CC ?= gcc
QNX_CC ?= qcc
CFLAGS ?= -O2 -Wall -Wextra -std=c11 -DQNXGUARD_CLI_MAIN

all: qnxguard_watchdog

qnxguard_watchdog: src/qnx_ipc_watchdog.c
	$(CC) $(CFLAGS) -o $@ $<

qnx8: src/qnx_ipc_watchdog.c
	$(QNX_CC) -Vgcc_ntox86_64 $(CFLAGS) -o qnxguard_watchdog_qnx8 $<

test:
	python -m unittest discover -s tests -v

clean:
	rm -f qnxguard_watchdog qnxguard_watchdog_qnx8
