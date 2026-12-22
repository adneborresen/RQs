BUILD ?= build
CXX ?= g++
# -ffp-contract=off keeps scores identical across CPUs: no fused multiply-add.
CXXFLAGS ?= -std=c++20 -O3 -march=native -ffp-contract=off -Wall -Wextra -Wshadow -pthread

.PHONY: all engine native test pilot finalists clean
all: engine $(BUILD)/prep
engine: $(BUILD)/rqsim
native: $(BUILD)/native

# Built aside and moved into place, so that replays running at the same time never miss the file.
$(BUILD)/rqsim: src/rqsim.cpp src/relatives.hpp src/program.hpp src/simulate.hpp src/policies.hpp src/rule.hpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@.new src/rqsim.cpp
	@mv $@.new $@

$(BUILD)/prep: src/prep.cpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ src/prep.cpp -lzstd

# native_rules.hpp is written by rq2/native.py: the rules to compile.
$(BUILD)/native: src/native.cpp src/rule.hpp src/common.hpp $(BUILD)/native_rules.hpp
	$(CXX) $(CXXFLAGS) -I$(BUILD) -Isrc -o $@ src/native.cpp

test: engine
	python3 -m pytest -q

# One command to repeat the pilot, searches included, and compare every number with the stored ones.
pilot: engine
	python3 -m rq2.pilot

# One command to evaluate the frozen finalists: downloads the test traffic, replays, writes the reports.
finalists: all
	python3 -m rq2.prepare test
	python3 -m rq2.prepare transfer
	python3 -m rq2.final development
	python3 -m rq2.report development
	python3 -m rq2.prepare reserve
	python3 -m rq2.final extension
	python3 -m rq2.report extension

clean:
	rm -rf $(BUILD)
