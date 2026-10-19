/* -------------------------------------------------------------------
 * File       : clbr_intr_seq.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify INTR
 * ------------------------------------------------------------------- */
`ifndef CLBR_INTR_SEQ
`define CLBR_INTR_SEQ
class clbr_intr_seq extends uvm_sequence#(clbr_intrp_seq_item);

  rand bit s_hw_non_fatal_set     ;
  rand bit s_hw_fatal_set         ;
  bit      s_sw_intr_active       ;
  bit      s_non_fatal_intr_active;
  bit      s_fatal_intr_active    ;
  
  // * FACTORY registration for the sequence item
  `uvm_object_utils_begin(clbr_intr_seq)
	`uvm_field_int(s_hw_non_fatal_set,UVM_ALL_ON)
	`uvm_field_int(s_hw_fatal_set,UVM_ALL_ON)
	`uvm_field_int(s_sw_intr_active,UVM_ALL_ON)
	`uvm_field_int(s_non_fatal_intr_active,UVM_ALL_ON)
	`uvm_field_int(s_fatal_intr_active,UVM_ALL_ON)
  `uvm_object_utils_end
  

    
    // constructor method
    function new(string name = "");
        super.new(name);
    endfunction: new
    
    // body method
    task body();
    clbr_intrp_seq_item h_pkt;
      //populate_ip_stim();
      `uvm_do_with(req,{hw_non_fatal_set==s_hw_non_fatal_set;hw_fatal_set==s_hw_fatal_set;})
    endtask: body

    virtual function void populate_ip_stim();
        // s_paddr = $urandom;
        // s_pwdata = $urandom;
        // s_pwrite = $urandom_range(0,1);
        // s_pselx = $urandom_range(0,1);
        // s_penable = $urandom_range(0,1);
    endfunction: populate_ip_stim

endclass: clbr_intr_seq
`endif