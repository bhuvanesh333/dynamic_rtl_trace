/* -------------------------------------------------------------------
 * File       : test_csr_invalid_address_write.sv
 * Author     : Team A
 * Description: UVM test class for invalid address write verification
  * Contains   : - test_csr_invalid_address_write class definition
  *              - constructor method
  *              - configure_phase:
  *                - write to invalid address
  *                - check for expected error response
  * ------------------------------------------------------------------- */
  
`ifndef TEST_CSR_INVALID_ADDRESS_WRITE
`define TEST_CSR_INVALID_ADDRESS_WRITE

class test_csr_invalid_address_write extends clbr_base_test;
`uvm_component_utils(test_csr_invalid_address_write)


// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_invalid_address_write new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
   clbr_prbs_rx_disable rx_dis_seq;
   clbr_prbs_tx_disable tx_dis_seq;
   seq_apb_invalid_addr apb_seq   ;

   rx_dis_seq = clbr_prbs_rx_disable::type_id::create("rx_dis_seq");
   tx_dis_seq = clbr_prbs_tx_disable::type_id::create("tx_dis_seq");
   apb_seq    = seq_apb_invalid_addr::type_id::create("apb_seq");

   super.configure_phase(phase);
   `uvm_info(get_type_name(), "inside test_csr_invalid_address_write main phase",UVM_HIGH)
    phase.raise_objection(this);
    rx_dis_seq.start(null);
    tx_dis_seq.start(null);
    apb_seq.start(null);
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_csr_invalid_address_write

`endif // TEST_CSR_INVALID_ADDRESS_WRITE