#!/usr/bin/env python3
"""Test stall flag behavior"""

import sys
sys.path.insert(0, '.')

from cpu_core.assembler import Assembler
from cpu_core.cpu import CPU
from cpu_core.disassembler import Disassembler

asm_code = """addi r1, r0, 5
addi r2, r0, 3
add r3, r1, r2
sw r3, 0(r0)
lw r4, 0(r0)
sub r5, r3, r2"""

instructions, errors = Assembler.assemble(asm_code)
cpu = CPU()
cpu.load_program(instructions)

for cycle in range(1, 9):
    print(f"\n=== Cycle {cycle} ===")
    print(f"Before step:")
    print(f"  PC: {cpu.pc}")
    print(f"  IF/ID: {Disassembler.disassemble(cpu.if_id.instr)}")
    print(f"  ID/EX: {Disassembler.disassemble(cpu.id_ex.instr)}")
    print(f"  stall flag: {cpu.hazard_info.get('stall', False)}")
    print(f"  flush_idex flag: {cpu.hazard_info.get('flush_idex', False)}")
    
    cpu.step()
    
    state = cpu.get_state()
    print(f"After step:")
    print(f"  PC: {cpu.pc}")
    print(f"  IF/ID: {Disassembler.disassemble(cpu.if_id.instr)}")
    print(f"  ID/EX: {Disassembler.disassemble(cpu.id_ex.instr)}")
    print(f"  stall flag: {state['hazards']['stall']}")
    print(f"  flush_idex flag: {cpu.hazard_info.get('flush_idex', False)}")

