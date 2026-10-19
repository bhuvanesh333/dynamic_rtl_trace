/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_reset_monitor to collect prbs_tx trans from its interface
 * Contains   :
 *   -  virtual Interface and an rst_mon_analysis_port
 *   - build_phase : Get virtual interface from config_db and initialize analysis port
 *   - run_phase   : Main task to wait for reset and collect trans
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - collect_transfer    : To wait for reset and collect 
*        - collect_from_vif  : To collect trans from prbs_reset vif and broadcast
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */

 `ifndef CLBR_RESET_MONITOR
 `define CLBR_RESET_MONITOR

class clbr_reset_monitor extends uvm_monitor;
  	`uvm_component_utils(clbr_reset_monitor)
		
  	virtual clbr_reset_interface rst_vif;  // virtual interface handle
  	clbr_reset_seq_item          h_pkt  ;  // handle for sequence item
  	uvm_analysis_port#(clbr_reset_seq_item) rst_mon_analysis_port;  // analysis port to broadcast sequence items
    
		// constructor method
		// -------------------------------------------------------------------
  	function new(string name, uvm_component parent);
    		super.new(name,parent);
  	endfunction: new
		// -------------------------------------------------------------------
    

		// build phase method
  	function void build_phase(uvm_phase phase);
    		super.build_phase(phase);
    		`uvm_info(get_type_name(),"RESET MONITOR BUILD PHASE",UVM_HIGH);
    		rst_mon_analysis_port = new("clbr_reset_mon_analysis_port",this);
  	endfunction: build_phase
		// -------------------------------------------------------------------
    

		// connect phase method
  	// -------------------------------------------------------------------
		function void connect_phase(uvm_phase phase);
    		super.connect_phase(phase);
    		`uvm_info(get_type_name(),"RESET MONITOR CONNECT PHASE", UVM_HIGH);
    		if(!uvm_config_db #(virtual clbr_reset_interface)::get(this,"","rst_intf",rst_vif)) begin
      			`uvm_error(get_type_name(),"Reset Interface not obtained")
    		end
  	endfunction: connect_phase
		// -------------------------------------------------------------------
    


		// run phase method
		// -------------------------------------------------------------------
  	task run_phase(uvm_phase phase);
    		super.run_phase(phase);
    		`uvm_info(get_type_name(),"RESET MONITOR RUN PHASE", UVM_HIGH)
    		forever begin
      			collect_transfer();
    		end
  	endtask: run_phase
		// -------------------------------------------------------------------
    


		// task to collect reset transfer 
    // -------------------------------------------------------------------
  	task collect_transfer();
		  clbr_reset_seq_item cl_pkt, h_pkt;
    	forever begin
        @(negedge rst_vif.prst_n);
        h_pkt = clbr_reset_seq_item::type_id::create("h_pkt");
				$cast(cl_pkt, h_pkt);
        h_pkt.prst_n = rst_vif.mr_cb.prst_n;
        rst_mon_analysis_port.write(cl_pkt);
    	end
  	endtask: collect_transfer
		// -------------------------------------------------------------------

endclass: clbr_reset_monitor
`endif //CLBR_RESET_MONITOR


  
   
 











