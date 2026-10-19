/* -------------------------------------------------------------------
 * File       : test_csr_toggle.sv
 * Author     : Team A
 * Description: UVM test class for register toggle behavior verification
 * Contains   : - test_csr_toggle class definition
 *              - constructor method
 *              - configure_phase:
 *                - write to registers with toggling values
 *                - read back and predict expected values
 *                - mirror read values for checking
 * ------------------------------------------------------------------- */

`ifndef TEST_CSR_TOGGLE
`define TEST_CSR_TOGGLE
class test_csr_toggle extends clbr_base_test;
`uvm_component_utils(test_csr_toggle)


// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_toggle new method",UVM_HIGH)
  endfunction: new

  task configure_phase(uvm_phase phase);
   seq_apb_toggle apb_seq;
   apb_seq = seq_apb_toggle::type_id::create("apb_seq");

   super.configure_phase(phase);
  `uvm_info(get_type_name(), "inside test_csr_toggle main phase",UVM_HIGH)
   phase.raise_objection(this);
   apb_seq.start(null);
   phase.drop_objection(this);
  endtask:configure_phase
endclass:test_csr_toggle
`endif // TEST_CSR_TOGGLE

