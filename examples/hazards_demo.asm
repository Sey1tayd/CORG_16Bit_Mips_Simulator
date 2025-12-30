addi r1, r0, 10
add r2, r1, r1
add r3, r2, r1
addi r4, r0, 5
nop
add r5, r4, r1
sw r3, 0(r0)
lw r6, 0(r0)
add r7, r6, r1
addi r1, r0, 5
addi r2, r0, 5
beq r1, r2, 2
addi r3, r0, 19
addi r4, r0, 18
addi r5, r0, 12
j 3
addi r6, r0, 17
addi r7, r0, 16
add r1, r1, r5
sw r1, 1(r0)
halt
