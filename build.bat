@echo off
rem Build both the floorplanning driver and the test suite with the system g++.
setlocal
cd /d "%~dp0"
if not exist bin mkdir bin
set CXX=g++
set FLAGS=-O2 -std=c++17 -Wall -Wextra -Iinclude -static-libgcc -static-libstdc++
echo [1/2] building bin\floorplan.exe
%CXX% %FLAGS% src\instance.cpp src\btree.cpp src\cost.cpp src\sa.cpp src\ranker.cpp src\parquet_sa.cpp src\sp_sa.cpp src\main.cpp -o bin\floorplan.exe || exit /b 1
echo [2/2] building bin\test_floorplan.exe
%CXX% %FLAGS% src\instance.cpp src\btree.cpp src\cost.cpp src\sa.cpp src\ranker.cpp src\parquet_sa.cpp src\sp_sa.cpp tests\test_floorplan.cpp -o bin\test_floorplan.exe || exit /b 1
echo done.
