"""
Main CPU class - 4-stage pipelined processor (ID, EX, MEM, WB)
Instruction fetch is merged with decode stage
"""

from .isa import *
from .alu import ALU
from .hazard import ForwardingUnit, HazardDetectionUnit
from .disassembler import Disassembler
from .pipeline_regs import ID_EX, EX_MEM, MEM_WB


class CPU:
    """4-stage pipelined 16-bit CPU (ID, EX, MEM, WB)"""
    
    def __init__(self):
        # Program counter
        self.pc = 0
        
        # Register file (8 registers, 16-bit each)
        self.regs = [0] * 8
        
        # Memory
        self.instr_mem = [0] * 256  # 256 instructions
        self.data_mem = [0] * 256   # 256 words of data memory
        self.program_size = 0  # number of loaded instructions (<= 256)
        
        # Pipeline registers (no IF_ID, fetch merged with decode)
        self.id_ex = ID_EX()
        self.ex_mem = EX_MEM()
        self.mem_wb = MEM_WB()
        
        # Cycle counter
        self.cycle = 0
        
        # Execution state
        self.running = False
        self.halted = False  # Flag to track if HALT instruction has been encountered
        self.breakpoints = set()
        
        # Hazard signals (for display)
        self.hazard_info = {
            'stall': False,
            'flush_idex': False,
            'forward_a': "00",
            'forward_b': "00",
            'store_fwd': False,
            'pc_src': False,
            'pc_src_next': False  # pc_src for next cycle (from EX stage)
        }
        
        # Stage info for display
        self.stage_info = {
            'id': {},
            'ex': {},
            'mem': {},
            'wb': {}
        }
    
    def reset(self):
        """Reset CPU state"""
        self.pc = 0
        self.regs = [0] * 8
        self.data_mem = [0] * 256
        self.instr_mem = [0] * 256  # Clear instruction memory
        self.program_size = 0
        self.id_ex.reset()
        self.ex_mem.reset()
        self.mem_wb.reset()
        self.cycle = 0
        self.running = False
        self.halted = False
        self.hazard_info = {
            'stall': False,
            'flush_idex': False,
            'forward_a': "00",
            'forward_b': "00",
            'store_fwd': False,
            'pc_src': False,
            'pc_src_next': False  # pc_src for next cycle (from EX stage)
        }
    
    def load_program(self, instructions):
        """Load program into instruction memory"""
        # Filter out None values (blank lines, errors) - assembler preserves line mapping
        valid_instructions = [instr for instr in instructions if instr is not None]
        self.instr_mem = [0] * 256
        self.program_size = min(len(valid_instructions), 256)
        for i in range(self.program_size):
            self.instr_mem[i] = valid_instructions[i] & 0xFFFF
    
    def step(self):
        """Execute one clock cycle"""
        # Check if HALT is in any pipeline stage - if so, stop fetching
        # Check pipeline registers for HALT instruction
        if not self.halted:
            # Check ID/EX, EX/MEM, MEM/WB pipeline registers
            for pipeline_reg in [self.id_ex, self.ex_mem, self.mem_wb]:
                instr = pipeline_reg.instr
                if instr != 0:
                    opcode = (instr >> 12) & 0xF
                    if opcode == OPCODE_HALT:
                        self.halted = True
                        self.running = False
                        break
        
        # Execute stages in reverse order (WB -> ID) to simulate parallel execution
        self._wb_stage()
        self._mem_stage()
        self._ex_stage()
        self._id_stage()  # ID stage now includes fetch
        
        # After stages execute, check if HALT was just fetched in ID stage
        if not self.halted and self.stage_info.get('id', {}).get('instr', 0) != 0:
            instr = self.stage_info['id']['instr']
            opcode = (instr >> 12) & 0xF
            if opcode == OPCODE_HALT:
                self.halted = True
                self.running = False
        
        # Update cycle counter
        self.cycle += 1
        
        # Move pc_src_next to pc_src for next cycle
        self.hazard_info['pc_src'] = self.hazard_info['pc_src_next']
        self.hazard_info['pc_src_next'] = False
        
        # Keep r0 as 0
        self.regs[0] = 0
    
    def _id_stage(self):
        """ID: Instruction Fetch and Decode (combined stage)"""
        # If HALT has been encountered, don't fetch new instructions
        # Insert NOPs to allow pipeline to drain
        if self.halted:
            self.id_ex.write(
                0,  # PC
                0,  # Instruction (NOP)
                0,  # read_data1
                0,  # read_data2
                0,  # imm
                0,  # rs
                0,  # rt
                0,  # dest_reg
                0,  # ctrl (all zeros = NOP)
                0   # alu_ctrl
            )
            self.hazard_info['stall'] = False
            self.hazard_info['flush_idex'] = False
            self.stage_info['id'] = {
                'pc': 0,
                'instr': 0,
                'instr_hex': '0000',
                'opcode': 0,
                'rs': 0,
                'rt': 0,
                'rd': 0,
                'func': 0,
                'imm6': 0,
                'ctrl': '00000000',
                'read_data1': 0,
                'read_data2': 0,
                'asm': 'nop (halted)'
            }
            return
        
        # Check for load-use hazard
        # We need to check if next instruction (to be fetched) uses result from current LW in EX
        # Peek at next instruction to check its source registers
        next_pc = self.pc
        next_instr = self.instr_mem[next_pc] if 0 <= next_pc < 256 else 0
        next_rs = (next_instr >> 9) & 0x7
        next_rt = (next_instr >> 6) & 0x7
        
        id_ex_memread = (self.id_ex.ctrl >> CTRL_MEMREAD) & 1
        
        # Detect hazard: stall if next instruction needs result from current LW
        pc_write, id_write, id_ex_flush = HazardDetectionUnit.detect(
            id_ex_memread, self.id_ex.dest_reg, next_rs, next_rt
        )
        
        # Check for control hazard (branch/jump taken in EX stage this cycle)
        pc_src_this_cycle = self.hazard_info.get('pc_src_next', False)
        
        # If stall or flush, insert bubble into ID/EX
        if not id_write or pc_src_this_cycle:
            self.id_ex.write(
                0,  # PC
                0,  # Instruction (NOP)
                0,  # read_data1
                0,  # read_data2
                0,  # imm
                0,  # rs
                0,  # rt
                0,  # dest_reg
                0,  # ctrl (all zeros = NOP)
                0   # alu_ctrl
            )
            
            # Update hazard flags
            self.hazard_info['stall'] = not pc_write
            self.hazard_info['flush_idex'] = id_ex_flush or pc_src_this_cycle
            
            # Stage info for bubble
            self.stage_info['id'] = {
                'pc': 0,
                'instr': 0,
                'instr_hex': '0000',
                'opcode': 0,
                'rs': 0,
                'rt': 0,
                'rd': 0,
                'func': 0,
                'imm6': 0,
                'ctrl': '00000000',
                'read_data1': 0,
                'read_data2': 0,
                'asm': 'nop (bubble)'
            }
            
            # Update PC based on condition
            if pc_src_this_cycle:
                # PC was already updated by EX stage for branch/jump - don't modify
                pass
            elif not pc_write:
                # Stall: don't update PC
                pass
            else:
                # Normal increment even with bubble insertion
                self.pc += 1
            return
        
        # Normal fetch and decode path
        # Fetch instruction from current PC
        instr = next_instr
        current_pc = self.pc
        
        # Decode instruction
        opcode = (instr >> 12) & 0xF
        
        # Check if this is a HALT instruction - if so, mark as halted
        if opcode == OPCODE_HALT:
            self.halted = True
            self.running = False
        
        rs = (instr >> 9) & 0x7
        rt = (instr >> 6) & 0x7
        rd = (instr >> 3) & 0x7
        func = instr & 0x7
        imm6 = instr & 0x3F
        imm12 = instr & 0xFFF  # For J/JAL
        
        # Control signals
        ctrl = get_control_signals(opcode)
        
        # ALU control
        if opcode == OPCODE_R_TYPE:
            alu_ctrl = func
        elif opcode == OPCODE_BEQ or opcode == OPCODE_BNE:
            alu_ctrl = FUNC_SUB  # For comparison (set Zero flag)
        else:
            alu_ctrl = FUNC_ADD  # For ADDI, LW, SW
        
        # Read registers with bypass
        read_data1 = self._read_register_with_bypass(rs)
        read_data2 = self._read_register_with_bypass(rt)
        
        # Immediate extension:
        # - J/JAL: 12-bit signed (PC-relative)
        # - BEQ/BNE: 6-bit signed (branch offset, -32 to +31)
        # - ADDI/LW/SW: 6-bit signed extended (-32 to +31)
        if opcode == OPCODE_J or opcode == OPCODE_JAL:
            # Sign extend 12-bit immediate for PC-relative addressing
            if imm12 & 0x800:  # bit 11 is sign bit
                imm_extended = imm12 | 0xF000  # Sign extend to 16-bit
            else:
                imm_extended = imm12
        elif opcode == OPCODE_BEQ or opcode == OPCODE_BNE:
            # Branch offset: 6-bit signed (-32 to +31)
            imm_extended = sign_extend_6(imm6)
        else:
            # ADDI, LW, SW: 6-bit signed extended (-32 to +31)
            imm_extended = sign_extend_6(imm6)
        
        # Destination register
        reg_dst = (ctrl >> CTRL_REGDST) & 1
        jump = (ctrl >> CTRL_JUMP) & 1
        reg_write = (ctrl >> CTRL_REGWRITE) & 1
        
        # JAL: force destination to r7
        is_jal = jump and reg_write
        if is_jal:
            dest_reg = 7
        elif reg_dst:
            dest_reg = rd
        else:
            dest_reg = rt
        
        # Write to ID/EX
        self.id_ex.write(
            current_pc,  # PC of this instruction
            instr,  # Instruction for display
            read_data1,
            read_data2,
            imm_extended,
            rs,
            rt,
            dest_reg,
            ctrl,
            alu_ctrl
        )
        
        # Update PC (if not branch/jump - EX stage handles those)
        if not self.hazard_info.get('pc_src_next', False):
            self.pc += 1
        
        # Update hazard flags
        self.hazard_info['stall'] = False
        self.hazard_info['flush_idex'] = False
        
        # Stage info
        self.stage_info['id'] = {
            'pc': current_pc,
            'instr': instr,
            'instr_hex': f"{instr:04X}",
            'opcode': opcode,
            'rs': rs,
            'rt': rt,
            'rd': rd,
            'func': func,
            'imm6': imm6,
            'ctrl': f"{ctrl:08b}",
            'read_data1': read_data1,
            'read_data2': read_data2,
            'asm': Disassembler.disassemble(instr) if instr != 0 else 'nop'
        }
    
    def _ex_stage(self):
        """EX: Execute"""
        # Get control signals
        ctrl = self.id_ex.ctrl
        alu_src = (ctrl >> CTRL_ALUSRC) & 1
        jump = (ctrl >> CTRL_JUMP) & 1
        bench = (ctrl >> CTRL_BENCH) & 1
        reg_write_ex = (ctrl >> CTRL_REGWRITE) & 1
        
        # Forwarding
        forward_a, forward_b = ForwardingUnit.compute(
            self.id_ex.rs,
            self.id_ex.rt,
            (self.ex_mem.ctrl >> CTRL_REGWRITE) & 1,
            self.ex_mem.dest_reg,
            (self.mem_wb.ctrl >> CTRL_REGWRITE) & 1,
            self.mem_wb.dest_reg
        )
        
        self.hazard_info['forward_a'] = forward_a
        self.hazard_info['forward_b'] = forward_b
        
        # ALU operand A (with forwarding)
        if forward_a == "10":
            alu_a = self.ex_mem.alu_result
        elif forward_a == "01":
            alu_a = self._get_wb_write_data()
        else:
            alu_a = self.id_ex.read_data1
        
        # ALU operand B (with forwarding for register, then AluSrc mux)
        if forward_b == "10":
            reg_b = self.ex_mem.alu_result
        elif forward_b == "01":
            reg_b = self._get_wb_write_data()
        else:
            reg_b = self.id_ex.read_data2
        
        # AluSrc mux
        alu_b = self.id_ex.imm if alu_src else reg_b
        
        # Execute ALU
        alu_result, zero = ALU.execute(alu_a, alu_b, self.id_ex.alu_ctrl)
        
        # Get instruction opcode
        instr = self.id_ex.instr
        opcode = (instr >> 12) & 0xF
        
        # Calculate branch and jump targets separately
        # Branch: offset is relative to next instruction (PC + 1 + imm)
        # Jump: offset is relative to current instruction (PC + imm)
        if bench:
            # Branch target: PC + 1 + imm (offset is relative to next instruction)
            branch_target = self.id_ex.pc + 1 + self.id_ex.imm
        else:
            # Jump target: PC + imm (offset is relative to current instruction)
            branch_target = self.id_ex.pc + self.id_ex.imm
        
        # JAL: ALU result = return address
        is_jal = jump and reg_write_ex
        if is_jal:
            alu_result = self.id_ex.pc + 1
        
        # Check if this is BNE instruction
        is_bne = (opcode == OPCODE_BNE)
        
        # PC control
        # BEQ: branch when zero, BNE: branch when NOT zero
        if is_bne:
            branch_taken = bench and not zero
        else:
            branch_taken = bench and zero
        pc_src = branch_taken or jump
        # Store pc_src for next cycle (used by IF and ID stages to flush pipeline)
        self.hazard_info['pc_src_next'] = pc_src
        
        # Update PC for branch/jump (done in EX stage)
        # PC update happens here in EX stage, so IF stage will fetch from new PC in next cycle
        if pc_src:
            # JR: use register value (ReadData1)
            is_jr = (opcode == OPCODE_JR)
            if is_jr:
                self.pc = alu_a & 0xFFFF
            else:
                # J/JAL/Branch: use calculated target
                self.pc = branch_target & 0xFFFF
        
        # Store data forwarding
        store_data = reg_b  # Already forwarded
        
        # Get instruction from ID/EX pipeline register
        ex_pc = self.id_ex.pc
        ex_instr = self.id_ex.instr  # Use instruction stored in ID/EX register
        
        # Write to EX/MEM
        self.ex_mem.write(
            ex_pc,
            ex_instr,  # Instruction for display
            branch_target,
            zero,
            alu_result,
            store_data,
            self.id_ex.dest_reg,
            ctrl
        )
        
        # Stage info
        self.stage_info['ex'] = {
            'pc': ex_pc,
            'instr': ex_instr,
            'instr_hex': f"{ex_instr:04X}",
            'asm': Disassembler.disassemble(ex_instr) if ex_instr != 0 else 'nop',
            'ctrl': f"{ctrl:08b}",
            'alu_a': alu_a,
            'alu_b': alu_b,
            'alu_ctrl': self.id_ex.alu_ctrl,
            'alu_result': alu_result,
            'zero': zero,
            'branch_target': branch_target,
            'pc_src': pc_src,
            'forward_a': forward_a,
            'forward_b': forward_b
        }
    
    def _mem_stage(self):
        """MEM: Memory Access"""
        ctrl = self.ex_mem.ctrl
        mem_read = (ctrl >> CTRL_MEMREAD) & 1
        mem_write = (ctrl >> CTRL_MEMWRITE) & 1
        
        mem_data = 0
        
        # Memory access
        addr = self.ex_mem.alu_result & 0xFF  # 8-bit address
        
        if mem_read:
            mem_data = self.data_mem[addr]
        
        if mem_write:
            self.data_mem[addr] = self.ex_mem.read_data2 & 0xFFFF
        
        # Get instruction from EX/MEM pipeline register
        mem_pc = self.ex_mem.pc
        mem_instr = self.ex_mem.instr  # Use instruction stored in EX/MEM register
        
        # Write to MEM/WB
        self.mem_wb.write(
            mem_pc,
            mem_instr,  # Instruction for display
            mem_data,
            self.ex_mem.alu_result,
            self.ex_mem.dest_reg,
            ctrl
        )
        
        # Stage info
        self.stage_info['mem'] = {
            'pc': mem_pc,
            'instr': mem_instr,
            'instr_hex': f"{mem_instr:04X}",
            'asm': Disassembler.disassemble(mem_instr) if mem_instr != 0 else 'nop',
            'ctrl': f"{ctrl:08b}",
            'addr': addr,
            'mem_read': mem_read,
            'mem_write': mem_write,
            'mem_data': mem_data,
            'write_data': self.ex_mem.read_data2 if mem_write else 0
        }
    
    def _wb_stage(self):
        """WB: Write Back"""
        ctrl = self.mem_wb.ctrl
        reg_write = (ctrl >> CTRL_REGWRITE) & 1
        mem_to_reg = (ctrl >> CTRL_MEMTOREG) & 1
        
        # Write back data selection
        write_data = self._get_wb_write_data()
        
        # Write to register file
        if reg_write and self.mem_wb.dest_reg != 0:
            self.regs[self.mem_wb.dest_reg] = write_data & 0xFFFF
        
        # Get instruction from MEM/WB pipeline register
        wb_pc = self.mem_wb.pc
        wb_instr = self.mem_wb.instr  # Use instruction stored in MEM/WB register
        
        # Stage info
        self.stage_info['wb'] = {
            'pc': wb_pc,
            'instr': wb_instr,
            'instr_hex': f"{wb_instr:04X}",
            'asm': Disassembler.disassemble(wb_instr) if wb_instr != 0 else 'nop',
            'ctrl': f"{ctrl:08b}",
            'dest_reg': self.mem_wb.dest_reg,
            'write_data': write_data,
            'reg_write': reg_write
        }
    
    def _get_wb_write_data(self):
        """Get write-back data (MemToReg mux)"""
        ctrl = self.mem_wb.ctrl
        mem_to_reg = (ctrl >> CTRL_MEMTOREG) & 1
        return self.mem_wb.mem_data if mem_to_reg else self.mem_wb.alu_result
    
    def _read_register_with_bypass(self, reg):
        """Read register with write-first bypass from WB stage"""
        # Check if WB is writing to this register
        ctrl = self.mem_wb.ctrl
        reg_write = (ctrl >> CTRL_REGWRITE) & 1
        
        if reg_write and self.mem_wb.dest_reg == reg and reg != 0:
            return self._get_wb_write_data()
        
        return self.regs[reg]
    
    def get_state(self):
        """Get complete CPU state for UI"""
        return {
            'cycle': self.cycle,
            'pc': self.pc,
            'program_size': self.program_size,
            'pipeline_regs': {
                'id_ex': self.id_ex.to_dict(),
                'ex_mem': self.ex_mem.to_dict(),
                'mem_wb': self.mem_wb.to_dict()
            },
            'hazards': self.hazard_info.copy(),
            'stage_info': self.stage_info.copy(),
            'regfile': [{'r': i, 'v': self.regs[i]} for i in range(8)],
            'data_mem': [{'addr': i, 'v': self.data_mem[i]} for i in range(256) if self.data_mem[i] != 0],
        }

