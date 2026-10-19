/* -------------------------------------------------------------------
 * File       : test_csr_random_read_write.sv
 * Author     : Team A
 * Description: UVM test class for random read/write operations on registers
 * Contains   : - test_csr_random_read_write class definition
 *              - constructor method
 *              - configure_phase:
 *                - perform random read/write operations on registers
 *                - log the operations and results
 * ------------------------------------------------------------------- */
 
`ifndef TEST_CSR_RANDOM_READ_WRITE
`define TEST_CSR_RANDOM_READ_WRITE



class test_csr_random_read_write extends clbr_base_test;
`uvm_component_utils(test_csr_random_read_write)


// * NEW METHOD
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside test_csr_random_read_write new method",UVM_HIGH)
  endfunction: new

 task configure_phase(uvm_phase phase);
 seq_apb_random apb_seq;
 
 super.configure_phase(phase);
   apb_seq = seq_apb_random::type_id::create("apb_seq");
   `uvm_info(get_type_name(), "inside test_csr_random_read_write main phase",UVM_HIGH)
   phase.raise_objection(this);
   apb_seq.rd_cnt = 10; // Set the number of read transactions
   apb_seq.start(null);
   phase.drop_objection(this);
endtask:configure_phase
endclass:test_csr_random_read_write


`endif // TEST_CSR_RANDOM_READ_WRITE
