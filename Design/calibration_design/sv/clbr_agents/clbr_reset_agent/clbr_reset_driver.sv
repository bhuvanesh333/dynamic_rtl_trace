/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_reset driver to drive reset trans into interface
 * Contains   :
 *   - reset virtual Interface
 *   - build_phase : Get virtual interface from config_db
 *   - run_phase   : Main task to initiate Drive
 *   - reset_input_signals : To clean vif before driving
 *   - drive_transfer      : To  reset inputs  and call drive into pins
 *   - drive_into_pins      : To drive the stimulus into interface
 * ------------------------------------------------------------------- */
 
`ifndef CLBR_RESET_DRIVER
`define CLBR_RESET_DRIVER
class clbr_reset_driver extends uvm_driver#(clbr_reset_seq_item);
	`uvm_component_utils(clbr_reset_driver)
  
	virtual clbr_reset_interface rst_vif;  // virtual interface handle for reset interface
  
	// constructor method
	// -------------------------------------------------------------------
	function new(string name, uvm_component parent);
		super.new(name,parent);
	endfunction: new
	// -------------------------------------------------------------------
  

	// build phase method
	// -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
		super.build_phase(phase);
	 `uvm_info(get_type_name(),"RESET DRIVER BUILD",UVM_HIGH);
		if(!uvm_config_db #(virtual clbr_reset_interface)::get(this,"","rst_intf",rst_vif)) 
			`uvm_fatal(get_type_name(),"Reset Interface not obtained")
	endfunction: build_phase
	// -------------------------------------------------------------------
	

	// connect phase method
	// -------------------------------------------------------------------
	function void connect_phase(uvm_phase phase);
    super.connect_phase(phase);
    `uvm_info(get_type_name(),"RESET DRIVER CONNECT", UVM_HIGH);
  endfunction: connect_phase
	// -------------------------------------------------------------------
 
  // run phase method
	// -------------------------------------------------------------------
  task run_phase(uvm_phase phase);
    super.run_phase(phase);
    `uvm_info(get_type_name(),"RESET DRIVER RUN PHASE", UVM_HIGH)
    forever begin
  		drive_transfer();
  	end
  endtask: run_phase
	// -------------------------------------------------------------------
  


	// task to drive the transfer
	// -------------------------------------------------------------------
	function void reset_input_signals();
    		rst_vif.prst_n = 'h1;
  endfunction: reset_input_signals
  // -------------------------------------------------------------------


	// task to drive the transfer
	// -------------------------------------------------------------------
	task drive_transfer();
    reset_input_signals();
    @(posedge rst_vif.pclk);		
    forever begin
    	req = clbr_reset_seq_item::type_id::create("req");
      seq_item_port.get_next_item(req);
     	drive_into_pins(req.clone());
      seq_item_port.item_done();
    end
  endtask: drive_transfer
	// -------------------------------------------------------------------
  
	// task to drive the transfer into pins
	// -------------------------------------------------------------------
	task drive_into_pins(clbr_reset_seq_item req);
  	rst_vif.dr_cb.prst_n <= req.prst_n;
  	repeat(req.reset_period)
      @(posedge rst_vif.pclk);
		  rst_vif.dr_cb.prst_n <= 1;
		//repeat(req.delay_cnt)
			//@(posedge rst_vif.pclk);
	endtask: drive_into_pins
	// -------------------------------------------------------------------


endclass: clbr_reset_driver
`endif // CLBR_RESET_DRIVER
  	

