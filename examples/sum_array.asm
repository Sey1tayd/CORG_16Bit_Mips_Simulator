addi r1, r0, 5
sw r1, 10(r0)
addi r1, r0, 10
sw r1, 11(r0)
addi r1, r0, 15
sw r1, 12(r0)
addi r1, r0, 20
sw r1, 13(r0)
addi r1, r0, 25
sw r1, 14(r0)
addi r2, r0, 0
addi r3, r0, 10
addi r4, r0, 15
lw r1, 0(r3)
add r2, r2, r1
addi r3, r3, 1
beq r3, r4, 2
j -4
sw r2, 0(r0)
halt
