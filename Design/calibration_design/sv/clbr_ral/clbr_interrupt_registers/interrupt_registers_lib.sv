/* 
 * File       : interrupt_registers_lib.sv
 * Description: This file serves as a central include for all the interrupt register classes.
 * It includes the definitions for both fatal and non-fatal interrupts, as well as their corresponding mask registers.
 * Note: Each of the included files defines a specific type of interrupt register, and they should be implemented according to the UVM register model.
 */
 
`include "interrupt_mask_fatal_t.sv"
`include "fatal_interrupt_t.sv"
`include "interrupt_mask_non_fatal_t.sv"
`include "non_fatal_interrupt_t.sv"
`include "interrupt_mask_sw_t.sv"
`include "sw_interrupt_t.sv"
