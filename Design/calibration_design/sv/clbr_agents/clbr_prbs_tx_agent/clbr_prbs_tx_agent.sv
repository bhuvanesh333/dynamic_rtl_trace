/* -------------------------------------------------------------------
 * File       : clbr_prbs_tx_agent.sv
 * Author     : Team A
 * Description: UVM agent class for prbs_tx protocol verification
 * Contains   : - clbr_prbs_tx_agent class definition
		            - Build and connect phase implementations	
								- prbs_tx driver and monitor instantiation based on agent type
								- Sequencer to driver connection 
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_TX_AGENT
`define CLBR_PRBS_TX_AGENT

class clbr_prbs_tx_agent extends uvm_agent;
  `uvm_component_utils(clbr_prbs_tx_agent);

  uvm_active_passive_enum agent_type;          // agent type active or passive
  clbr_prbs_tx_monitor    h_prbs_tx_monitor;   // handle for prbs_tx_monitor
  
  // constructor method
  // -------------------------------------------------------------------
  function new(string name,uvm_component parent);
  	super.new(name,parent);
  endfunction:new
  // -------------------------------------------------------------------

  
  // build phase method
  // -------------------------------------------------------------------
  function void build_phase(uvm_phase phase);
  	super.build_phase(phase);
  	`uvm_info(get_type_name(),"Inside build method in prbs_agent",UVM_HIGH);
	  h_prbs_tx_monitor = clbr_prbs_tx_monitor::type_id::create("h_prbs_tx_monitor", this);
  endfunction:build_phase
  // -------------------------------------------------------------------
  
  // connect phase method
  // -------------------------------------------------------------------
  function void connect_phase(uvm_phase phase);
  	super.connect_phase(phase);
  	`uvm_info(get_type_name(),"inside connect method in prbs_tx_agent",UVM_HIGH);
  endfunction:connect_phase
  // -------------------------------------------------------------------

endclass: clbr_prbs_tx_agent

`endif //CLBR_PRBS_TX_AGENT

