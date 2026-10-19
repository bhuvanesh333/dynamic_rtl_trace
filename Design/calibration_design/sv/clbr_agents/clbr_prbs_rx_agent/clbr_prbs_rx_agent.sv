/* -------------------------------------------------------------------
 * File       : clbr_prbs_rx_agent.sv
 * Author     : Team A
 * Description: UVM agent class for prbs_rx protocol verification
 * Contains   : - clbr_prbs_rx_agent class definition
		            - Build and connect phase implementations	
								- prbs_rx driver and monitor instantiation based on agent type
								- Sequencer to driver connection 
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_RX_AGENT
`define CLBR_PRBS_RX_AGENT
class clbr_prbs_rx_agent extends uvm_agent;
  `uvm_component_utils(clbr_prbs_rx_agent);
  
  clbr_prbs_rx_driver                   h_prbs_rx_driver;    // * Driver instance for active agent
  clbr_prbs_rx_monitor                  h_prbs_rx_monitor;   // * Monitor instance for both active and passive agents
  uvm_sequencer#(clbr_prbs_rx_seq_item) h_prbs_rx_seqr;      // * Sequencer instance for active agent
  uvm_active_passive_enum               agent_type;          // * Agent type: active or passive
  
	// * constructor method for the agent
	// -------------------------------------------------------------------
  function new(string name,uvm_component parent);
  	super.new(name,parent);
  endfunction:new
	// -------------------------------------------------------------------
  

	
	// * Build phase to create driver, monitor, and sequencer based on agent type
  // -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
  	super.build_phase(phase);
  	`uvm_info(get_type_name(),"Inside build method in prbs_agent",UVM_HIGH);
  	if(agent_type == UVM_ACTIVE)begin
		  h_prbs_rx_driver =                   clbr_prbs_rx_driver::type_id::create("h_prbs_rx_driver", this);
		  h_prbs_rx_seqr   = uvm_sequencer#(clbr_prbs_rx_seq_item)::type_id::create("h_prbs_rx_seqr", this);
   	end
	    h_prbs_rx_monitor = clbr_prbs_rx_monitor::type_id::create("h_prbs_rx_monitor", this);
  endfunction:build_phase
	// -------------------------------------------------------------------
  

	// * Connect phase to connect driver to sequencer if agent is active
  // -------------------------------------------------------------------
	function void connect_phase(uvm_phase phase);
  	super.connect_phase(phase);
  	`uvm_info(get_type_name(),"inside connect method in prbs_agent",UVM_HIGH);
  	if(agent_type == UVM_ACTIVE)
		  h_prbs_rx_driver.seq_item_port.connect(h_prbs_rx_seqr.seq_item_export);	
  endfunction:connect_phase
	// -------------------------------------------------------------------

endclass: clbr_prbs_rx_agent

`endif //CLBR_PRBS_RX_AGENT

