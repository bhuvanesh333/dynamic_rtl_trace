/* -------------------------------------------------------------------
 * File       : clbr_base_test.sv
 * Author     : Team A
 * Description: Test base class for all clbr & its csr functionalities
 * Contains   : - clbr_base_test class definition
		            - constructor method
                - build_phase:
                  - create testbench config and environment instances
                  - set testbench config in uvm config db
                - connect_phase:
                  - get RAL model handle from environment
                - reset_phase:
                  - create reset sequence instance and start it on reset sequencer
                  - perform reset on RAL model
                - configure_phase:
                  - placeholder for configure phase tasks like writing to registers to set up the DUT for specific test scenarios
                - main_phase:
                  - placeholder for main test scenario execution tasks like starting specific sequences, waiting for certain conditions, etc.
 * ------------------------------------------------------------------- */


`ifndef CLBR_BASE_TEST
`define CLBR_BASE_TEST

class clbr_base_test extends uvm_test;
 `uvm_component_utils(clbr_base_test)
  
  // * global variables
  // -------------------------------------------------------------------
  clbr_tb_config   top_cfg;
  clbr_environment h_env;
  clbr_reset_seq   rst_seq; 
  // -------------------------------------------------------------------
   

  // * variables for RAL access
  // -------------------------------------------------------------------
  clbr_top_reg_block   ral_model;
  uvm_status_e         ral_status;
  uvm_reg_data_t       value;
  uvm_reg              register[$];
  // -------------------------------------------------------------------
  

  // * NEW METHOD
  // -------------------------------------------------------------------
  function new(string name="", uvm_component parent);
    super.new(name,parent);
    `uvm_info(get_type_name(),"inside clbr base test new method",UVM_HIGH)
  endfunction: new
  // -------------------------------------------------------------------


  // * BUILD PHASE
  // -------------------------------------------------------------------
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
   `uvm_info(get_type_name(),"inside clbr base test new method",UVM_HIGH)
    top_cfg = clbr_tb_config ::type_id::create("top_cfg");
    h_env   = clbr_environment::type_id::create("h_env", this);
    uvm_config_db#(clbr_tb_config)::set(this, "*", "clbr_tb_config", top_cfg);
  endfunction: build_phase
  // -------------------------------------------------------------------

  
  // * RESET PHASE 
  // -------------------------------------------------------------------
  virtual task reset_phase(uvm_phase phase);
    super.reset_phase(phase);
   `uvm_info(get_type_name(), "INSIDE clbr BASE TEST RESET PHASE",UVM_HIGH)
    rst_seq = clbr_reset_seq::type_id::create("rst_seq");
    phase.raise_objection(this);
    rst_seq.s_prst_n = 1'b0;
    rst_seq.s_reset_period = 4'h2;
    rst_seq.start(h_env.h_rst_agent.h_rst_seqr);
    ral_model.reset();
   phase.drop_objection(this);
  endtask: reset_phase
  // -------------------------------------------------------------------
  

  // * CONNECT PHASE
  // -------------------------------------------------------------------
  function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
    phase.raise_objection(this);
    ral_model = h_env.h_reg_model;
    phase.drop_objection(this);
  endfunction: connect_phase
  // -------------------------------------------------------------------


  // * CONFIGURE PHASE 
  // -------------------------------------------------------------------
  virtual task configure_phase(uvm_phase phase);
    super.configure_phase(phase);
   `uvm_info(get_type_name(), "INSIDE clbr BASE TEST CONFIGURE PHASE",UVM_HIGH)
   phase.raise_objection(this);
   phase.drop_objection(this);
  endtask: configure_phase
  // -------------------------------------------------------------------


  // * END OF ELABORATION PHASE
  // -------------------------------------------------------------------
  function void end_of_elaboration_phase(uvm_phase phase);
    super.end_of_elaboration_phase(phase);
   `uvm_info(get_type_name(),"INSIDE BASE TEST END OF ELABORATION PHASE METHOD",UVM_HIGH)
    uvm_top.print_topology();
  endfunction : end_of_elaboration_phase
  // -------------------------------------------------------------------


  // * MAIN PHASE
  // -------------------------------------------------------------------
  virtual task main_phase(uvm_phase phase);
    super.main_phase(phase);
   `uvm_info(get_type_name(), "INSIDE clbr BASE TEST MAIN PHASE",UVM_HIGH)
   phase.raise_objection(this);
   phase.drop_objection(this);
  endtask: main_phase
  // -------------------------------------------------------------------

  // * set specific sequence
  // -------------------------------------------------------------------
  virtual task set_specific_sequence();
  endtask: set_specific_sequence
  // -------------------------------------------------------------------
  
  // * wait for random delay
  // -------------------------------------------------------------------
  virtual task wait_for_random_dly_ns(int unsigned dly_ns);
    `uvm_info(get_type_name(), $sformatf("WAITING FOR RANDOM DELAY OF %0d ns", dly_ns), UVM_HIGH)
    #(dly_ns);
    `uvm_info(get_type_name(), $sformatf("WAITED FOR RANDOM DELAY OF %0d ns", dly_ns), UVM_HIGH)
  endtask: wait_for_random_dly_ns
  // -------------------------------------------------------------------
endclass: clbr_base_test


`endif // CLBR_BASE_TEST
