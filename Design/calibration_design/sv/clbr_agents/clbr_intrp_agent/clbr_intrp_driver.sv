/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: interrupt driver to drive interrupts into its interface
 * Contains   :
 *   - interrupt virtual Interface
 *   - build_phase : Get virtual interface from config_db
 *   - run_phase   : Main task to initiate Drive
 *     - reset_input_signals : To clean vif before driving
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - drive_transfer      : To wait for reset and drive trans in parallel
 *       - get_and_drive     : To get trans from interrupt seqr and drive_into_pins
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */

`ifndef CLBR_INTRP_DRIVER
`define CLBR_INTRP_DRIVER

class clbr_intrp_driver extends uvm_driver#(clbr_intrp_seq_item);
	`uvm_component_utils(clbr_intrp_driver)
         
  virtual  clbr_interrupt_interface   intrp_vif;    // Virtual interface handle for driving the interrupt signals
	
	// * Constructor method 
  // -------------------------------------------------------------------
	function new(string name="",uvm_component parent);
		super.new(name,parent);
	endfunction:new
  // -------------------------------------------------------------------


	// * Build phase to get the virtual interface handle
	// -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
		super.build_phase(phase);
		if(!uvm_config_db#(virtual clbr_interrupt_interface )::get(this,"","intr_intf",intrp_vif))begin
			`uvm_fatal(get_type_name(),"intrp_vif not get")
		end
	endfunction:build_phase
  // -------------------------------------------------------------------


  // run phase
	// -------------------------------------------------------------------
	task run_phase(uvm_phase phase);
		super.run_phase(phase);
		forever begin
			reset_input_signals();
			wait_for_reset_done();
			drive_transfer();
		end
	endtask:run_phase
	// -------------------------------------------------------------------
  

	
	// * Method to reset the input signals to a known state
	// -------------------------------------------------------------------
	function void reset_input_signals();
		intrp_vif.hw_fatal_set = 0;
		intrp_vif.hw_non_fatal_set = 0;
	endfunction:reset_input_signals
	// -------------------------------------------------------------------
        

  // * Task to wait for the reset to be de-asserted
	// -------------------------------------------------------------------
	task  wait_for_reset_done();
  	 	wait(intrp_vif.prst_n == 'b0);
	 	@(posedge intrp_vif.prst_n);
	endtask:wait_for_reset_done
	// -------------------------------------------------------------------
  


	// * Task to drive the interrupt signals based on the sequence item
	// -------------------------------------------------------------------
	task drive_transfer();
		fork
			get_and_drive();
	    wait_for_reset();
    join_any
	endtask:drive_transfer
	// -------------------------------------------------------------------
  


	// * Task to get the next sequence item and drive it into the pins
	// -------------------------------------------------------------------
	task get_and_drive();
    	clbr_intrp_seq_item h_pkt;
	  	forever begin
		  seq_item_port.get_next_item(req);
		  drive_into_pins(req.clone());
		  seq_item_port.item_done();
	  	end
	endtask:get_and_drive
  // -------------------------------------------------------------------


	// * Task to wait for the reset to be asserted
	// -------------------------------------------------------------------
  task wait_for_reset();
      @(negedge intrp_vif.prst_n);
  endtask:wait_for_reset
	// -------------------------------------------------------------------



	// * Task to drive the interrupt signals into the pins based on the sequence item
  // -------------------------------------------------------------------
  task drive_into_pins(clbr_intrp_seq_item h_pkt); 
    @(posedge intrp_vif.pclk);
    intrp_vif.dr_cb.hw_fatal_set <= h_pkt.hw_fatal_set;
    intrp_vif.dr_cb.hw_non_fatal_set <= h_pkt.hw_non_fatal_set;    
    @(posedge intrp_vif.pclk);
    reset_input_signals();
  endtask:drive_into_pins
	// -------------------------------------------------------------------

endclass: clbr_intrp_driver

`endif // CLBR_INTRP_DRIVER      

	

  


