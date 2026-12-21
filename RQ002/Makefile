BUILD ?= build
CXX ?= g++
# -ffp-contract=off keeps scores identical across CPUs: no fused multiply-add.
CXXFLAGS ?= -std=c++20 -O3 -march=native -ffp-contract=off -Wall -Wextra -Wshadow -pthread

.PHONY: all engine test clean
all: engine $(BUILD)/prep_kv
engine: $(BUILD)/rqsim

$(BUILD)/rqsim: src/rqsim.cpp src/simulate.hpp src/policies.hpp src/rule.hpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ src/rqsim.cpp

$(BUILD)/prep_kv: src/prep_kv.cpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ src/prep_kv.cpp -lzstd

test: engine
	python3 -m pytest -q

clean:
	rm -rf $(BUILD)
