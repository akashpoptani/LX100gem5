# LX100gem5

Usage: python3 architecturev4.py sample_test.txt --numentriesTable 32 --whichhashfunction interleaveBetter --numrows 128

##Running on Ramulator:

Ramulator takes in txt file and gives the bandwidth and other metrics.

RAMULATOR_BIN="......../DXPIM/ext/ramulator2/ramulator2/build/ramulator2"
RAMULATOR_CONFIG="...../DXPIM/ext/ramulator2/ramulator2/example_gem5_config2.yaml"
RAMULATOR_LOG_DIR="......"

$RAMULATOR_BIN -f "$RAMULATOR_CONFIG" --param Frontend.path="$REORDERED_DIR/${trace}.txt" &> "$RAMULATOR_LOG_DIR/${trace}.log"