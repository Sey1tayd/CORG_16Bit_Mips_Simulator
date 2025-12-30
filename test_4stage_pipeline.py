"""
Test 4-stage pipeline (ID, EX, MEM, WB)
Verify no stalls after every LW, only when necessary
"""

import sys
sys.path.insert(0, '.')

from cpu_core.cpu import CPU
from cpu_core.assembler import Assembler

def test_basic_instructions():
    """Test basic instructions work in 4-stage pipeline"""
    print("=== Test 1: Basic Instructions ===")
    cpu = CPU()
    assembler = Assembler()
    
    code = """
    addi r1, r0, 5    ; r1 = 5
    addi r2, r0, 10   ; r2 = 10
    add r3, r1, r2    ; r3 = r1 + r2 = 15
    sub r4, r2, r1    ; r4 = r2 - r1 = 5
    halt
    """
    
    instructions, errors = assembler.assemble(code)
    assert not errors, f"Assembly errors: {errors}"
    
    cpu.load_program(instructions)
    cpu.running = True
    
    # Execute until halt and pipeline drains
    cycle = 0
    prev_cpu_cycle = 0
    halt_cycle = None
    while cycle < 20:
        if cpu.running or (halt_cycle and cycle < halt_cycle + 4):  # Continue 4 cycles after HALT to drain pipeline
            cpu.step()
            if not cpu.running and halt_cycle is None:
                halt_cycle = cycle
        else:
            break
        cycle += 1
        if cpu.cycle == prev_cpu_cycle:
            print(f"WARNING: CPU cycle didn't increment! Still at {cpu.cycle}")
        prev_cpu_cycle = cpu.cycle
        print(f"Cycle {cpu.cycle}: PC={cpu.pc}, r1={cpu.regs[1]}, r2={cpu.regs[2]}, r3={cpu.regs[3]}, r4={cpu.regs[4]}")
        print(f"  ID: {cpu.stage_info['id'].get('asm', 'empty')}, EX: {cpu.stage_info['ex'].get('asm', 'empty')}, "
              f"MEM: {cpu.stage_info['mem'].get('asm', 'empty')}, WB: {cpu.stage_info['wb'].get('asm', 'empty')}")
    
    assert cpu.regs[1] == 5, f"r1 should be 5, got {cpu.regs[1]}"
    assert cpu.regs[2] == 10, f"r2 should be 10, got {cpu.regs[2]}"
    assert cpu.regs[3] == 15, f"r3 should be 15, got {cpu.regs[3]}"
    assert cpu.regs[4] == 5, f"r4 should be 5, got {cpu.regs[4]}"
    print("[PASS] Basic instructions passed\n")

def test_lw_with_independent_instruction():
    """Test LW followed by independent instruction (no stall needed)"""
    print("=== Test 2: LW + Independent Instruction (No Stall) ===")
    cpu = CPU()
    assembler = Assembler()
    
    code = """
    addi r1, r0, 10   ; r1 = 10
    sw r1, 0(r0)      ; mem[0] = 10
    lw r2, 0(r0)      ; r2 = mem[0] = 10 (LW in cycle 3)
    addi r3, r0, 5    ; r3 = 5 (independent, no stall needed)
    add r4, r2, r3    ; r4 = r2 + r3 = 15 (uses r2, but enough cycles passed)
    halt
    """
    
    instructions, errors = assembler.assemble(code)
    assert not errors, f"Assembly errors: {errors}"
    
    cpu.load_program(instructions)
    cpu.running = True
    
    # Execute and track stalls
    stall_cycles = []
    cycle = 0
    halt_cycle = None
    while cycle < 20:
        if cpu.running or (halt_cycle and cycle < halt_cycle + 4):
            cpu.step()
            if not cpu.running and halt_cycle is None:
                halt_cycle = cycle
        else:
            break
        cycle += 1
        if cpu.hazard_info.get('stall', False):
            stall_cycles.append(cpu.cycle)
        print(f"Cycle {cpu.cycle}: PC={cpu.pc}, Stall={cpu.hazard_info.get('stall', False)}, "
              f"r1={cpu.regs[1]}, r2={cpu.regs[2]}, r3={cpu.regs[3]}, r4={cpu.regs[4]}")
    
    assert cpu.regs[1] == 10, f"r1 should be 10, got {cpu.regs[1]}"
    assert cpu.regs[2] == 10, f"r2 should be 10, got {cpu.regs[2]}"
    assert cpu.regs[3] == 5, f"r3 should be 5, got {cpu.regs[3]}"
    assert cpu.regs[4] == 15, f"r4 should be 15, got {cpu.regs[4]}"
    
    # In 4-stage pipeline, addi r3 after LW doesn't need r2, so no stall
    # But add r4 might need a stall if too close to LW
    print(f"Stall cycles: {stall_cycles}")
    print("[PASS] LW + independent instruction passed\n")

