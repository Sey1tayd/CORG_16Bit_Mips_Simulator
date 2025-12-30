# Fibonacci sequence: Store F(0), F(1), F(2), ... in memory starting at address 0
# F(0)=0, F(1)=1, F(2)=1, F(3)=2, F(4)=3, F(5)=5, F(6)=8, ...

# Initialize: F(0) = 0, F(1) = 1
addi r1, r0, 0      # r1 = F(0) = 0
addi r2, r0, 1      # r2 = F(1) = 1

# Store first two Fibonacci numbers
sw r1, 0(r0)        # mem[0] = F(0) = 0
sw r2, 1(r0)        # mem[1] = F(1) = 1

# Initialize loop counter and memory index
addi r3, r0, 2      # r3 = memory index (starts at 2, will store F(2), F(3), ...)
addi r4, r0, 6      # r4 = remaining numbers to calculate (6 more: F(2) through F(7))

# Loop: Calculate and store next Fibonacci numbers
loop:
add r5, r1, r2      # r5 = F(n) = F(n-2) + F(n-1)
sw r5, 0(r3)        # mem[r3] = F(n)
add r1, r0, r2      # r1 = F(n-1) (shift for next iteration)
add r2, r0, r5      # r2 = F(n) (shift for next iteration)
addi r3, r3, 1      # Increment memory index
addi r4, r4, -1     # Decrement counter
beq r4, r0, end     # If counter == 0, jump to end
j loop              # Jump back to start of loop
end:
halt
