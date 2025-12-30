"""
Disassembler for 16-bit CPU
"""

from .isa import *


class Disassembler:
    """Disassembles machine code to assembly"""
    
    @staticmethod
    def disassemble(instr):
        """Convert 16-bit instruction to assembly string"""
        opcode = (instr >> 12) & 0xF
        rs = (instr >> 9) & 0x7
        rt = (instr >> 6) & 0x7
        rd = (instr >> 3) & 0x7
        func = instr & 0x7
        imm6 = instr & 0x3F
        
        # Sign extend imm6 for display (6-bit signed: -32 to +31, standard two's complement)
        # If bit 5 (0x20) is set, it's negative
        if imm6 & 0x20:
            imm_signed = imm6 - 64  # Convert to signed: 0x20->-32, 0x21->-31, ..., 0x3F->-1
        else:
            imm_signed = imm6  # Positive: 0x00->0, 0x01->1, ..., 0x1F->31
        
        # R-type
        if opcode == OPCODE_R_TYPE:
            if func in R_TYPE_MNEMONICS:
                mnemonic = R_TYPE_MNEMONICS[func]
                return f"{mnemonic} r{rd}, r{rs}, r{rt}"
            else:
                # If it's all zeros and not a valid R-type, it's a NOP
                if instr == 0:
                    return "nop"
                return f"unknown_func_{func}"
        
        # I-type (ADDI, LW, SW use signed immediate -32 to +31)
        elif opcode == OPCODE_ADDI:
            return f"addi r{rt}, r{rs}, {imm_signed}"
        
        elif opcode == OPCODE_LW:
            return f"lw r{rt}, {imm_signed}(r{rs})"
        
        elif opcode == OPCODE_SW:
            return f"sw r{rt}, {imm_signed}(r{rs})"
        
        # Branch uses signed offset (-32 to +31)
        elif opcode == OPCODE_BEQ:
            return f"beq r{rs}, r{rt}, {imm_signed}"
        
        elif opcode == OPCODE_BNE:
            return f"bne r{rs}, r{rt}, {imm_signed}"
        
        elif opcode == OPCODE_HALT:
            return "halt"
        
        elif opcode == OPCODE_J:
            # J uses 12-bit signed immediate (PC-relative)
            imm12 = instr & 0xFFF
            # Sign extend 12-bit
            if imm12 & 0x800:  # bit 11 is sign bit
                imm_signed = imm12 - 0x1000
            else:
                imm_signed = imm12
            return f"j {imm_signed}"
        
        elif opcode == OPCODE_JAL:
            # JAL uses 12-bit signed immediate (PC-relative)
            imm12 = instr & 0xFFF
            # Sign extend 12-bit
            if imm12 & 0x800:  # bit 11 is sign bit
                imm_signed = imm12 - 0x1000
            else:
                imm_signed = imm12
            return f"jal {imm_signed}"
        
        elif opcode == OPCODE_JR:
            return f"jr r{rs}"
        
        else:
            return f"unknown_opcode_{opcode}"
    
    @staticmethod
    def disassemble_program(instructions):
        """Disassemble list of instructions"""
        return [
            {
                'pc': i,
                'hex': f"{instr:04X}",
                'asm': Disassembler.disassemble(instr)
            }
            for i, instr in enumerate(instructions)
        ]

