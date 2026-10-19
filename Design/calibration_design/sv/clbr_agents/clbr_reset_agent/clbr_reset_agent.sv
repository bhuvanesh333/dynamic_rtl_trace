/* -------------------------------------------------------------------
 * File       : clbr_reset_agent.sv
 * Author     : Team A
 * Description: UVM agent class for reset protocol verification
 * Contains   : - clbr_reset_agent class definition
		            - Build and connect phase implementations	
								- reset driver and monitor instantiation based on agent type
								- Sequencer to driver connection 
 * ------------------------------------------------------------------- */

`ifndef CLBR_RESET_AGENT
`define CLBR_RESET_AGENT
class clbr_reset_agent extends uvm_agent;
	`uvm_component_utils(clbr_reset_agent)

	virtual clbr_reset_interface rst_vif;           // virtual interface handle
	clbr_reset_driver            h_rst_driver;      // handle for reset driver
	clbr_reset_monitor           h_rst_monitor;     // handle for reset monitor
	uvm_active_passive_enum      agent_type;        // active or passive agent type
	uvm_sequencer#(clbr_reset_seq_item) h_rst_seqr; // handle for reset sequencer
  
	// constructor method
	// -------------------------------------------------------------------
	function new(string name, uvm_component parent);
		super.new(name, parent);
	endfunction: new
	// -------------------------------------------------------------------
  
	// build phase method
	// -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
		super.build_phase(phase);
		h_rst_monitor = clbr_reset_monitor::type_id::create("h_rst_monitor", this);
		if(agent_type == UVM_ACTIVE) begin
			h_rst_driver = clbr_reset_driver::type_id::create("h_rst_driver", this);
			h_rst_seqr = uvm_sequencer#(clbr_reset_seq_item) ::type_id::create("h_rst_seqr", this);
		end
		if(!uvm_config_db#(virtual clbr_reset_interface)::get(this, "", "rst_intf", rst_vif)) 
			`uvm_fatal(get_type_name(), "Interface not obtained")
	endfunction: build_phase
	// -------------------------------------------------------------------
  

	// connect phase method
	// -------------------------------------------------------------------
	function void connect_phase(uvm_phase phase);
		super.connect_phase(phase);
		if(agent_type == UVM_ACTIVE) begin
			h_rst_driver.seq_item_port.connect(h_rst_seqr.seq_item_export);
		end			
	endfunction: connect_phase
	// -------------------------------------------------------------------

endclass: clbr_reset_agent

`endif //CLBR_RESET_AGENT

