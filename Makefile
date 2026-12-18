CXX      ?= g++
CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra -Iinclude -static-libgcc -static-libstdc++
LDFLAGS  ?=
BIN      := bin
SRC_CORE := src/instance.cpp src/btree.cpp src/cost.cpp src/sa.cpp src/ranker.cpp src/parquet_sa.cpp src/sp_sa.cpp

all: $(BIN)/floorplan.exe $(BIN)/test_floorplan.exe

$(BIN):
	mkdir -p $(BIN)

$(BIN)/floorplan.exe: $(SRC_CORE) src/main.cpp include/floorplan.h | $(BIN)
	$(CXX) $(CXXFLAGS) $(SRC_CORE) src/main.cpp -o $@ $(LDFLAGS)

$(BIN)/test_floorplan.exe: $(SRC_CORE) tests/test_floorplan.cpp include/floorplan.h | $(BIN)
	$(CXX) $(CXXFLAGS) $(SRC_CORE) tests/test_floorplan.cpp -o $@ $(LDFLAGS)

test: $(BIN)/test_floorplan.exe
	./$(BIN)/test_floorplan.exe data

clean:
	rm -rf $(BIN)

.PHONY: all test clean
