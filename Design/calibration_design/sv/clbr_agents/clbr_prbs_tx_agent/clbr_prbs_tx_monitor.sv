/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: prbs_tx monitor to collect prbs_tx trans from its interface
 * Contains   :
 *   - prbs_tx virtual Interface and an prbs_tx_mon_analysis_port
 *   - build_phase : Get virtual interface from config_db and initialize analysis port
 *   - run_phase   : Main task to wait for reset and collect trans
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - collect_transfer    : To wait for reset and collect 
 *       - collect_from_vif  : To collect trans from prbs_tx vif and broadcast
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */
`ifndef CLBR_PRBS_TX_MONITOR
`define CLBR_PRBS_TX_MONITOR

class clbr_prbs_tx_monitor extends uvm_monitor;
	`uvm_component_utils(clbr_prbs_tx_monitor)
 
	uvm_analysis_port#(clbr_prbs_tx_seq_item) prbs_tx_mon_analysis_port;  // ANALYSIS PORT TO BROAD CAST SEQ ITEMS
  virtual clbr_prbs_tx_interface            prbs_tx_vif;                // VIRTUAL INTERFACE HANDLE 
  
  // constructor method
  // -------------------------------------------------------------------
	function new(string name="",uvm_component parent);
		super.new(name,parent);
	endfunction:new
  // -------------------------------------------------------------------
  

  // build phase method
  // -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
	  super.build_phase(phase);
	  prbs_tx_mon_analysis_port=new("prbs_tx_mon_analysis_port",this); 
	  if(!uvm_config_db#(virtual clbr_prbs_tx_interface)::get(this,"","prbs_tx_intf",prbs_tx_vif))
	  	`uvm_fatal(get_type_name(),"prbs vif is not get in prbs monitor")
  endfunction:build_phase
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


  // task to wait for reset to be done
  // -------------------------------------------------------------------
  task wait_for_reset_done();
  	wait(prbs_tx_vif.prst_n==0)
	  @(posedge prbs_tx_vif.prst_n);
  endtask:wait_for_reset_done
  // -------------------------------------------------------------------
  

  // collect transfer method
  // -------------------------------------------------------------------
  task collect_transfer();
  	fork
	  	collect_from_vif();
	  	wait_for_reset();
    join_any
		disable fork;
  endtask:collect_transfer
  // -------------------------------------------------------------------
  

  // task for wait for reset to be asserted 
  // -------------------------------------------------------------------
  task wait_for_reset();
  	@(negedge prbs_tx_vif.prst_n);
  endtask:wait_for_reset
  // -------------------------------------------------------------------
  

  // task to collect data from virtual interface and write to analysis port
  // -------------------------------------------------------------------
  task collect_from_vif();
    clbr_prbs_tx_seq_item h_pkt, cl_pkt;
    forever begin
      @(posedge prbs_tx_vif.pclk);
      if(prbs_tx_vif.mr_cb.prbs_tx_valid) begin
        h_pkt = clbr_prbs_tx_seq_item::type_id::create("h_pkt");
        h_pkt.prbs_tx_valid = prbs_tx_vif.mr_cb.prbs_tx_valid;
        h_pkt.prbs_tx_data  = prbs_tx_vif.mr_cb.prbs_tx_data;
       `uvm_info(get_type_name(),$sformatf("\nprbs tx monitor : \n%s", h_pkt.sprint()), UVM_MEDIUM);
       $cast(cl_pkt, h_pkt.clone());
        prbs_tx_mon_analysis_port.write(cl_pkt);
      end
    end
  endtask: collect_from_vif
  // -------------------------------------------------------------------

endclass: clbr_prbs_tx_monitor
`endif //CLBR_PRBS_TX_MONITOR



