/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: prbs_rx response driver to drive prbs_rx trans into prbs_rx interface
 * Contains   :
 *   - prbs_rx virtual Interface
 *   - build_phase : Get virtual interface from config_db
 *   - run_phase   : Main task to initiate Drive
 *     - reset_input_signals : To clean vif before driving
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - drive_transfer      : To wait for reset and drive trans in parallel
 *       - get_and_drive     : To get trans from prbs_rx seqr and drive_into_pins
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_RX_DRIVER
`define CLBR_PRBS_RX_DRIVER

class clbr_prbs_rx_driver extends uvm_driver#(clbr_prbs_rx_seq_item);
  `uvm_component_utils(clbr_prbs_rx_driver);
  virtual clbr_prbs_rx_interface prbs_rx_vif;

  // * Constructor method
  // -------------------------------------------------------------------
	function new(string name ,uvm_component parent);
    super.new(name,parent);
  endfunction:new
	// -------------------------------------------------------------------


  // * Build phase method
  // -------------------------------------------------------------------
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if(!uvm_config_db#(virtual clbr_prbs_rx_interface)::get(this,"","prbs_rx_intf",prbs_rx_vif))
      `uvm_fatal(get_type_name(),"prbs vif is not get in prbs driver")
  endfunction:build_phase
	// -------------------------------------------------------------------
  

  // * Connect phase method
  // -------------------------------------------------------------------
	function void  connect_phase(uvm_phase phase);
    super.connect_phase(phase);
  endfunction:connect_phase
	// -------------------------------------------------------------------
  

	// * run_phase
	// -------------------------------------------------------------------
  task run_phase(uvm_phase phase);
		super.run_phase(phase);
		forever begin
			wait_for_reset_done();
			reset_input_signals();
			drive_transfer();
		end
	endtask: run_phase
	// -------------------------------------------------------------------


  
	// * reset_input_signals task
	// -------------------------------------------------------------------
	function void reset_input_signals();
		prbs_rx_vif.prbs_rx_valid = 0;
		prbs_rx_vif.prbs_rx_data = 0;
	endfunction: reset_input_signals
	// -------------------------------------------------------------------

  // wait_for_reset_done task
	// -------------------------------------------------------------------
	task wait_for_reset_done();
  	wait(prbs_rx_vif.prst_n==0)
	  @(posedge prbs_rx_vif.prst_n);
  endtask:wait_for_reset_done
	// -------------------------------------------------------------------


  // drive_transfer task
	// -------------------------------------------------------------------
	task drive_transfer();
		fork: run_task
			get_and_drive();
			wait_for_reset();
		join_any
		disable run_task;
	endtask: drive_transfer
	// -------------------------------------------------------------------
  

	// wait_for_reset task
	// -------------------------------------------------------------------
	task wait_for_reset();
		@(negedge prbs_rx_vif.prst_n);
	endtask: wait_for_reset
	// -------------------------------------------------------------------


  // get_and_drive
	// -------------------------------------------------------------------
	task get_and_drive();
		clbr_prbs_rx_seq_item h_pkt, cl_pkt;	
		forever begin	
			seq_item_port.get_next_item(h_pkt);	
			$cast(cl_pkt, h_pkt.clone());
			drive_into_pins(cl_pkt);
			`uvm_info(get_type_name(),$sformatf("prbs rx driver : %s", cl_pkt.sprint()), UVM_MEDIUM);	
			seq_item_port.item_done();
		end
	endtask: get_and_drive
	// -------------------------------------------------------------------
  

	// drive_into_pins
	// -------------------------------------------------------------------
	task drive_into_pins(clbr_prbs_rx_seq_item h_pkt);
		prbs_rx_vif.dr_cb.prbs_rx_valid <= h_pkt.prbs_rx_valid;
		prbs_rx_vif.dr_cb.prbs_rx_data <= h_pkt.prbs_rx_data;
    @(posedge prbs_rx_vif.pclk);
		reset_input_signals();
	endtask: drive_into_pins
	// -------------------------------------------------------------------

endclass:clbr_prbs_rx_driver
`endif //CLBR_PRBS_RX_DRIVER

