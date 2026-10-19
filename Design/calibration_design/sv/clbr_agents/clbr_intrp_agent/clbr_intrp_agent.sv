/* -------------------------------------------------------------------
 * File       : clbr_intrp_agent.sv
 * Author     : Team A
 * Description: UVM agent class for interrupt verification
 * Contains   : - clbr_intrp_agent class definition
		            - Build and connect phase implementations	
								- Interrupt driver and monitor instantiation based on agent type
								- Sequencer to interrupt driver connection 
 * ------------------------------------------------------------------- */
`ifndef CLBR_INTRP_AGENT
`define CLBR_INTRP_AGENT

class clbr_intrp_agent extends uvm_agent;
  `uvm_component_utils(clbr_intrp_agent);

  clbr_intrp_driver                   h_intrp_driver;          // * Driver handle
  clbr_intrp_monitor                  h_intrp_monitor;         // * Monitor handle
  uvm_sequencer#(clbr_intrp_seq_item) h_intrp_seqr;            // * Sequencer handle
  uvm_active_passive_enum             agent_type;              // * Active or Passive agent type
  
	// * Constructor method for the agent
	// -------------------------------------------------------------------
  function new(string name,uvm_component parent);
  	super.new(name,parent);
  endfunction:new
  

	// * Build phase: driver, monitor and sequencer creation based on agent type
  // -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
  	super.build_phase(phase);
  	`uvm_info(get_type_name(),"Inside build method in intrp_agent",UVM_HIGH);
  	if(agent_type == UVM_ACTIVE)begin
		  h_intrp_driver =                   clbr_intrp_driver::type_id::create("h_intrp_driver", this);
		  h_intrp_seqr   = uvm_sequencer#(clbr_intrp_seq_item)::type_id::create("h_intrp_seqr",   this);
   	end
	  h_intrp_monitor = clbr_intrp_monitor::type_id::create("h_intrp_monitor", this);
  endfunction:build_phase
  // -------------------------------------------------------------------


	// * Connect phase to connect driver and sequencer ports
  // -------------------------------------------------------------------
	function void connect_phase(uvm_phase phase);
  	super.connect_phase(phase);
  	`uvm_info(get_type_name(),"inside connect method in intrp_agent",UVM_HIGH);
  	if(agent_type == UVM_ACTIVE)
		  h_intrp_driver.seq_item_port.connect(h_intrp_seqr.seq_item_export);	
  endfunction:connect_phase
	// -------------------------------------------------------------------

endclass: clbr_intrp_agent

`endif // CLBR_INTRP_AGENT

