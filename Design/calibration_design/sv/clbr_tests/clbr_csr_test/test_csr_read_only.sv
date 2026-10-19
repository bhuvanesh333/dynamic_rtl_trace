/* -------------------------------------------------------------------
 * File       : test_csr_read_only.sv
 * Author     : Team A
 * Description: UVM test class for csr read_only operations on registers
 * Contains   : - test_csr_read_only class definition
                - constructor method
                - configure_phase:
                  - write to registers with read-only behavior
                  - read back and predict expected values
                  - mirror read values for checking
 * ------------------------------------------------------------------- */

`ifndef TEST_CSR_READ_ONLY
`define TEST_CSR_READ_ONLY

class test_csr_read_only extends clbr_base_test;
`uvm_component_utils(test_csr_read_only)


// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_read_only new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 seq_apb_read_only h_seq;
 h_seq=seq_apb_read_only::type_id::create("h_seq");
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_csr_read_only main phase",UVM_HIGH)
   phase.raise_objection(this);
    h_seq.start(null);
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_csr_read_only


`endif // TEST_CSR_READ_ONLY
