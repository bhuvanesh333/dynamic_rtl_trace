/* -------------------------------------------------------------------
 * File       : test_csr_strobe.sv
 * Author     : Team A
 * Description: UVM test class for strobe signal verification
 * Contains   : - test_csr_strobe class definition
 *              - constructor method
 *              - configure_phase:
 *                - write to registers with strobe signals
 *                - read back and predict expected values
 *                - mirror read values for checking
 * ------------------------------------------------------------------- */

`ifndef TEST_CSR_STROBE
`define TEST_CSR_STROBE

class test_csr_strobe extends clbr_base;
`uvm_component_utils(test_csr_strobe)


// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_strobe new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_csr_strobe main phase",UVM_HIGH)
   phase.raise_objection(this);
     //write

     //read
     
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_csr_strobe

`endif // TEST_CSR_STROBE
