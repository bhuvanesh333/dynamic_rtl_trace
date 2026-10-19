/* -------------------------------------------------------------------
 * File       : test_sanity_write_read.sv
 * Author     : Team A
 * Description: UVM test class for sanity check of write and read operations
 * Contains   : - test_sanity_write_read class definition
 *              - constructor method
 *              - configure_phase:
 *                - write to multiple registers with test values
 *                - read back values for verification
 * ------------------------------------------------------------------- */
 

`ifndef TEST_SANITY_WRITE_READ
`define TEST_SANITY_WRITE_READ

class test_sanity_write_read extends clbr_base_test;
`uvm_component_utils(test_sanity_write_read)

// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside write_read_test new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 clbr_apb_base_seq h_seq;
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside write_read_test main phase",UVM_HIGH)
   h_seq=clbr_apb_base_seq::type_id::create("h_seq");
   phase.raise_objection(this);
     h_seq.start(null); 
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_sanity_write_read


`endif // TEST_SANITY_WRITE_READ
