import argparse
import statistics
import math

def inst_func(tile_lines):
    inst_type = "LD"
    for line in tile_lines:
        if line.startswith("E"):
            parts = line.strip().split()
            # Don't assume it's a number
            inst_type = parts[1]  # or map it if needed
            inst_type = "LD" if parts[1] in ("LD", "RMW") else "ST"
    return inst_type

# Parses a tile's lines and extracts addr, bank, row, col, ids
def extract_tile_data(tile_lines):
    addr = {}
    bank = {}
    row = {}
    col = {}
    ids = {}
    itr = 0
    inst_type = "LD"

    for line in tile_lines:
        if line.startswith(("LD", "ST")):
            parts = line.strip().split()
            if len(parts) < 8:
                continue  # Skip malformed lines
                # itr = int(parts[2])
            addr[itr] = int(parts[1], 16)
            bank[itr] = int(parts[5]) + 4 * int(parts[4]) + 16 * int(parts[2])
            row[itr] = int(parts[6])
            col[itr] = int(parts[7])
            ids[itr] = 0
            itr = itr + 1
        if line.startswith("E"):
            parts = line.strip().split()
            # Don't assume it's a number
            inst_type = parts[1]  # or map it if needed
            inst_type = "LD" if parts[1] in ("LD", "RMW") else "ST"
    return addr, bank, row, col, ids, inst_type

