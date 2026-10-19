/* -------------------------------------------------------------------
 * File       : test_csr_mid_reset.sv
 * Author     : Team A
 * Description: UVM test class for mid-reset protocol verification
 * Contains   : - test_csr_mid_reset class definition
 *              - constructor method
 *              - configure_phase:
 *                - write to registers before reset
 *                - read back and predict expected values before reset
 *                - phase jumping to reset_phase
 *                - write to registers after reset
 *                - read back and predict expected values after reset
 * ------------------------------------------------------------------- */
 
`ifndef TEST_CSR_MID_RESET
`define TEST_CSR_MID_RESET

class test_csr_mid_reset extends clbr_base_test;
`uvm_component_utils(test_csr_mid_reset)


// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_mid_reset new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
   seq_apb_basic_rw apb_seq;
   clbr_reset_seq  h_rst_seq;
   apb_seq = seq_apb_basic_rw::type_id::create("apb_seq");
   h_rst_seq = clbr_reset_seq :: type_id ::create(h_rst_seq);
   super.configure_phase(phase);
     `uvm_info(get_type_name(), "inside test_csr_mid_reset main phase",UVM_HIGH)
     phase.raise_objection(this);
      fork
        apb_seq.start(null);   
        #10;
        h_rst_seq.start(h_env.h_rst_agent.h_rst_seqr);
      join
     phase.drop_objection(this);
  endtask:configure_phase
endclass:test_csr_mid_reset


`endif // TEST_CSR_MID_RESET
