/* -------------------------------------------------------------------
 * File       : clbr_apb_agent.sv
 * Author     : Team A
 * Description: UVM agent class for APB protocol verification
 * Contains   : - clbr_apb_agent class definition
		            - Build and connect phase implementations	
								- APB driver and monitor instantiation based on agent type
								- Sequencer to driver connection 
 * ------------------------------------------------------------------- */


`ifndef CLBR_APB_AGENT
`define CLBR_APB_AGENT
class clbr_apb_agent extends uvm_agent;
  `uvm_component_utils(clbr_apb_agent);

  clbr_apb_driver                   h_apb_driver ;         // * Driver handle   : Only   instantiated if agent is active
  clbr_apb_monitor                  h_apb_monitor;         // * Monitor handle  : Always instantiated
  uvm_sequencer#(clbr_apb_seq_item) h_apb_seqr   ;         // * Sequencer handle: Only   instantiated if agent is active
  uvm_active_passive_enum           agent_type   ;         // * Agent type      : active or passive


	/* ------------------------Constructor  method------------------------ */
  function new(string name,uvm_component parent);
  	super.new(name,parent);
  endfunction:new
	/* ------------------------------------------------------------------- */
  


	// -------------------------- Build Phase ----------------------------
	// - Instantiate driver, monitor, and sequencer based on agent type
	// -------------------------------------------------------------------
  function void build_phase(uvm_phase phase);
  	super.build_phase(phase);
   `uvm_info(get_type_name(),"Inside build method in apb_agent",UVM_HIGH);
  	if(agent_type == UVM_ACTIVE)begin
		  h_apb_driver =                   clbr_apb_driver::type_id::create("h_apb_driver",  this);
		  h_apb_seqr   = uvm_sequencer#(clbr_apb_seq_item)::type_id::create("h_apb_seqr",    this);
   	end
	  h_apb_monitor  =                  clbr_apb_monitor::type_id::create("h_apb_monitor", this);
  endfunction:build_phase
	// -------------------------------------------------------------------


  // ------------------------connect Phase------------------------------
	// - Connect the driver to the sequencer based on the agent type
  // -------------------------------------------------------------------
	function void connect_phase(uvm_phase phase);
  	super.connect_phase(phase);
   `uvm_info(get_type_name(),"inside connect method in apb_agent",UVM_HIGH);
  	if(agent_type == UVM_ACTIVE)begin
		  h_apb_driver.seq_item_port.connect(h_apb_seqr.seq_item_export);	
    end
  endfunction:connect_phase
	// -------------------------------------------------------------------

endclass: clbr_apb_agent

`endif //CLBR_APB_AGENT


