/* -------------------------------------------------------------------
 * File       : clbr_reset_agent.sv
 * Author     : Team A
 * Description: UVM agent class for reset protocol verification
 * Contains   : - clbr_reset_agent class definition
		            - Build and connect phase implementations	
								- reset driver and monitor instantiation based on agent type
								- Sequencer to driver connection 
 * ------------------------------------------------------------------- */

`ifndef CLBR_UDP_AGENT
`define CLBR_UDP_AGENT

class clbr_udp_agent extends uvm_agent;
	`uvm_component_utils(clbr_udp_agent);

   uvm_active_passive_enum agent_type;     // Active or passive agent
	 clbr_udp_monitor        h_udp_monitor;  // handle for the monitor component
  

  // constructor method
  // -------------------------------------------------------------------
  function new(string name,uvm_component parent);
    super.new(name,parent);
     `uvm_info(get_type_name(),"inside new method in clbr_udp_agent",UVM_HIGH);
  endfunction:new
  // -------------------------------------------------------------------
  

  // build phase method
  // -------------------------------------------------------------------
  function void build_phase(uvm_phase phase);
    	super.build_phase(phase);
   	`uvm_info(get_type_name(),"inside build method in clbr_udp_agent",UVM_HIGH);
  	h_udp_monitor = clbr_udp_monitor::type_id::create("h_udp_monitor", this);
  endfunction:build_phase
  // -------------------------------------------------------------------
  

  // connect phase method
  // -------------------------------------------------------------------
  function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
   `uvm_info(get_type_name(),"inside connect method in clbr_udp_agent",UVM_HIGH);
  endfunction:connect_phase
  // -------------------------------------------------------------------

  endclass:clbr_udp_agent
  `endif //CLBR_UDP_AGENT
