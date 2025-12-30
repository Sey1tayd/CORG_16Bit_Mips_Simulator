#!/usr/bin/env python3
"""Test Cycle 6 in detail"""

import sys
sys.path.insert(0, '.')

from cpu_core.assembler import Assembler
from cpu_core.cpu import CPU
from cpu_core.disassembler import Disassembler
from cpu_core.isa import CTRL_MEMREAD
from cpu_core.hazard import HazardDetectionUnit

asm_code = """addi r1, r0, 5
addi r2, r0, 3
add r3, r1, r2
sw r3, 0(r0)
lw r4, 0(r0)
sub r5, r3, r2"""

instructions, errors = Assembler.assemble(asm_code)
cpu = CPU()
cpu.load_program(instructions)

# Run until cycle 5
for i in range(5):
    cpu.step()

print("=== BEFORE Cycle 6 ===\n")
print(f"PC: {cpu.pc}")
print(f"IF/ID: {cpu.if_id.instr:04X} = {Disassembler.disassemble(cpu.if_id.instr)}")
print(f"ID/EX: {cpu.id_ex.instr:04X} = {Disassembler.disassemble(cpu.id_ex.instr)}")

if_id_rs = (cpu.if_id.instr >> 9) & 0x7
if_id_rt = (cpu.if_id.instr >> 6) & 0x7
id_ex_memread = (cpu.id_ex.ctrl >> CTRL_MEMREAD) & 1

print(f"\nHazard detection inputs:")
print(f"  ID/EX.memread = {id_ex_memread}")
print(f"  ID/EX.rt = {cpu.id_ex.rt}")
print(f"  IF/ID.rs = {if_id_rs}")
print(f"  IF/ID.rt = {if_id_rt}")

pc_write, if_id_write, id_ex_flush = HazardDetectionUnit.detect(
    id_ex_memread, cpu.id_ex.rt, if_id_rs, if_id_rt
)
print(f"\nHazard detection result:")
print(f"  pc_write = {pc_write}")
print(f"  if_id_write = {if_id_write}")
print(f"  id_ex_flush = {id_ex_flush}")
print(f"  => stall = {not pc_write}")

print(f"\nCurrent flush_idex flag: {cpu.hazard_info.get('flush_idex', False)}")

print("\n=== Execute Cycle 6 ===\n")
cpu.step()

print("=== AFTER Cycle 6 ===\n")
print(f"PC: {cpu.pc}")
print(f"IF/ID: {cpu.if_id.instr:04X} = {Disassembler.disassemble(cpu.if_id.instr)}")
print(f"ID/EX: {cpu.id_ex.instr:04X} = {Disassembler.disassemble(cpu.id_ex.instr)}")
state = cpu.get_state()
print(f"Stall: {state['hazards']['stall']}")
print(f"flush_idex: {cpu.hazard_info.get('flush_idex', False)}")

