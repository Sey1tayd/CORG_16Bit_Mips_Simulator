# Test program: 16-bit register values exceeding imm6 range (31)
# This demonstrates that register operations can produce values > 31
# and store them in registers and data memory

# Load values that when added will exceed 31
addi r1, r0, 20      # r1 = 20
addi r2, r0, 15      # r2 = 15
add r3, r1, r2       # r3 = 35 (exceeds imm6 max of 31)

# Store large value to memory
sw r3, 0(r0)         # mem[0] = 35

# Load it back
lw r4, 0(r0)         # r4 = 35

# Add more to get even larger value
# Build 100 using multiple ADDI (since imm6 max is 31)
addi r5, r0, 31      # r5 = 31
addi r5, r5, 31      # r5 = 62
addi r5, r5, 31      # r5 = 93
addi r5, r5, 7       # r5 = 100
add r6, r3, r5       # r6 = 135

# Store large value
sw r6, 1(r0)         # mem[1] = 135

# Test with larger values (near 16-bit limit)
# Build 200 using multiple ADDI
addi r1, r0, 31      # r1 = 31
addi r1, r1, 31      # r1 = 62
addi r1, r1, 31      # r1 = 93
addi r1, r1, 31      # r1 = 124
addi r1, r1, 31      # r1 = 155
addi r1, r1, 31      # r1 = 186
addi r1, r1, 14      # r1 = 200

# Build 150 using multiple ADDI
addi r2, r0, 31      # r2 = 31
addi r2, r2, 31      # r2 = 62
addi r2, r2, 31      # r2 = 93
addi r2, r2, 31      # r2 = 124
addi r2, r2, 26      # r2 = 150

add r3, r1, r2       # r3 = 350

# Store to memory
sw r3, 2(r0)         # mem[2] = 350

# Test multiplication effect (using repeated addition)
# r1 = 50, r2 = 10, result = 500 (way beyond imm6 range)
# Build 50 using multiple ADDI
addi r1, r0, 31      # r1 = 31
addi r1, r1, 19      # r1 = 50
addi r2, r0, 10      # r2 = 10
add r3, r1, r1       # r3 = 100 (2 * 50)
add r3, r3, r3       # r3 = 200 (4 * 50)
add r3, r3, r3       # r3 = 400 (8 * 50)
add r3, r3, r2       # r3 = 410

# Store result
sw r3, 3(r0)         # mem[3] = 410

# ============================================
# JAL (Jump And Link) Example
# JAL saves PC+1 to r7 and jumps to target address
# This is used for function calls - r7 stores return address
# ============================================
j skip_function      # Jump forward to skip function definition
halt                 # This should not execute

# Function definition: adds 10 to r1
add_10_function:
    addi r1, r1, 10  # r1 = r1 + 10
    jr r7            # Return to caller using return address in r7
    halt             # Should not reach here

skip_function:
    # Call function using JAL
    addi r1, r0, 5   # r1 = 5 (before function call)
    jal add_10_function  # Call function: r7 = return address (PC+1), jump to function
    # After function returns via JR, execution continues here
    # r1 should now be 15 (5 + 10)
    sw r1, 4(r0)     # mem[4] = 15 (result from function)

# ============================================
# JR (Jump Register) Example  
# JR jumps to address stored in a register
# Used for returning from functions (with r7) or indirect jumps
# ============================================
    # Example 1: Return from function (already shown above with JAL)
    # JAL saves return address to r7, JR r7 returns to that address
    
    # Example 2: Indirect jump using JR
    # Store target PC address in a register, then jump to it
    addi r2, r0, 15  # r2 = 15 (target PC address)
    
    # Jump to address stored in r2
    jr r2            # Jump to PC = r2 (PC = 15)
    halt             # Should not execute (skipped by JR)
    halt             # Should not execute
    halt             # Should not execute

# Code at PC 15 (after JR jump):
target_label:
    # Build 200 using multiple ADDI
    addi r3, r0, 31  # r3 = 31
    addi r3, r3, 31  # r3 = 62
    addi r3, r3, 31  # r3 = 93
    addi r3, r3, 31  # r3 = 124
    addi r3, r3, 31  # r3 = 155
    addi r3, r3, 31  # r3 = 186
    addi r3, r3, 14  # r3 = 200 (this executes after JR jump)
    sw r3, 5(r0)     # mem[5] = 200

halt

