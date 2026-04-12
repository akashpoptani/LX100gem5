**LX100**

The project takes irregular memory-access traces, optionally converts and reorders them using a hash-table + linked-list based scheme, then evaluates the reordered trace in Ramulator to see whether DRAM behavior improves. The main knobs are `numentriesTable`, `whichhashfunction`, and `numrows`. 

**What the code does**

`architecturev4.py` works tile by tile. A tile is the block between `S ...` and `E ...` markers in the trace. For each tile, it:

* parses all `LD`/`ST` accesses,
* extracts `addr`, `bank`, `row`, `col`,
* computes a hash ID per access using one of several hash functions such as `identity`, `divide32`, `divide64`, `interleave`, `interleaveBetter`, `special1`...`special6`, `bottom5`, `xorlogic`, `knuths`,
* inserts accesses into a software model of the hardware structure,
* and finally emits a reordered trace for that tile, then prints `EOF` at the end. 

The final main flow in the code is:

* parse trace into tiles,
* initialize `FirstPointerTable` and `LinkedListTable`,
* for each tile: print tile start, call `fill_tables(...)`, call `release(...)`, print tile end,
* then print `EOF`. 

**Simulated data structure**

The design being simulated is:

* **HashFunction**: maps an incoming address to a `HashID`.
* **FirstPointerTable**: small table of size `numentriesTable`; each entry points to the head of a chain, or is empty.
* **LinkedListTable**: larger table of size `numrows`; each entry stores:

  * address,
  * hot vector over columns,
  * next pointer.

Functionally, accesses with the same hash bucket go to the same FirstPointerTable entry, and the LinkedListTable stores the chained entries for addresses that collide in that bucket. The hot vector merges columns for the same row-like address group. This is exactly the hardware picture too: a small hash table feeding a linked-list structure; in the hardware sketch, the linked-list table is split into a BCAM-like address match structure plus SRAM storing hot vector and next pointer. The example hardware drawing shows a 32-entry hash table and a 2048-entry linked-list table.

**Important implementation behavior**

For each hash bin:

* if the bucket is empty, a new LinkedListTable node is allocated;
* if an existing node matches the row/address group, the corresponding hot-vector bit is set;
* otherwise traversal continues through `nxt` until match or a new node is appended;
* when the tile ends, `release(...)` walks the tables and prints the reordered accesses back out. 

There was also follow-on analysis work around:

* traversal count per hash bin / per tile,
* unique row counting,
* coalescing degree,
* collision metrics,
* Ramulator parsing scripts for cycles / bandwidth / row-buffer-hit-rate.  

**Trace format**

Two trace styles appeared during development:

Older/sample “R/M” tile format:

* `S INST_TYPE REGION_ID`
* `R HM itr addr channel rank bankgroup bank row col wid`
* `E INST_TYPE REGION_ID` 

The current `architecturev4.py` input expects lines like:

* `S RMW 26 8`
* `LD 0x236c4600 0 0 1 0 2267 12`
* ...
* `E RMW 26 8`
  as in your `sample_test.txt` usage. 

**How to run the main code**

For a single test:

```bash
python3 architecturev4.py sample_test.txt --numentriesTable 32 --whichhashfunction interleaveBetter --numrows 128
```

That is the usage you documented for the sample. 

The final code also supports:

```bash
python3 architecturev4.py <input_trace> --numentriesTable <N> --whichhashfunction <HASH> --numrows <R>
```

because the parser exposes `filename`, `numentriesTable`, `whichhashfunction`, and `numrows` as command-line arguments. 

**Full experiment pipeline**

The correct workflow later became:

1. **Convert** original trace

```bash
python3 traceconversion.py /data2/arkhadem/akash_trace/bfs.txt /data2/akashpt/traces/bfs.txt 8
```

2. **Reorder** converted trace

```bash
python3 architecture.py /data2/akashpt/traces/bfs.txt --numentriesTable 1024 --whichhashfunction special5 --numrows 2048 &> /data2/akashpt/ReorderedTraces/bfs.txt
```

3. **Run Ramulator on converted trace** (`no_output`)

```bash
$RAMULATOR_BIN -f "$RAMULATOR_CONFIG" --param Frontend.path=/data2/akashpt/traces/bfs.txt &> /home/akashpt/ramulator_log_1024_2048_special5/bfs_no_output.log
```

4. **Run Ramulator on reordered trace** (`yes_output`)

```bash
$RAMULATOR_BIN -f "$RAMULATOR_CONFIG" --param Frontend.path=/data2/akashpt/ReorderedTraces/bfs.txt &> /home/akashpt/ramulator_log_1024_2048_special5/bfs_yes_output.log
```

This “converted traces in `/data2/akashpt/traces/` and reordered traces in `/data2/akashpt/ReorderedTraces/`” setup was explicitly settled on. 

**Batch execution**

The intended batch mode is **per-trace serial, across-traces parallel**:

* for each trace: convert → reorder → Ramulator no_output → Ramulator yes_output,
* but different traces run in parallel. 

The batch traces were:
`bfs, bc, cg, gradzatp, gradzatp_invert, gradzatz_invert, gradzatz, PRO, PRH, spatter`. 

**Ramulator metrics extraction**

A separate parser script was built to read Ramulator logs and compute:

* `cycles = SYS0_memory_system_total_cycles`
* `BW = (RD + WR) * 64 / (cycles * 0.625)`
* `RB hit rate = (RD + WR - ACT) * 100 / (RD + WR)`

where:

* `RD = CH0_num_RD_commands_T + CH1_num_RD_commands_T`
* `WR = CH0_num_WR_commands_T + CH1_num_WR_commands_T`
* `ACT = CH0_num_ACT_commands_T + CH1_num_ACT_commands_T`  

It outputs CSV summaries comparing `no_output` vs `yes_output`, and later was extended to scan multiple `ramulator_log_*` directories and summarize whole experiment families. 

***Important Change to improve Latency***

**Change to 2 hash tables instead of 1**
From the final design image, the natural interpretation is:

* use **2 hash tables of 32 entries each**
* choose the table using **`RO % 2`**
* use **`BA + BG + CH`** to index within that table

So logically:

* `table_sel = RO % 2`
* `bucket_idx = f(BA, BG, CH)`  → 32 buckets
* `FirstPointerTable` becomes `FirstPointerTable[2][32]` instead of `FirstPointerTable[32]`

**Code changes needed for 2 tables**

* Replace:

  * `FirstPointerTable = [-1] * numentriesTable`
* With:

  * `FirstPointerTable = [[-1] * numentriesTable for _ in range(2)]`
* On insert/traverse/release:

  * compute `table_sel = row % 2` or `(addr >> 18) % 2`
  * use `FirstPointerTable[table_sel][id_val]`
* `LinkedListTable` can stay shared.
* `release()` must scan both hash tables.

**Net effect of 2 tables**
* reduces pressure/collisions per table,
* gives a cleaner mapping:
  * **RO parity selects table**
  * **CH/BG/BA select bucket**
  * **RO full value + hotvector live in linked-list SRAM**
**Final hardware direction:** split head-pointer SRAM into **2 hash tables selected by `RO%2`**, while keeping the linked-list/hotvector storage shared.

**Summary**

This project implements a software model of a hash-table + linked-list memory-reordering structure, emits reordered traces tile-by-tile, and compares original vs reordered DRAM behavior in Ramulator using cycles, bandwidth, and row-buffer-hit-rate as the main metrics.  