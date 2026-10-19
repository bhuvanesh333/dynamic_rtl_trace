/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: APB monitor to collect APB trans from APB interface
 * Contains   :
 *   - APB virtual Interface and an apb_mon_analysis_port
 *   - build_phase : Get virtual interface from config_db and initialize analysis port
 *   - run_phase   : Main task to wait for reset and collect trans
 *     - wait_for_reset_done : To wait for reset to be finished
 *     - collect_transfer    : To wait for reset and collect 
 *       - collect_from_vif  : To collect trans from APB vif and broadcast
 *       - wait_for_reset    : To wait for reset event to occur
 * ------------------------------------------------------------------- */

`ifndef CLBR_APB_MONITOR
`define CLBR_APB_MONITOR

class clbr_apb_monitor extends uvm_monitor;
  `uvm_component_utils(clbr_apb_monitor)

  virtual clbr_apb_interface            apb_vif;                 // * Virtual interface to connect to the DUT's APB interface
  uvm_analysis_port#(clbr_apb_seq_item) apb_mon_analysis_port;   // * Analysis port to send transactions to scoreboard, coverage, etc.
  
  // * Constructor method
  // -------------------------------------------------------------------
  function new(string name="",uvm_component parent);
    super.new(name,parent);
  endfunction: new
  // -------------------------------------------------------------------

  
  // Build phase: Initialize the analysis port
  // get the virtual interface from the config database 
  // -------------------------------------------------------------------
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    apb_mon_analysis_port  = new("apb_mon_analysis_port",this);
    if(!uvm_config_db#(virtual clbr_apb_interface)::get(this,"","apb_intf",apb_vif))
      `uvm_fatal(get_type_name(),"apb vif not found")
  endfunction: build_phase


  // * Run phase: Wait for reset to complete and then 
  // * continuously collect transactions from the APB interface
  // -------------------------------------------------------------------
  task run_phase(uvm_phase phase);
    forever begin
      wait_for_reset_done();
      collect_transfer();
    end
  endtask: run_phase
  // -------------------------------------------------------------------
  

  // * Task to wait for reset to complete. This ensures that
  // * the monitor starts collecting transactions only after the reset is deasserted.
  // -------------------------------------------------------------------
  task wait_for_reset_done();
    wait(apb_vif.prst_n==0);
    @(posedge apb_vif.prst_n);
  endtask: wait_for_reset_done
  // -------------------------------------------------------------------

  // Task to collect transactions from the APB interface. 
  // and broadcast them through the analysis port. 
  // -------------------------------------------------------------------
  task collect_transfer();
    fork
      collect_from_vif();
      wait_for_reset();
    join_any
    disable fork;
  endtask: collect_transfer
  // -------------------------------------------------------------------

  
  // Task to wait for reset. This allows the monitor to 
  // pause transaction collection when a reset occurs
  // -------------------------------------------------------------------
  task wait_for_reset();
    @(negedge apb_vif.prst_n);
  endtask: wait_for_reset
  // -------------------------------------------------------------------



  // * Task to collect transactions from the APB interface.
  // * It checks for valid transactions on each clock cycle
  // -------------------------------------------------------------------
  task collect_from_vif();
    clbr_apb_seq_item apb_item;
    forever begin
      if(apb_vif.pready && apb_vif.penable && apb_vif.psel)begin
        apb_item = clbr_apb_seq_item::type_id::create("apb_item");
        apb_item.paddr   = apb_vif.paddr;
        apb_item.pwdata  = apb_vif.pwdata;
        apb_item.prdata  = apb_vif.prdata;
        apb_item.pwrite  = apb_vif.pwrite;
        apb_item.pslverr = apb_vif.pslverr;
        apb_item.pready  = apb_vif.pready;
        apb_item.penable = apb_vif.penable;
        apb_item.psel    = apb_vif.psel;
        apb_item.pstrb   = apb_vif.pstrb;
        apb_mon_analysis_port.write(apb_item); // * Broadcast the collected transaction through the analysis port
        //apb_item.print();
        `uvm_info(get_type_name(), $sformatf("\nAPB Transaction : \n%s",apb_item.sprint()), UVM_MEDIUM);
        end
        @(posedge apb_vif.pclk);
    end
  endtask: collect_from_vif
  // -------------------------------------------------------------------

endclass: clbr_apb_monitor

`endif //CLBR_APB_MONITOR
