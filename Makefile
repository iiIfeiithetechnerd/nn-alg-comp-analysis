
CC = gcc
CFLAGS = -O2 -Wall
PYTHON = python3
CARGO = cargo


PORT ?= /dev/ttyACM0
PI ?= pi4
TRIAL ?= 1
DATA_DIR = data


DAEMON = data_collect
RUST_DIR = rule_based_alg_src
RUST_BIN = $(RUST_DIR)/target/release/rule_based_alg

.PHONY: all build train rule nn clean


all: build train

build: $(DAEMON) $(RUST_BIN)

$(DAEMON): data_collect.c
	$(CC) $(CFLAGS) data_collect.c -o $(DAEMON)

$(RUST_BIN): $(RUST_DIR)/src/main.rs
	cd $(RUST_DIR) && $(CARGO) build --release

train: weights.npz

weights.npz: neural_net.py
	$(PYTHON) neural_net.py --train


$(DATA_DIR):
	mkdir -p $(DATA_DIR)


rule: build $(DATA_DIR)
	./$(DAEMON) $(PORT) $(DATA_DIR)/$(PI)_rule_trial$(TRIAL).csv ./$(RUST_BIN)


nn: $(DAEMON) train $(DATA_DIR)
	./$(DAEMON) $(PORT) $(DATA_DIR)/$(PI)_nn_trial$(TRIAL).csv "$(PYTHON) neural_net.py"

clean:
	rm -f $(DAEMON) weights.npz
	cd $(RUST_DIR) && $(CARGO) clean