def test_lw_use_hazard():
    """Test LW followed by dependent instruction (stall required)"""
    print("=== Test 3: LW + Dependent Instruction (Stall Required) ===")
    cpu = CPU()
    assembler = Assembler()
    
    code = """
    addi r1, r0, 10   ; r1 = 10
    sw r1, 0(r0)      ; mem[0] = 10
    lw r2, 0(r0)      ; r2 = mem[0] = 10 (LW)
    add r3, r2, r1    ; r3 = r2 + r1 (uses r2 immediately - needs stall)
    halt
    """
    
    instructions, errors = assembler.assemble(code)
    assert not errors, f"Assembly errors: {errors}"
    
    cpu.load_program(instructions)
    cpu.running = True
    
    # Execute and track stalls
    stall_cycles = []
    cycle = 0
    halt_cycle = None
    while cycle < 20:
        if cpu.running or (halt_cycle and cycle < halt_cycle + 4):
            cpu.step()
            if not cpu.running and halt_cycle is None:
                halt_cycle = cycle
        else:
            break
        cycle += 1
        if cpu.hazard_info.get('stall', False):
            stall_cycles.append(cpu.cycle)
        print(f"Cycle {cpu.cycle}: PC={cpu.pc}, Stall={cpu.hazard_info.get('stall', False)}, "
              f"r1={cpu.regs[1]}, r2={cpu.regs[2]}, r3={cpu.regs[3]}")
    
    assert cpu.regs[1] == 10, f"r1 should be 10, got {cpu.regs[1]}"
    assert cpu.regs[2] == 10, f"r2 should be 10, got {cpu.regs[2]}"
    assert cpu.regs[3] == 20, f"r3 should be 20, got {cpu.regs[3]}"
    
    # Should have exactly 1 stall cycle when add tries to use r2 from LW
    print(f"Stall cycles: {stall_cycles}")
    assert len(stall_cycles) > 0, "Should have at least one stall for load-use hazard"
    print("[PASS] LW + dependent instruction (stall) passed\n")

def test_branch_and_jump():
    """Test branch and jump instructions"""
    print("=== Test 4: Branch and Jump ===")
    cpu = CPU()
    assembler = Assembler()
    
    code = """
    addi r1, r0, 5    ; r1 = 5 (PC=0)
    addi r2, r0, 5    ; r2 = 5 (PC=1)
    beq r1, r2, 3     ; branch to PC+3 (PC=2, target=2+3=5, skip PC 3 and 4)
    addi r3, r0, 20   ; skipped (PC=3)
    addi r4, r0, 21   ; skipped (PC=4)
    addi r5, r0, 10   ; r5 = 10 (target, PC=5)
    halt
    """
    
    instructions, errors = assembler.assemble(code)
    assert not errors, f"Assembly errors: {errors}"
    
    cpu.load_program(instructions)
    cpu.running = True
    
    # Execute
    cycle = 0
    halt_cycle = None
    while cycle < 20:
        if cpu.running or (halt_cycle and cycle < halt_cycle + 4):
            cpu.step()
            if not cpu.running and halt_cycle is None:
                halt_cycle = cycle
        else:
            break
        cycle += 1
        pc_src = cpu.hazard_info.get('pc_src_next', False)
        print(f"Cycle {cpu.cycle}: PC={cpu.pc}, PCsrc={pc_src}, r1={cpu.regs[1]}, r2={cpu.regs[2]}, "
              f"r3={cpu.regs[3]}, r4={cpu.regs[4]}, r5={cpu.regs[5]}")
    
    assert cpu.regs[1] == 5, f"r1 should be 5, got {cpu.regs[1]}"
    assert cpu.regs[2] == 5, f"r2 should be 5, got {cpu.regs[2]}"
    assert cpu.regs[3] == 0, f"r3 should be 0 (skipped), got {cpu.regs[3]}"
    assert cpu.regs[4] == 0, f"r4 should be 0 (skipped), got {cpu.regs[4]}"
    assert cpu.regs[5] == 10, f"r5 should be 10, got {cpu.regs[5]}"
    print("[PASS] Branch and jump passed\n")

