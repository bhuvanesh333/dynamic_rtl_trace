/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: APB response driver to drive APB trans into APB interface
 * Contains   :
 *   - APB virtual Interface
 *   - build_phase : Get virtual interface from config_db
 *   - run_phase   : Main task to initiate Drive
 *     - reset_input_signals : To clean vif before driving
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - drive_transfer      : To wait for reset and drive trans in parallel
 *       - get_and_drive     : To get trans from APB seqr and drive_into_pins
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */
 
`ifndef CLBR_APB_DRIVER
`define CLBR_APB_DRIVER

class clbr_apb_driver extends uvm_driver #(clbr_apb_seq_item);
  `uvm_component_utils(clbr_apb_driver)
  
  virtual clbr_apb_interface apb_vif;  // * Virtual interface to drive APB signals

  // -----------------------Constructor method--------------------------
  function new(string name="", uvm_component parent);
    super.new(name,parent);
   `uvm_info(get_type_name(), "Inside APB driver new mwthod", UVM_HIGH)
  endfunction: new
  // -------------------------------------------------------------------
  

  // * Build phase: Get the virtual interface from the config database
  // -------------------------------------------------------------------
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if(!uvm_config_db#(virtual clbr_apb_interface)::get(this,"","apb_intf",apb_vif))
      `uvm_fatal(get_type_name(),"apb_vif not get")
  endfunction: build_phase
  // -------------------------------------------------------------------



  // * Run phase: 
  // * Reset ip signal wait for reset to complete, and drive trans
  // -------------------------------------------------------------------
  task run_phase(uvm_phase phase);
    super.run_phase(phase);
    forever begin
      reset_input_signals();
      wait_for_reset_done();
      drive_transfer();
    end
  endtask: run_phase
  // -------------------------------------------------------------------
  

  // * Task to reset input signals to default values
  // -------------------------------------------------------------------
  task reset_input_signals();
    apb_vif.psel    <= 'b0;
    apb_vif.penable <= 'b0;
    apb_vif.pwdata  <= 'bx;
    apb_vif.pstrb   <= 'bx;
    apb_vif.pwrite  <= 'b0;
    apb_vif.paddr   <= 'bx;
  endtask: reset_input_signals
  // -------------------------------------------------------------------
  


  // * Task to wait for reset to be done. 
  // -------------------------------------------------------------------
  task wait_for_reset_done();
    wait(apb_vif.prst_n == 'b0);
    @(posedge apb_vif.prst_n);
  endtask: wait_for_reset_done
  

  // * Task to drive APB transactions 
  // -------------------------------------------------------------------
  task drive_transfer();
    fork
      get_and_drive();
      wait_for_reset();
    join_any
    disable fork;
  endtask: drive_transfer
  

  // * task to drive apb transaction into pins
  // -------------------------------------------------------------------
  task get_and_drive();
    forever begin
      seq_item_port.get_next_item(req);
      drive_into_pins(req);  
      seq_item_port.item_done(req);
    end
  endtask
  // -------------------------------------------------------------------
  


  // * Task to wait for reset signal to be asserted
  // -------------------------------------------------------------------
  task wait_for_reset();
    @(negedge apb_vif.prst_n);
  endtask: wait_for_reset
  


  // * Task to drive sequence item into APB pins
  // -------------------------------------------------------------------
  task drive_into_pins(clbr_apb_seq_item apb_item);
    apb_vif.dr_cb.psel    <= 1;
    apb_vif.dr_cb.penable <= 0;

    apb_vif.dr_cb.pwrite  <= apb_item.pwrite;
    apb_vif.dr_cb.paddr   <= apb_item.paddr;
    apb_vif.dr_cb.pwdata  <= apb_item.pwdata;
    apb_vif.dr_cb.pstrb   <= 'hf;
    @(posedge apb_vif.pclk);
    apb_vif.dr_cb.penable <= 1;
    
    // wait for valid APB completion phase
    wait(apb_vif.psel && apb_vif.penable && apb_vif.pready);

    
    @(posedge apb_vif.pclk);
    apb_item.pwdata = apb_vif.pwdata;
    apb_item.prdata = apb_vif.prdata;
    
   `uvm_info(get_name(),$sformatf("drive apb item:\n%s", apb_item.sprint()),UVM_MEDIUM)
    @(posedge apb_vif.pclk);
    reset_input_signals();
  endtask: drive_into_pins
  // -------------------------------------------------------------------

endclass: clbr_apb_driver

`endif // CLBR_APB_DRIVER