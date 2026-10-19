/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: prbs_rx monitor to collect prbs_rx trans from its interface
 * Contains   :
 *   - prbs_rx virtual Interface and an prbs_rx_mon_analysis_port
 *   - build_phase : Get virtual interface from config_db and initialize analysis port
 *   - run_phase   : Main task to wait for reset and collect trans
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - collect_transfer    : To wait for reset and collect 
 *       - collect_from_vif  : To collect trans from prbs_rx vif and broadcast
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_RX_MONITOR
`define CLBR_PRBS_RX_MONITOR

class clbr_prbs_rx_monitor extends uvm_monitor;
	`uvm_component_utils(clbr_prbs_rx_monitor)

	uvm_analysis_port#(clbr_prbs_rx_seq_item) prbs_rx_mon_analysis_port;   // Analysis port to broadcast seq_items
  virtual clbr_prbs_rx_interface            prbs_rx_vif;                 // Virtual interface to access DUT signals
  
  // * constructor method
  // -------------------------------------------------------------------
	function new(string name="",uvm_component parent);
		super.new(name,parent);
	endfunction:new
  // -------------------------------------------------------------------
  

  // * build phase method
  // -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
	  super.build_phase(phase);
	  prbs_rx_mon_analysis_port=new("prbs_rx_mon_analysis_port",this); 
	  if(!uvm_config_db#(virtual clbr_prbs_rx_interface)::get(this,"","prbs_rx_intf",prbs_rx_vif))
	  	`uvm_fatal(get_type_name(),"prbs vif is not get in prbs monitor")
  endfunction:build_phase
  // -------------------------------------------------------------------


  // connect phase method
  // -------------------------------------------------------------------
  function void connect_phase(uvm_phase phase);
  	super.connect_phase(phase);
  endfunction:connect_phase
  // -------------------------------------------------------------------
  


  // run phase mnethod
  // -------------------------------------------------------------------
  task run_phase(uvm_phase phase);
	  super.run_phase(phase);
	  forever begin
	  	wait_for_reset_done();
		  collect_transfer();
	  end
  endtask:run_phase
  // -------------------------------------------------------------------
  
  // wait for reset done method
  // -------------------------------------------------------------------
  task wait_for_reset_done();
  	wait(prbs_rx_vif.prst_n==0)
	  @(posedge prbs_rx_vif.prst_n);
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
  

  // wai for reset method
  // -------------------------------------------------------------------
  task wait_for_reset();
  	@(negedge prbs_rx_vif.prst_n);
  endtask:wait_for_reset
  // -------------------------------------------------------------------
  

  // collect from vif method
  // -------------------------------------------------------------------
  task collect_from_vif();
    clbr_prbs_rx_seq_item h_pkt, cl_pkt;
    forever begin
      if(prbs_rx_vif.prbs_rx_valid) begin
        // h_pkt = clbr_prbs_rx_seq_item::type_id::create("h_pkt");
        h_pkt.prbs_rx_valid = prbs_rx_vif.mr_cb.prbs_rx_valid;
        h_pkt.prbs_rx_data  = prbs_rx_vif.mr_cb.prbs_rx_data;
       `uvm_info(get_type_name(),$sformatf("prbs rx monitor : %s", h_pkt.sprint()), UVM_MEDIUM);
        prbs_rx_mon_analysis_port.write(h_pkt);
      end
       @(posedge prbs_rx_vif.pclk);
    end
  endtask: collect_from_vif
  // -------------------------------------------------------------------

endclass: clbr_prbs_rx_monitor
`endif //CLBR_PRBS_RX_MONITOR