# Trace parser for multiple tiles
def parse_trace_file(filename):
    tiles = []
    current_tile = []
    inside_tile = False

    with open(filename, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith("S "):
                current_tile = []
                inside_tile = True
            if inside_tile:
                current_tile.append(line)
            if line.startswith("E ") and inside_tile:
                tiles.append(current_tile)
                inside_tile = False

    return tiles

# TODO: Add Logic to perform Hash Function (keep this f function modular - such that i can keep changing this function and try different functions) and store it in ids[itr]
def hash_function(address, whichhashfunction, numentriesTable):
    # For now, just use identity function as placeholder
    # Add more hash functions here as needed
    if whichhashfunction == "identity":
        return address
    if whichhashfunction == "divide32":
        return int(address // 32)
    if whichhashfunction == "divide64":
        return int(address // 64)
    if whichhashfunction == "interleave":
        temp = address
        # address = int(address // 64)
        # chid = address%2
        # address = int(address // 128)
        # bankInChannel = address%16
        # bank = bankInChannel*2 + chid
        bank = ( (temp >> 14) % 4 ) * 8 + ((temp >> 16) % 4) * 2 + ((temp >> 6) % 2)
        # if ((temp >> 14) % 4 == 0 and
        #     (temp >> 16) % 4 == 2 and
        #     (temp >> 18) == 2274 and
        #     (temp >> 6) % 2 == 0):
            # print(bank, "Troubler?")
        # you have to reverse the id to get bank
        return bank
    if whichhashfunction == "interleaveBetter":
        temp = address
        bank = ( (temp >> 16) % 4 ) * 8 + ((temp >> 14) % 4) * 2 + ((temp >> 6) % 2)
        return bank
    if whichhashfunction == "special1":
        address = int(address // 64)
        chid = address%2
        address = int(address // 2)
        coid = address%128
        address = int(address // 128)
        address = address*2 + chid
        address = address*128 + coid
        return address
    if whichhashfunction == "special2":
        address = int(address // 64)
        chid = address & 1
        address = address >> 1
        coid = address & 0x7F
        address = address >> 7
        # bgid = address & 0x11
        # address = address >> 2
        # baid = address & 0x11
        # address = address >> 2
        address = (address << 1) | chid
        address = (address << 7) | coid
        return address
    if whichhashfunction == "special3":
        msb = address >> 16
        rem = address & ((1 << 16) - 1)
        return (rem << 16) | msb
    if whichhashfunction == "special4":
        msb = address >> 20
        print(address, msb)
        rem = address & ((1 << 12) - 1)
        return (rem << 20) | msb
    if whichhashfunction == "special5":
        msb = address >> 18 % 32
        # print(address, msb)
        return msb
    if whichhashfunction == "special6":
        msb = address >> 18 % 32
        bit1 = int((address >> 18) // 256)
        # bit2 = int((address >> 18) // 128) % 2
        # bit3 = int((address >> 18) // (1024*8)) % 4
        # msb = msb + 32*(bit1 + bit2*4 + bit3* 8)
        msb = msb + 32*bit1
        # print(address, msb)
        return msb
    if whichhashfunction == "bottom5":
        msb = address >> 18 % 32
        bit1 = address >> (33-int(math.log2(numentriesTable)))
        msb = msb + bit1*32
        # print(address, msb)
        return msb
    if whichhashfunction == "xorlogic":
        msb = address >> 18 % 32
        bit1 = address >> 23 % 32
        bit2 = address >> 28 % 32
        # print(address, msb)
        return (msb^bit1^bit2)
    if whichhashfunction == "knuths":
        msb = address >> 18 * 2654435761 >> (int(math.log2(numentriesTable)-1))
        # print(address, msb)
        return msb
    else:
        raise ValueError(f"Unsupported hash function: {whichhashfunction}")

# Applies the hash function to generate ids
def compute_ids(addr, whichhashfunction, numentriesTable):
    ids = {}
    for itr in addr:
        ids[itr] = hash_function(addr[itr], whichhashfunction, numentriesTable)
    return ids

# TODO: 
# release() function - only because there aren't enough entries left OR the tile is over
# loop over all entries in FirstPointerTable:
#     for every entry - PrintTraverse(firstPointer, 0)

# TODO:
# PrintTraverse(pointer, firstornot):
# if firstornot==0:
#     temp = pointer
# if hotvector !=0:
#     print addr(pointer), hotvectorentrynumber (only the first column number - rest will be done next time - this is how interleaving is imlemented here)
#     printhappened = true;
# check if the nxtPointer value in the LinkedListTable corresponding to that pointer is null - 
#     if yes then
#         if printhappened: PrintTraverse(temp, 0)
#         else : continue
#     if no then
#     call PrintTraverse(nxtPointer, 1)

def decode_address(addr):
    wid = addr & 0b111111  # last 6 bits
    addr >>= 6

    ch = addr & 0b1
    addr >>= 1

    co = addr & 0b1111111  # 7 bits
    addr >>= 7

    bg = addr & 0b11
    addr >>= 2

    ba = addr & 0b11
    addr >>= 2

    ro = addr & 0xFFFF  # 16 bits

    return ro, ba, bg, co, ch

def replace_bits(address, co, start=7, end=13):
    """
    Replace bits [start:end] (inclusive) in 'address' with bits from 'co'.
    Bits are zero-indexed from LSB.
    """
    # Number of bits to replace
    num_bits = end - start + 1
    
    # Mask for the bits to clear in address
    mask = ((1 << num_bits) - 1) << start
    
    # Clear those bits in the original address
    address_cleared = address & ~mask
    
    # Get the relevant bits from 'co'
    co_bits = (co & ((1 << num_bits) - 1)) << start
    
    # Combine the cleared address with the new bits
    new_address = address_cleared | co_bits
    
    return new_address


def release(FirstPointerTable, LinkedListTable, inst_type):
    """
    Release function:
    Called when the tile ends OR when no space is left in LinkedListTable.
    It traverses and prints all chains.
    """
    # Just clear everything for verification that the code written so far is correct

    # while (no entry in FirstPointerTable is empty):
    #     if(FirstPointerTable[itr]=-1)
    #         itr++
    #         continue
    #     ELSE:
    #         LinkedListTable[FirstPointerTable[itr]] print address, columns
    #         LinkedListTable[FirstPointerTable[itr]]
    #         FirstPointerTable[itr] = LinkedListTable[FirstPointerTable[itr]][nxt]
    #         itr++
    #         continue

    itr = 0
    hotvector_size=128
    n = len(FirstPointerTable)

    def all_empty(FirstPointerTable):
        return all(entry == -1 for entry in FirstPointerTable)

    def verify_empty(FirstPointerTable, LinkedListTable):
        ok1 = all(entry == -1 for entry in FirstPointerTable)
        ok2 = all(entry["address"] == -1 for entry in LinkedListTable)
        # print(f"FirstPointerTable empty? {ok1}, LinkedListTable empty? {ok2}")

    while not all_empty(FirstPointerTable):
        if FirstPointerTable[itr] == -1:
            itr = (itr + 1) % n
            continue
        
        node_index = FirstPointerTable[itr]
        node = LinkedListTable[node_index]

        # Print address and all columns where hotvector == 1
        for idx, bit in enumerate(node["hotvector"]):
            if bit == 1:
                # print(node["address"], co)
                ro, ba, bg, co, ch = decode_address(node["address"])
                addressCombined = replace_bits(node["address"], idx, 7, 13)
                # print(addressCombined)
                # if(ro==2274 and ba==0 and bg==2 and ch==0):
                #     print("Twix Found", sum(node["hotvector"]))
                print(f'{str(inst_type)} {hex(addressCombined)} {ch} 0 {bg} {ba} {ro} {idx}')

        # Clear this node
        node["address"] = -1
        node["hotvector"] = [0] * hotvector_size

        # Move head to next pointer
        FirstPointerTable[itr] = node["nxt"]
        node["nxt"] = -1

        itr = (itr + 1) % n
    verify_empty(FirstPointerTable, LinkedListTable)

    # print("LinkedList is empty")

    # # Clear FirstPointerTable
    # for i in range(len(FirstPointerTable)):
    #     FirstPointerTable[i] = -1

    # # Clear LinkedListTable in-place
    # for entry in LinkedListTable:
    #     entry["address"] = -1
    #     entry["hotvector"] = [0] * hotvector_size
    #     entry["nxt"] = -1

    # for entry in FirstPointerTable:
    #     if entry != -1:  # valid head pointer
    #         PrintTraverseWrong(entry, 0, LinkedListTable)

def PrintTraverseWrong(pointer, firstornot, LinkedListTable, head=None):
    """
    Traverses and prints one linked list chain starting from `pointer`.
    
    pointer : int
        Index into LinkedListTable
    firstornot : int
        0 = head of chain, 1 = continuing chain
    LinkedListTable : list
        The linked list storage
    """
    if pointer == -1:
        return

    printhappened = False

    # For restarting from head later
    if firstornot == 0:
        head = pointer

    entry = LinkedListTable[pointer]
    if entry["address"] != -1:
        # find first column with a '1' in hotvector
        try:
            colnum = entry["hotvector"].index(1)
            print(f"addr={entry['address']} row={entry['address']<<18} col={colnum}")
            printhappened = True
            entry["hotvector"][colnum] = 0
        except ValueError:
            entry["address"] = -1
            pass  # hotvector is all zeros

    nxt = entry["nxt"]

    if nxt == -1:
        if printhappened and any(1 in node["hotvector"] for node in LinkedListTable if node["address"] != -1) :
            # start again from head of this chain # only restart if there is any hotvector left in the chain
            PrintTraverse(head, 0, LinkedListTable, head)
        else:
            return
    else:
        # continue traversal
        PrintTraverse(nxt, 1, LinkedListTable, head)

# TODO: updating the LinkedListTable
# traverse(frstpointer, addr):
# check if (address >> 18 == addr >> 18) then
#     if yes then
#         hot vector : make the particular col (col = (addr >> 7) & (hotvector_size - 1) ) 1
#     if no
#     check if the nxtPointer (last part of the entry in LinkedListTable) value in the LinkedListTable corresponding to that frstpointer is null -
#         if yes
#             1. fill this nxtPointer (last part of the entry in LinkedListTable) with the first available empty LinkedListTable entry number if you find it otherwise 
#             -> if none of the entries in LinkedListTable are not empty then call release()
#             2. also fill the LinkedListTable's nxtPointer (last part of the entry in LinkedListTable) entry with addr, hot vector with only the particular col (col = (addr >> 7) & (hotvector_size - 1) ) 1, -1
#         if no
#             call traverse(nxtPointer(last second part of the entry in LinkedListTable), addr)

def releaseOne(LinkedListTable, lastEntryPointer, inst_type):
    # releasing only the LinkedList's last entry
    node = LinkedListTable[lastEntryPointer]
    hotvector_size=128

    # Print address and all columns where hotvector == 1
    for idx, bit in enumerate(node["hotvector"]):
        if bit == 1:
            # print(node["address"], co)
            ro, ba, bg, co, ch = decode_address(node["address"])
            addressCombined = replace_bits(node["address"], idx, 7, 13)
            # print(addressCombined)
            # if(ro==2274 and ba==0 and bg==2 and ch==0):
            #     print("Twix Found", sum(node["hotvector"]))
            print(f'{str(inst_type)} {hex(addressCombined)} {ch} 0 {bg} {ba} {ro} {idx}')
    # Clear this node
    node["address"] = -1
    node["hotvector"] = [0] * hotvector_size

def releaseOneEachBank(FirstPointerTable, LinkedListTable, inst_type):
    hotvector_size=128
    for itr in range(len(FirstPointerTable)):
        if FirstPointerTable[itr] == -1:
            continue
        node_index = FirstPointerTable[itr]
        node = LinkedListTable[node_index]

        # Print address and all columns where hotvector == 1
        for idx, bit in enumerate(node["hotvector"]):
            if bit == 1:
                # print(node["address"], co)
                ro, ba, bg, co, ch = decode_address(node["address"])
                addressCombined = replace_bits(node["address"], idx, 7, 13)
                # print(addressCombined)
                # if(ro==2274 and ba==0 and bg==2 and ch==0):
                #     print("Twix Found", sum(node["hotvector"]))
                print(f'{str(inst_type)} {hex(addressCombined)} {ch} 0 {bg} {ba} {ro} {idx}')

        # Clear this node
        node["address"] = -1
        node["hotvector"] = [0] * hotvector_size

        # Move head to next pointer
        FirstPointerTable[itr] = node["nxt"]
        node["nxt"] = -1

def traverse(frstpointer, addr, LinkedListTable, numrows, hotvector_size, release_fn, id_val, FirstPointerTable, col_id, inst_type):
    """
    Traverse the linked list starting from `frstpointer` to insert/update addr.

    frstpointer : int
        Index into LinkedListTable where traversal starts
    addr : int
        Current address to insert
    LinkedListTable : list
        The linked list storage
    numrows : int
        Total number of entries available in LinkedListTable
    hotvector_size : int
        Number of column indexing
    release_fn : function
        Callback function to call if the table is full
    """

    # row identifier = upper bits
    addr_bits = addr >> 14
    node_bits = LinkedListTable[frstpointer]["address"] >> 14
    addr_ch = (addr >> 6) % 2
    node_ch = (LinkedListTable[frstpointer]["address"] >> 6) % 2 if LinkedListTable[frstpointer]["address"] != -1 else -1
    # column identifier = lower bits
    col = col_id
    addrnode = LinkedListTable[frstpointer]["address"]

    # if (node_bits == addr_bits) and (addr_ch == node_ch):
    if ((addr>>14)%4 == (addrnode>>14)%4) and ((addr>>16)%4 == (addrnode>>16)%4) and (addr>>18 == addrnode>>18) and (addr_ch == node_ch):
        # if(node_bits == 2274*16+2 and addr_ch==0):
        #     print("Lets Nacho", addr >> 6, LinkedListTable[frstpointer]["address"] >> 6, frstpointer, node_bits, addr_bits, node_ch, addr_ch, col)
        #     print("Lets Nacho", hex(addr), node_ch, "0", (addr>>14)%4, (addr>>16)%4, addr>>18, col)
        #     print("Lets Nacho", hex(addrnode), node_ch, "0", (addrnode>>14)%4, (addrnode>>16)%4, addrnode>>18, col)
        # if(LinkedListTable[frstpointer]["hotvector"][col] == 1):
        #     print("meow same row , same column")
        # ✅ Same row → just set hotvector bit
        LinkedListTable[frstpointer]["hotvector"][col] = 1
        return

    # ❌ Different row → check if nxt exists
    nxt = LinkedListTable[frstpointer]["nxt"]

    if nxt == -1:
        # Need to allocate a new node
        # Find first free LinkedListTable entry
        free_index = next((i for i, entry in enumerate(LinkedListTable) if entry["address"] == -1), None)
        # print(LinkedListTable[free_index]["address"])
        
        if free_index is None:
            # print(LinkedListTable)
            # print("LinkedListTable is full 2")
            # No free slots → release table
            releaseOneEachBank(FirstPointerTable, LinkedListTable, inst_type)
            # release_fn()
            free_index = next((i for i, entry in enumerate(LinkedListTable) if entry["address"] == -1), None)
            if free_index is None:
                raise RuntimeError("LinkedListTable is full even after release.")
            FirstPointerTable[id_val] = frstpointer
            # Fill new entry
            LinkedListTable[frstpointer]["address"] = addr
            LinkedListTable[frstpointer]["hotvector"] = [0] * hotvector_size
            if(LinkedListTable[frstpointer]["hotvector"][col] == 1):
                print("meow")
            LinkedListTable[frstpointer]["hotvector"][col] = 1
            # Update current node’s nxt pointer
            LinkedListTable[frstpointer]["nxt"] = -1

        else:
            # Fill new entry
            LinkedListTable[free_index]["address"] = addr
            LinkedListTable[free_index]["hotvector"] = [0] * hotvector_size
            if(LinkedListTable[free_index]["hotvector"][col] == 1):
                print("meow nota")
            LinkedListTable[free_index]["hotvector"][col] = 1
            LinkedListTable[free_index]["nxt"] = -1

            # Update current node’s nxt pointer
            LinkedListTable[frstpointer]["nxt"] = free_index
        return
    else:
        # Recurse down the chain
        traverse(nxt, addr, LinkedListTable, numrows, hotvector_size, release_fn, id_val, FirstPointerTable, col_id, inst_type)

# Fill Tables
def fill_tables(tile_lines, numentriesTable, whichhashfunction, numrows,
                FirstPointerTable, LinkedListTable, hotvector_size, inst_type):
    """
    Fills FirstPointerTable and LinkedListTable with addresses from a tile.
    
    tile_lines : list
        Lines of the tile
    numentriesTable : int
        Size of FirstPointerTable
    whichhashfunction : str
        Hash function to use
    numrows : int
        Size of LinkedListTable
    FirstPointerTable : list
        Head pointers for each hash bucket
    LinkedListTable : list
        Linked list nodes
    hotvector_size : int
        Number of column selection
    """

    addr, bank, row, col, _, inst_type = extract_tile_data(tile_lines)
    ids = compute_ids(addr, whichhashfunction, numentriesTable)
    # print(inst_type)

    # TODO: filling the tile in FirstPointerTable and LinkedListTable
    # Loop over all addr, ids (size of addr and ids is teh same)
    #     check if the FirstPointerTable is empty corresponding to ids%numentriesTable entry - 
    #         if yes then
    #             1. fill this entry with the first available empty LinkedListTable entry number if you find it otherwise
    #             -> if none of the entries in LinkedListTable are not empty then call release()
    #             2. also fill the LinkedListTable's nxtPointer entry with addr at that point, hot vector with 1 at the particular col, -1
    #         if no then
    #             check the value at that entry and call it frstpointer.
    #             call traverse(frstpointer, addr)

    def release_fn():
        release(FirstPointerTable, LinkedListTable, inst_type)

    for itr in addr:
        id_val = ids[itr] % numentriesTable
        curr_addr = addr[itr]
        curr_col = col[itr]
        # print(f'id_val {id_val} {addr[itr]} {curr_col}')

        if FirstPointerTable[id_val] == -1:
            # Bucket empty → allocate first node in LinkedListTable
            free_index = next((i for i, entry in enumerate(LinkedListTable) if entry["address"] == -1), None)
        
            if free_index is None:
                # print("LinkedListTable is full")
                # No free slots → release table
                release_fn()
                free_index = next((i for i, entry in enumerate(LinkedListTable) if entry["address"] == -1), None)
                if free_index is None:
                    raise RuntimeError("LinkedListTable is full even after release.")
                # print(f'id_val {id_val} {addr[itr]}')
                # Fill LinkedListTable node
                LinkedListTable[free_index]["address"] = curr_addr
                LinkedListTable[free_index]["hotvector"] = [0] * hotvector_size
                if(LinkedListTable[free_index]["hotvector"][curr_col] == 1):
                    print("meow nota 1")
                LinkedListTable[free_index]["hotvector"][curr_col] = 1
                LinkedListTable[free_index]["nxt"] = -1

                # Update FirstPointerTable
                FirstPointerTable[id_val] = free_index
            # print(f'id_val {id_val} {addr[itr]}')
            # Fill LinkedListTable node
            LinkedListTable[free_index]["address"] = curr_addr
            LinkedListTable[free_index]["hotvector"] = [0] * hotvector_size
            if(LinkedListTable[free_index]["hotvector"][curr_col] == 1):
                print("meow")
            LinkedListTable[free_index]["hotvector"][curr_col] = 1
            LinkedListTable[free_index]["nxt"] = -1

            # Update FirstPointerTable
            FirstPointerTable[id_val] = free_index
        else:
            # Bucket already has a node → traverse and update
            frstpointer = FirstPointerTable[id_val]
            traverse(frstpointer, curr_addr, LinkedListTable, numrows, hotvector_size, release_fn,id_val, FirstPointerTable, col[itr], inst_type)
        # print(FirstPointerTable, LinkedListTable)

def printstart(tile_lines):
    # Find the first control line starting with "S "
    for line in tile_lines:
        # print(line)
        if line.startswith("S "):
            print(line.strip())
            return
    print("S ???")  # fallback if not found
def printend(tile_lines):
    # Find the last control line starting with "E "
    for line in reversed(tile_lines):
        if line.startswith("E "):
            print(line.strip())
            return
    print("E ???")  # fallback if not found

def main(filename, numentriesTable, whichhashfunction, numrows):
    tiles = parse_trace_file(filename)
    hotvector_size=128

    # TODO: Make 2 tables: FirstPointerTable and LinkedListTable
    # TODO: FirstpointerTable is numentriesTable sized array where each entry can be empty (-1) or filled with a number. Initially its all empty(-1).
    # TODO: LinkedListTable is numrows sized array with 3 parts in every entry - address, numcolumnBitVector, nxtPointer
    FirstPointerTable = [-1] * numentriesTable
    LinkedListTable = [
        {"address": -1, "hotvector": [0] * hotvector_size, "nxt": -1}  # numcolumnBitVector = 128 bits
        for _ in range(numrows)
    ]

    for i, tile in enumerate(tiles):
        # print(f"\n========== Processing Tile {i} ==========")
        inst_type = inst_func(tile)
        printstart(tile)
        fill_tables(tile, numentriesTable, whichhashfunction, numrows,
                    FirstPointerTable, LinkedListTable, hotvector_size, inst_type)
        release(FirstPointerTable, LinkedListTable, inst_type)
        printend(tile)
    print("EOF")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process trace file for hashing and collision analysis.")
    parser.add_argument("filename", type=str, help="Input trace file name")
    parser.add_argument("--numentriesTable", type=int, required=True, help="Number of entries in the hash table")
    parser.add_argument("--whichhashfunction", type=str, default="identity", help="Hash function to use (e.g., identity)")
    parser.add_argument("--numrows", type=int, required=True, help="Number of rows")
    args = parser.parse_args()
    main(args.filename, args.numentriesTable, args.whichhashfunction, args.numrows)
