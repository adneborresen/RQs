BUILD ?= build
CXX ?= g++
# -ffp-contract=off keeps scores identical across CPUs: no fused multiply-add.
CXXFLAGS ?= -std=c++20 -O3 -march=native -ffp-contract=off -Wall -Wextra -Wshadow -pthread

.PHONY: all engine native test clean
all: engine $(BUILD)/prep
engine: $(BUILD)/rqsim
native: $(BUILD)/native

$(BUILD)/rqsim: src/rqsim.cpp src/program.hpp src/simulate.hpp src/policies.hpp src/rule.hpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ src/rqsim.cpp

$(BUILD)/prep: src/prep.cpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ src/prep.cpp -lzstd

# native_rules.hpp is written by rq2/native.py: the rules to compile.
$(BUILD)/native: src/native.cpp src/rule.hpp src/common.hpp $(BUILD)/native_rules.hpp
	$(CXX) $(CXXFLAGS) -I$(BUILD) -Isrc -o $@ src/native.cpp

test: engine
	python3 -m pytest -q

clean:
	rm -rf $(BUILD)
