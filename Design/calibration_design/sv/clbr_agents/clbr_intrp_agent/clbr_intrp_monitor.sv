/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: interrupt monitor to collect interrupt trans from its interface
 * Contains   :
 *   - interrupt virtual Interface and an intrp_mon_analysis_port
 *   - build_phase : Get virtual interface from config_db and initialize analysis port
 *   - run_phase   : Main task to wait for reset and collect trans
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - collect_transfer    : To wait for reset and collect 
 *       - collect_from_vif  : To collect trans from intrp vif and broadcast
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */

`ifndef CLBR_INTRP_MONITOR
`define CLBR_INTRP_MONITOR

class clbr_intrp_monitor extends uvm_monitor;
	`uvm_component_utils(clbr_intrp_monitor)
	 
	uvm_analysis_port#(clbr_intrp_seq_item) intrp_mon_analysis_port;  // * Analysis port to send transactions to scoreboard, coverage, etc.
  virtual  clbr_interrupt_interface       intrp_vif;                // * Virtual interface to connect to the DUT's interrupt interface

	// * Constructor method  
	// -------------------------------------------------------------------
	function new(string name="",uvm_component parent);
		super.new(name,parent);
	endfunction:new
	// -------------------------------------------------------------------
  

	// Build phase 
	// -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
	  super.build_phase(phase);
	  intrp_mon_analysis_port=new("intrp_mon_analysis_port",this); 

	  if(!uvm_config_db#(virtual clbr_interrupt_interface)::get(this,"","intr_intf",intrp_vif))begin
	  	`uvm_fatal(get_type_name(),"INTRP VIF IS NOT OBTAINED IN INTRP MON")
	  end
  endfunction:build_phase
  // -------------------------------------------------------------------
  

	// * run phase
  // -------------------------------------------------------------------
	task run_phase(uvm_phase phase);
  	super.run_phase(phase);
  	forever begin
  		wait_for_reset_done();
  		collect_transfer();
  	end
  endtask:run_phase
	// -------------------------------------------------------------------
  

	// * Task to wait for reset to be done before starting to collect transactions
  // -------------------------------------------------------------------
	task wait_for_reset_done();
  	wait(intrp_vif.prst_n==0)
  	@(posedge intrp_vif.prst_n);
  endtask:wait_for_reset_done
	// -------------------------------------------------------------------
  

	// * Task to collect transactions from VIF
  // -------------------------------------------------------------------
	task collect_transfer();
  	fork
  		collect_from_vif();
  		wait_for_reset();
    join_any
  endtask:collect_transfer
	// -------------------------------------------------------------------
  

	// * Wait for reset
	// -------------------------------------------------------------------
  task wait_for_reset();
  	@(negedge intrp_vif.prst_n);
  endtask:wait_for_reset
	// -------------------------------------------------------------------
  


	// * collect transactions from VIF and write to analysis port
  // -------------------------------------------------------------------
	task collect_from_vif();
  	clbr_intrp_seq_item h_pkt,cl_pkt;
  	process p[5];
  	forever begin
  		fork
  			@(posedge intrp_vif.hw_non_fatal_set);
  			@(posedge intrp_vif.hw_fatal_set);
  			@(posedge intrp_vif.sw_intr_active);
  			@(posedge intrp_vif.non_fatal_intr_active);
  			@(posedge intrp_vif.fatal_intr_active);
  		join_any
  		
  		h_pkt = clbr_intrp_seq_item::type_id::create("h_pkt");
  		h_pkt.hw_non_fatal_set      = intrp_vif.mr_cb.hw_non_fatal_set;
  		h_pkt.hw_fatal_set          = intrp_vif.mr_cb.hw_fatal_set;
  		h_pkt.sw_intr_active        = intrp_vif.mr_cb.sw_intr_active;
  		h_pkt.non_fatal_intr_active = intrp_vif.mr_cb.non_fatal_intr_active;
  		h_pkt.fatal_intr_active     = intrp_vif.mr_cb.fatal_intr_active;
  		$cast(cl_pkt,h_pkt.clone());
      intrp_mon_analysis_port.write(cl_pkt);
  	  @(posedge intrp_vif.pclk);
		end
  endtask:collect_from_vif
	// -------------------------------------------------------------------

endclass:clbr_intrp_monitor

`endif // CLBR_INTRP_MONITOR

 