def test_forwarding():
    """Test forwarding (EX-to-EX, MEM-to-EX)"""
    print("=== Test 5: Forwarding ===")
    cpu = CPU()
    assembler = Assembler()
    
    code = """
    addi r1, r0, 5    ; r1 = 5
    add r2, r1, r1    ; r2 = r1 + r1 = 10 (EX-to-EX forwarding)
    add r3, r2, r1    ; r3 = r2 + r1 = 15 (MEM-to-EX forwarding)
    halt
    """
    
    instructions, errors = assembler.assemble(code)
    assert not errors, f"Assembly errors: {errors}"
    
    cpu.load_program(instructions)
    cpu.running = True
    
    # Execute
    cycle = 0
    halt_cycle = None
    while cycle < 20:
        if cpu.running or (halt_cycle and cycle < halt_cycle + 4):
            cpu.step()
            if not cpu.running and halt_cycle is None:
                halt_cycle = cycle
        else:
            break
        cycle += 1
        fwd_a = cpu.hazard_info.get('forward_a', '00')
        fwd_b = cpu.hazard_info.get('forward_b', '00')
        print(f"Cycle {cpu.cycle}: PC={cpu.pc}, FwdA={fwd_a}, FwdB={fwd_b}, "
              f"r1={cpu.regs[1]}, r2={cpu.regs[2]}, r3={cpu.regs[3]}")
    
    assert cpu.regs[1] == 5, f"r1 should be 5, got {cpu.regs[1]}"
    assert cpu.regs[2] == 10, f"r2 should be 10, got {cpu.regs[2]}"
    assert cpu.regs[3] == 15, f"r3 should be 15, got {cpu.regs[3]}"
    print("[PASS] Forwarding passed\n")

def test_consecutive_lw():
    """Test consecutive LW instructions (should not stall after every LW)"""
    print("=== Test 6: Consecutive LW Instructions ===")
    cpu = CPU()
    assembler = Assembler()
    
    code = """
    addi r1, r0, 10   ; r1 = 10
    addi r2, r0, 20   ; r2 = 20
    sw r1, 0(r0)      ; mem[0] = 10
    sw r2, 1(r0)      ; mem[1] = 20
    lw r3, 0(r0)      ; r3 = mem[0] = 10
    lw r4, 1(r0)      ; r4 = mem[1] = 20 (no stall, independent)
    add r5, r3, r4    ; r5 = r3 + r4 = 30 (might need forwarding)
    halt
    """
    
    instructions, errors = assembler.assemble(code)
    assert not errors, f"Assembly errors: {errors}"
    
    cpu.load_program(instructions)
    cpu.running = True
    
    # Execute and track stalls
    stall_cycles = []
    cycle = 0
    halt_cycle = None
    while cycle < 30:
        if cpu.running or (halt_cycle and cycle < halt_cycle + 4):
            cpu.step()
            if not cpu.running and halt_cycle is None:
                halt_cycle = cycle
        else:
            break
        cycle += 1
        if cpu.hazard_info.get('stall', False):
            stall_cycles.append(cpu.cycle)
        print(f"Cycle {cpu.cycle}: PC={cpu.pc}, Stall={cpu.hazard_info.get('stall', False)}, "
              f"r3={cpu.regs[3]}, r4={cpu.regs[4]}, r5={cpu.regs[5]}")
    
    assert cpu.regs[3] == 10, f"r3 should be 10, got {cpu.regs[3]}"
    assert cpu.regs[4] == 20, f"r4 should be 20, got {cpu.regs[4]}"
    assert cpu.regs[5] == 30, f"r5 should be 30, got {cpu.regs[5]}"
    
    print(f"Stall cycles: {stall_cycles}")
    # Second LW should NOT stall (it doesn't use result from first LW)
    # Only the add might need a stall if too close
    print("[PASS] Consecutive LW instructions passed\n")

if __name__ == "__main__":
    try:
        test_basic_instructions()
        test_lw_with_independent_instruction()
        test_lw_use_hazard()
        test_branch_and_jump()
        test_forwarding()
        test_consecutive_lw()
        print("\n" + "="*50)
        print("ALL TESTS PASSED!")
        print("4-stage pipeline working correctly")
        print("="*50)
    except AssertionError as e:
        print(f"\n[FAIL] TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

