/* -------------------------------------------------------------------
 * File       : seq_apb_read_only.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB
 * Contains   : - seq_apb_read_only class definition
		        - new constructor	
			    - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_READ_ONLY
 `define SEQ_APB_READ_ONLY
class seq_apb_read_only extends clbr_apb_base_seq;
    `uvm_object_utils(seq_apb_read_only)
    
    // constructor method
    // -------------------------------------------------------------------
    function new(string name = "");
        super.new(name);
    endfunction: new
    // -------------------------------------------------------------------



    // body method
    // -------------------------------------------------------------------
    task body();
    `FLD_UDP_DONE.set('b1);
    `REG_UDP_STATUS.update(ral_status);
     void'(`REG_UDP_STATUS.predict('b0));
    `REG_UDP_STATUS.mirror(ral_status,UVM_CHECK);
    `uvm_info(get_type_name(),$sformatf("status=%s ",ral_status),UVM_LOW)
    `FLD_UDP_OVERFLOW.set('b1);
    `REG_UDP_STATUS.update(ral_status);
     void'(`REG_UDP_STATUS.predict('b0));
    `REG_UDP_STATUS.mirror(ral_status,UVM_CHECK);
    `uvm_info(get_type_name(),$sformatf("status=%s ",ral_status),UVM_LOW)
    `FLD_UDP_TRANSMITTED_COUNT.set(32'h78922f3f);
    `REG_UDP_TRANSMITTED_COUNT.update(ral_status);
     void'(`REG_UDP_TRANSMITTED_COUNT.predict(32'h0));
    `REG_UDP_TRANSMITTED_COUNT.mirror(ral_status,UVM_CHECK);
    `uvm_info(get_type_name(),$sformatf("status=%s ",ral_status),UVM_LOW)
    `FLD_RX_PRBS_RCV_COUNT.set(32'h71111892);
    `REG_RX_PRBS_RCV_COUNT.update(ral_status);
     void'(`REG_RX_PRBS_RCV_COUNT.predict(32'h0));
    `REG_RX_PRBS_RCV_COUNT.mirror(ral_status,UVM_CHECK);
    `uvm_info(get_type_name(),$sformatf("status=%s ",ral_status),UVM_LOW)
    `FLD_RX_PRBS_ERROR_COUNT.set(32'h78983492);
    `REG_RX_PRBS_ERROR_COUNT.update(ral_status);
     void'(`REG_RX_PRBS_ERROR_COUNT.predict(32'h0));
    `REG_RX_PRBS_ERROR_COUNT.mirror(ral_status,UVM_CHECK);
    `uvm_info(get_type_name(),$sformatf("status=%s ",ral_status),UVM_LOW)
    endtask: body
    // -------------------------------------------------------------------

endclass: seq_apb_read_only
`endif //SEQ_APB_READ_ONLY