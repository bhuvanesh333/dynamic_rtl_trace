/* -------------------------------------------------------------------
 * File       : test_csr_single_write_full_read.sv
 * Author     : Team A
 * Description: UVM test class for single write and full read operations
 * Contains   : - test_csr_single_write_full_read class definition
 *              - constructor method
 *              - configure_phase:
 *                - perform a single write to a register
 *                - read back all registers to verify the write operation
 * ------------------------------------------------------------------- */
 

`ifndef TEST_CSR_SINGLE_WRITE_FULL_READ
`define TEST_CSR_SINGLE_WRITE_FULL_READ

class test_csr_single_write_full_read extends clbr_base_test;
`uvm_component_utils(test_csr_single_write_full_read)


// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_single_write_full_read new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 seq_apb_basic_rw h_seq;
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside  single_write_full_read_tes main phase",UVM_HIGH)
   h_seq=seq_apb_basic_rw::type_id::create("h_seq");
   phase.raise_objection(this);
   h_seq.start(null);
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_csr_single_write_full_read
`endif // TEST_CSR_SINGLE_WRITE_FULL_READ
