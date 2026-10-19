/* -------------------------------------------------------------------
 * File       : test_csr_read_one_clear.sv
 * Author     : Team A
 * Description: UVM test class for csr read_one_clear operations on registers
 * Contains   : - test_csr_read_one_clear class definition
 *              - constructor method
 *              - configure_phase:
 *                - read from registers with write-one-clear behavior
 *                - predict expected values
 *                - mirror read values for checking
 * ------------------------------------------------------------------- */
 
`ifndef TEST_CSR_READ_ONE_CLEAR
`define TEST_CSR_READ_ONE_CLEAR

class test_csr_read_one_clear extends clbr_base_test;
`uvm_component_utils(test_csr_read_one_clear)

// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_read_one_clear new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
   seq_apb_w1c w1c_seq;
   w1c_seq = seq_apb_w1c::type_id::create("w1c_seq");
   w1c_seq.r1c = 1'b1;

   super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_csr_read_one_clear main phase",UVM_HIGH)
   phase.raise_objection(this);
    w1c_seq.start(null);
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_csr_read_one_clear

`endif // TEST_CSR_READ_ONE_CLEAR
