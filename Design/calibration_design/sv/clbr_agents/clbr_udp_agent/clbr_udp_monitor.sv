/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_udp_monitor to collect udp trans from its interface
 * Contains   :
 *   - clbr_udp virtual Interface and an clbr_udp_mon_analysis_port
 *   - build_phase : Get virtual interface from config_db and initialize analysis port
 *   - run_phase   : Main task to wait for reset and collect trans
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - collect_transfer    : To wait for reset and collect 
 *       - collect_from_vif  : To collect trans from clbr_udp vif and broadcast
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */
`ifndef CLBR_UDP_MONITOR
`define CLBR_UDP_MONITOR

class clbr_udp_monitor extends uvm_monitor;
	`uvm_component_utils(clbr_udp_monitor)
  

	uvm_analysis_port#(clbr_udp_seq_item) udp_mon_analysis_port;  // Analysis port to broadcast sequence items
  virtual clbr_udp_interface            udp_vif; 							  // Virtual interface handle
  
	// constructor method
	// -------------------------------------------------------------------
	function new(string name="",uvm_component parent);
		super.new(name,parent);
		`uvm_info(get_type_name(),"inside new method in clbr_udp_monitor",UVM_HIGH);
	endfunction:new
	// -------------------------------------------------------------------
  


	// build phase method
  // -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
	super.build_phase(phase);
	udp_mon_analysis_port=new("udp_mon_analysis_port",this); 
	if(!uvm_config_db#(virtual clbr_udp_interface)::get(this,"","udp_intf",udp_vif))
		`uvm_fatal(get_type_name(),"udp vif is not get in udp monitor")
endfunction:build_phase
// -------------------------------------------------------------------

// connect phase method
// -------------------------------------------------------------------
function void connect_phase(uvm_phase phase);
	super.connect_phase(phase);
endfunction:connect_phase
// -------------------------------------------------------------------


// run phase method
// -------------------------------------------------------------------
task run_phase(uvm_phase phase);
	super.run_phase(phase);
	forever begin
		wait_for_reset_done();
		collect_transfer();
	end
endtask:run_phase
// -------------------------------------------------------------------


// 	wait for reset to be deasserted
// -------------------------------------------------------------------
task wait_for_reset_done();
	wait(udp_vif.prst_n==0)
	@(posedge udp_vif.prst_n);
endtask:wait_for_reset_done
// -------------------------------------------------------------------


// collect transfers from the vif
// -------------------------------------------------------------------
task collect_transfer();
	fork
		collect_from_vif();
		wait_for_reset();
  join_any
	disable fork;
endtask:collect_transfer
// -------------------------------------------------------------------

// wait for reset to be asserted
task wait_for_reset();
	@(negedge udp_vif.prst_n);
endtask:wait_for_reset
// -------------------------------------------------------------------


// collect transactions from VIF and write to analysis port
// -------------------------------------------------------------------
task collect_from_vif();
	clbr_udp_seq_item h_pkt,cl_pkt;
	forever begin
		if(udp_vif.mr_cb.udp_tx_valid)begin
			h_pkt = clbr_udp_seq_item::type_id::create("h_pkt");
			h_pkt.udp_tx_valid = udp_vif.mr_cb.udp_tx_valid;
			h_pkt.udp_tx_data  = udp_vif.mr_cb.udp_tx_data;
			$cast(cl_pkt,h_pkt.clone());
			`uvm_info(get_type_name(),$sformatf("\nudp monitor : \n%s", h_pkt.sprint()), UVM_MEDIUM);
			udp_mon_analysis_port.write(cl_pkt);
    end
@(udp_vif.mr_cb);
  end
endtask:collect_from_vif
// -------------------------------------------------------------------

endclass: clbr_udp_monitor
`endif //CLBR_UDP_MONITOR


