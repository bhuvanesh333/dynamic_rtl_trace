//reset sequence for the reset test and power_on reset
`ifndef CLBR_RESET_SEQ
`define CLBR_RESET_SEQ
class clbr_reset_seq extends uvm_sequence#(clbr_reset_seq_item);
	//`uvm_declare_p_sequencer(clbr_virtual_seqr)

	rand bit[3:0] s_reset_period = 2;
	rand bit      s_prst_n       = 1'b0;
	rand int      s_rst_cnt        = 1;
	rand int      s_delay_cnt      = 0;
  
	// * factory registration
	`uvm_object_utils_begin(clbr_reset_seq)
		`uvm_field_int (s_reset_period, UVM_ALL_ON)
		`uvm_field_int (s_prst_n,       UVM_ALL_ON)
		`uvm_field_int (s_delay_cnt,      UVM_ALL_ON)
		`uvm_field_int (s_rst_cnt,        UVM_ALL_ON)
	`uvm_object_utils_end
  
	// CONSTRUCOR METHOD
	function new(string name = "");
		super.new(name);
	endfunction: new

  
	// body method : sends the sequence item to the driver
	task body();
	  repeat(s_rst_cnt) begin
		`uvm_do_with(req,{req.prst_n == s_prst_n; req.reset_period == s_reset_period; req.delay_cnt == s_delay_cnt;})
		end
	endtask: body
endclass: clbr_reset_seq
`endif
