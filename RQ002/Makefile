BUILD ?= build
CXX ?= g++
CXXFLAGS ?= -O3 -march=native -Wall -Wextra -Wshadow
# Kept apart because some environments bring their own CXXFLAGS. -ffp-contract=off keeps scores
# identical across CPUs: no fused multiply-add.
override CXXFLAGS += -std=c++20 -ffp-contract=off -pthread

.PHONY: all engine native test pilot finalists clean
all: engine $(BUILD)/prep $(BUILD)/disks
engine: $(BUILD)/rqsim
native: $(BUILD)/native

# Built aside and moved into place, so that replays running at the same time never miss the file.
$(BUILD)/rqsim: src/rqsim.cpp src/policysmith.hpp src/pool.hpp src/relatives.hpp src/program.hpp src/simulate.hpp src/policies.hpp src/rule.hpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@.new src/rqsim.cpp
	@mv $@.new $@

$(BUILD)/prep: src/prep.cpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ src/prep.cpp -lzstd

$(BUILD)/disks: src/disks.cpp src/common.hpp
	@mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) -o $@ src/disks.cpp -lzstd

# native_rules.hpp holds the rules to compile and is written by rq2/native.py, which then calls this target.
$(BUILD)/native: src/native.cpp src/rule.hpp src/common.hpp $(BUILD)/native_rules.hpp
	$(CXX) $(CXXFLAGS) -I$(BUILD) -Isrc -o $@ src/native.cpp

test: engine
	python3 -m pytest -q

# One command to repeat the pilot, searches included, and compare every number with the stored ones.
pilot: engine
	python3 -m rq2.pilot

# One command to evaluate the frozen finalists: downloads the test traffic, replays, compares every count with the
# stored ones, writes the reports and holds them against an independent analysis and the README. unknown_sizes.py
# repeats the replays of the Meta CDN logs without the objects of unknown size.
finalists: all
	python3 -m rq2.prepare test
	python3 -m rq2.prepare transfer
	python3 -m rq2.final development
	python3 -m rq2.report development
	python3 -m rq2.prepare reserve
	python3 -m rq2.final extension
	python3 -m rq2.report extension
	python3 scripts/unknown_sizes.py
	python3 -m pytest -q tests/test_recheck.py tests/test_readme.py

clean:
	rm -rf $(BUILD)
